# Copyright (c) 2026, POS Team and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.testing import get_or_insert, make_department


def make_map(tid, dept_id, date_from, date_to=None, active="Y"):
	return frappe.get_doc(
		doctype="Pos Tid Dept Map",
		tid=tid,
		dept_id=dept_id,
		date_from=date_from,
		date_to=date_to,
		active=active,
	).insert()


class IntegrationTestPosTidDeptMap(IntegrationTestCase):
	def setUp(self):
		make_department(9101)
		make_department(9102)

	def test_consecutive_periods_are_allowed(self):
		get_or_insert("Pos Tid Master", "_TID_A", tid="_TID_A", mid="M")
		make_map("_TID_A", 9101, "2026-01-01", "2026-06-30")
		make_map("_TID_A", 9102, "2026-07-01")

	def test_overlapping_periods_are_rejected(self):
		get_or_insert("Pos Tid Master", "_TID_B", tid="_TID_B", mid="M")
		make_map("_TID_B", 9101, "2026-01-01")
		self.assertRaises(frappe.ValidationError, make_map, "_TID_B", 9102, "2026-07-01")

	def test_inactive_mapping_does_not_block(self):
		get_or_insert("Pos Tid Master", "_TID_C", tid="_TID_C", mid="M")
		make_map("_TID_C", 9101, "2026-01-01", active="N")
		make_map("_TID_C", 9102, "2026-01-01")

	def test_date_to_before_date_from_is_rejected(self):
		get_or_insert("Pos Tid Master", "_TID_D", tid="_TID_D", mid="M")
		self.assertRaises(frappe.ValidationError, make_map, "_TID_D", 9101, "2026-07-01", "2026-01-01")
