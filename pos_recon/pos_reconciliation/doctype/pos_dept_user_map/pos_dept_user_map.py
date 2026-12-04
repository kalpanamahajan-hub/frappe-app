# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class PosDeptUserMap(Document):
	def validate(self):
		duplicate = {"dept_id": self.dept_id, "empcode": self.empcode, "name": ("!=", self.name)}
		if frappe.db.exists("Pos Dept User Map", duplicate):
			frappe.throw(_("Employee {0} is already mapped to this department").format(self.empcode))
