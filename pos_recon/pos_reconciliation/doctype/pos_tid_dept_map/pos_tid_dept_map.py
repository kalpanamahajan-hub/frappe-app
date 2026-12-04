# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

OPEN_END = "9999-12-31"


class PosTidDeptMap(Document):
	def validate(self):
		if self.date_to and getdate(self.date_to) < getdate(self.date_from):
			frappe.throw(_("Date To cannot be before Date From"))
		if self.active == "Y":
			self.check_overlap()

	def check_overlap(self):
		"""A terminal can belong to one department at a time."""
		others = frappe.get_all(
			"Pos Tid Dept Map",
			filters={"tid": self.tid, "active": "Y", "name": ("!=", self.name or 0)},
			fields=["dept_id", "date_from", "date_to"],
		)
		start, end = getdate(self.date_from), getdate(self.date_to or OPEN_END)
		for other in others:
			if start <= getdate(other.date_to or OPEN_END) and getdate(other.date_from) <= end:
				frappe.throw(
					_("TID {0} is already mapped to department {1} from {2} in this period").format(
						self.tid, other.dept_id, other.date_from
					)
				)
