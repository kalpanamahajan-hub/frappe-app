import json

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.masters import delete_master, get_master, get_masters, save_master


class TestMasters(IntegrationTestCase):
	def test_lists_every_master_with_fields_rows_and_choices(self):
		self.assertEqual(len(get_masters()), 7)
		data = get_master("Pos Dept Master")
		self.assertIn("dept_name", [field["fieldname"] for field in data["fields"]])
		self.assertIn("sapgl", data["choices"])

	def test_add_update_and_delete_a_row(self):
		name = save_master("Pos Sap Master", json.dumps({"sapid": "999001", "sapdesc": "Test GL"}))
		self.assertEqual(frappe.db.get_value("Pos Sap Master", name, "sapdesc"), "Test GL")
		save_master("Pos Sap Master", json.dumps({"sapdesc": "Renamed"}), name)
		self.assertEqual(frappe.db.get_value("Pos Sap Master", name, "sapdesc"), "Renamed")
		delete_master("Pos Sap Master", name)
		self.assertFalse(frappe.db.exists("Pos Sap Master", name))

	def test_table_checks_still_apply(self):
		values = {"dept_id": 9100, "dept_name": "X", "date_from": "2026-05-01", "date_to": "2026-04-01"}
		self.assertRaises(frappe.ValidationError, save_master, "Pos Dept Master", json.dumps(values))

	def test_only_master_tables_are_allowed(self):
		self.assertRaises(frappe.ValidationError, get_master, "User")
		self.assertRaises(frappe.ValidationError, save_master, "Pos Recon", "{}")
		self.assertRaises(frappe.ValidationError, get_master, "Pos Receipt Details")

	def test_users_without_write_access_are_refused(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		self.assertRaises(frappe.PermissionError, get_masters)

	def test_department_keys_come_from_the_departments_master(self):
		for doctype in ("Pos Tid Dept Map", "Pos Dept User Map"):
			values = [choice["value"] for choice in get_master(doctype)["choices"]["dept_id"]]
			self.assertIn("1", values)
		bad = {"tid": "MH101479", "dept_id": 987654, "date_from": "2026-01-01"}
		self.assertRaises(frappe.ValidationError, save_master, "Pos Tid Dept Map", json.dumps(bad))

	def test_department_in_use_cannot_be_deleted(self):
		name = str(frappe.db.get_value("Pos Dept Master", {"dept_id": 4}))
		self.assertRaises(frappe.ValidationError, delete_master, "Pos Dept Master", name)
