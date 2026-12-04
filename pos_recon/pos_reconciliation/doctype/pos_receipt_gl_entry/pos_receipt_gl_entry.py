# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from pos_recon.pos_reconciliation.reconciliation import set_updated


class PosReceiptGlEntry(Document):
	def validate(self):
		set_updated(self)
