# Copyright (c) 2026, POS Team and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.testing import get_or_insert, make_department


class IntegrationTestPosDeptUserMap(IntegrationTestCase):
	def test_same_employee_cannot_be_mapped_twice(self):
		make_department(9201)
		get_or_insert("Pos System Users", "_E1", empcode="_E1", emp_name="Test Employee")
		mapping = dict(doctype="Pos Dept User Map", dept_id="9201", empcode="_E1")
		frappe.get_doc(mapping).insert()
		self.assertRaises(frappe.ValidationError, frappe.get_doc(mapping).insert)
