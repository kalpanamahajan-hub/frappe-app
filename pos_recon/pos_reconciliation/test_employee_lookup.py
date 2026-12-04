from unittest.mock import patch

import frappe
import requests
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.department_lookup import CACHE_KEY, search_departments
from pos_recon.pos_reconciliation.employee_lookup import search_employees

JSON = "pos_recon.pos_reconciliation.employee_lookup.get_json"
DEPARTMENT_JSON = "pos_recon.pos_reconciliation.department_lookup.get_json"
DEPARTMENTS = [
	{"deptName": "Application Software Centre", "deptCode": "1024", "adminActive": "Y"},
	{"deptName": "Old Application Cell", "deptCode": "1099", "adminActive": "N"},
	{"deptName": "Accounts Section", "deptCode": "1014", "adminActive": "Y"},
]


class TestExternalLookup(IntegrationTestCase):
	def test_employee_name_is_built_from_the_api_record(self):
		record = {"personnelNo": "10001954", "firstname": "Pinom", "middlename": "", "lastname": "Ering"}
		with patch(JSON, return_value=[record]):
			result = search_employees("10001954")
		self.assertEqual(result["items"], [{"code": "10001954", "name": "Pinom Ering"}])

	def test_number_prefix_matches_come_first_and_all_are_listed(self):
		records = [{"personnelNo": code, "firstname": "N", "lastname": code} for code in ("10300", "30002", "30001", "30010")]
		with patch(JSON, return_value=records), patch("pos_recon.pos_reconciliation.employee_lookup.get_local_employees", return_value=[]):
			result = search_employees("300")
		self.assertEqual([i["code"] for i in result["items"]], ["30001", "30002", "30010", "10300"])

	def test_unreachable_api_gives_a_message_and_keeps_existing_users(self):
		frappe.get_doc(doctype="Pos System Users", empcode="9990001", emp_name="Local User").insert(ignore_if_duplicate=True)
		with patch(JSON, side_effect=requests.ConnectionError):
			result = search_employees("9990001")
		self.assertIn("not reachable", result["message"])
		self.assertEqual(result["items"][0]["name"], "Local User")

	def test_department_search_by_name_or_code_skips_inactive(self):
		frappe.cache.delete_value(CACHE_KEY)
		with patch(DEPARTMENT_JSON, return_value=DEPARTMENTS):
			by_name = search_departments("application")
			by_code = search_departments("1014")
		self.assertEqual([i["code"] for i in by_name["items"]], ["1024"])
		self.assertEqual(by_code["items"][0]["name"], "Accounts Section")
		frappe.cache.delete_value(CACHE_KEY)

	def test_rejects_odd_text(self):
		self.assertEqual(search_employees("1/../2")["items"], [])
