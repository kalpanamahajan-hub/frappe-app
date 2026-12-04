# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

from frappe.model.document import Document
from frappe.utils import now_datetime


class PosPiOutgoing(Document):
	def before_insert(self):
		self.created_on = now_datetime()

	def validate(self):
		self.updated_on = now_datetime()
