# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from pos_recon.pos_reconciliation.reconciliation import normalize_rrn, set_updated


class PosNonpiReceipt(Document):
	def autoname(self):
		self.rrn = normalize_rrn(self.rrn)
		self.name = self.rrn

	def validate(self):
		set_updated(self, "last_updated_by", "last_updated_on")
