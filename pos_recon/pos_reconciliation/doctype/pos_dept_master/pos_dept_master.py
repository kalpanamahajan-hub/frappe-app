# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class PosDeptMaster(Document):
	def validate(self):
		if self.date_from and self.date_to and getdate(self.date_to) < getdate(self.date_from):
			frappe.throw(_("Date To cannot be before Date From"))
