# Copyright (c) 2026, POS Team and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.testing import make_receipt


class IntegrationTestPosReceiptDetails(IntegrationTestCase):
	def test_rrn_from_spreadsheet_float_is_normalized(self):
		self.assertEqual(make_receipt(123456789012.0, 100).name, "123456789012")

	def test_rrn_must_be_digits(self):
		self.assertRaises(frappe.ValidationError, make_receipt, "12AB", 100)

	def test_updated_by_and_on_are_set(self):
		receipt = make_receipt("101", 100)
		self.assertEqual(receipt.updated_by, "Administrator")
		self.assertIsNotNone(receipt.updated_on)

	def test_queue_pi_message(self):
		receipt = make_receipt("102", 100)
		self.assertRaises(frappe.ValidationError, receipt.queue_pi_message)
		for crdr in ("Dr", "Cr"):
			frappe.get_doc(doctype="Pos Receipt Gl Entry", rrn=receipt.name, crdr=crdr, amount=100).insert()
		message = frappe.get_doc("Pos Pi Outgoing", receipt.queue_pi_message())
		self.assertEqual(message.status, "Queued")
		self.assertIsNotNone(message.created_on)
		self.assertEqual(len(frappe.parse_json(message.pi_data)["gl_entries"]), 2)
		self.assertRaises(frappe.ValidationError, receipt.queue_pi_message)
