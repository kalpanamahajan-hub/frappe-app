# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from pos_recon.pos_reconciliation.reconciliation import normalize_rrn, set_updated


class PosReceiptDetails(Document):
	def autoname(self):
		self.rrn = normalize_rrn(self.rrn)
		self.name = self.rrn

	def validate(self):
		set_updated(self)

	def get_gl_entries(self) -> list[dict]:
		return frappe.get_all(
			"Pos Receipt Gl Entry",
			filters={"rrn": self.name},
			fields=["crdr", "amount", "sapgl", "sappc", "sapcustomerid", "sapreference"],
			order_by="creation",
		)

	@frappe.whitelist()
	def queue_pi_message(self) -> int:
		"""Queue this receipt and its GL entries in Pos Pi Outgoing for posting to SAP."""
		frappe.has_permission("Pos Pi Outgoing", "create", throw=True)
		gl_entries = self.get_gl_entries()
		if not gl_entries:
			frappe.throw(_("Add GL entries before sending to SAP"))
		if frappe.db.exists("Pos Pi Outgoing", {"rrn": self.name, "status": ("!=", "Failed")}):
			frappe.throw(_("This receipt is already queued or sent to SAP"))
		pi_data = {
			"rrn": self.rrn,
			"doc_date": str(self.doc_date),
			"totalamount": flt(self.totalamount),
			"ref_key_1": self.ref_key_1,
			"ref_key_2": self.ref_key_2,
			"ref_key_3": self.ref_key_3,
			"gl_entries": [{**row, "amount": flt(row.amount)} for row in gl_entries],
		}
		message = frappe.get_doc(
			doctype="Pos Pi Outgoing", rrn=self.name, status="Queued", pi_data=frappe.as_json(pi_data)
		).insert()
		return message.name
