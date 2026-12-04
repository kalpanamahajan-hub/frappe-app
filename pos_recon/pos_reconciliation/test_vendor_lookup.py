from unittest.mock import patch

import requests
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.vendor_lookup import search_vendors

JSON = "pos_recon.pos_reconciliation.vendor_lookup.get_json"
VENDORS = [
	{"vendorNo": "E10001718", "name1": "Anil Kumar Bechulal", "name2": "Vishwakarma"},
	{"vendorNo": "0001030523", "name1": "Bhoomiben Bechara", "name2": ""},
	{"vendorNo": "0001000001", "name1": "Unrelated Vendor", "name2": ""},
	{"name1": "No Vendor Number"},
]


class TestVendorLookup(IntegrationTestCase):
	def test_names_are_joined_and_unrelated_records_dropped(self):
		with patch(JSON, return_value=VENDORS):
			result = search_vendors("bech")
		self.assertEqual(
			result["items"],
			[
				{"code": "E10001718", "name": "Anil Kumar Bechulal Vishwakarma"},
				{"code": "0001030523", "name": "Bhoomiben Bechara"},
			],
		)

	def test_names_starting_with_the_text_come_first(self):
		with patch(JSON, return_value=VENDORS):
			names = [item["name"] for item in search_vendors("an")["items"]]
		self.assertEqual(names[0], "Anil Kumar Bechulal Vishwakarma")

	def test_unreachable_api_gives_a_message(self):
		with patch(JSON, side_effect=requests.ConnectionError):
			result = search_vendors("bech")
		self.assertEqual(result["items"], [])
		self.assertIn("not reachable", result["message"])

	def test_rejects_odd_text(self):
		self.assertEqual(search_vendors("1/../2")["items"], [])
		self.assertEqual(search_vendors("  ")["items"], [])
