# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from pos_recon.pos_reconciliation.reconciliation import normalize_rrn


class PosRecon(Document):
	def validate(self):
		self.rrn = normalize_rrn(self.rrn)
