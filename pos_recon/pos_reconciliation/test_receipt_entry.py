import json
import shutil
import tempfile
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.receipt_entry import save_erp_receipt_no, save_receipt
from pos_recon.pos_reconciliation.testing import make_recon, make_terminal
from pos_recon.pos_reconciliation.transactions import get_transaction_details, get_status


class TestReceiptEntry(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		folder = tempfile.mkdtemp()
		cls.addClassCleanup(shutil.rmtree, folder)
		cls.enterClassContext(patch.dict(frappe.conf, {"pos_sap_outgoing_dir": folder}))
		make_terminal()
		for sapid in ("_GL1", "_GL2", "_PC1"):
			frappe.get_doc(doctype="Pos Sap Master", sapid=sapid, sapdesc=sapid).insert(ignore_if_duplicate=True)

	def make_statement(self, rrn):
		return make_recon(rrn, 100)

	def save(self, recon, rows, **extra):
		return save_receipt(recon.name, "2026-11-01", json.dumps(rows), **{"ref_key_3": "Test Customer", **extra})

	def test_saving_receipt_makes_transaction_in_process_and_replaces_entries(self):
		recon = self.make_statement("999990701")
		self.assertEqual(get_status("999990701"), "Pending")
		result = self.save(recon, [{"sapgl": "_GL1", "sappc": "_PC1", "amount": 100}], ref_key_1="K1")
		self.assertEqual((get_status("999990701"), result["status"]), ("Claimed", "Claimed"))
		self.save(recon, [{"sapgl": "_GL1", "amount": 60}, {"sapgl": "_GL2", "amount": 40}])
		details = get_transaction_details(recon.name)
		self.assertEqual([row.amount for row in details["gl_entries"]], [60, 40])

	def test_rows_must_add_up_to_total(self):
		recon = self.make_statement("999990702")
		self.assertRaises(frappe.ValidationError, self.save, recon, [{"sapgl": "_GL1", "amount": 99}])

	def test_ref_key_length_is_limited(self):
		recon = self.make_statement("999990703")
		rows = [{"sapgl": "_GL1", "amount": 100}]
		self.assertRaises(frappe.ValidationError, self.save, recon, rows, ref_key_1="x" * 13)

	def test_erp_receipt_number_records_transaction_and_locks_it(self):
		recon = self.make_statement("999990704")
		save_erp_receipt_no(recon.name, "ERP-77")
		self.assertEqual(get_status("999990704"), "Recorded In SAP")
		self.assertRaises(frappe.ValidationError, self.save, recon, [{"sapgl": "_GL1", "amount": 100}])

	def test_ref_key_3_customer_name_is_required(self):
		recon = make_recon("999990553", 100)
		rows = [{"sapgl": "_GL1", "amount": 100}]
		for blank in (None, "", "   "):
			with self.assertRaisesRegex(frappe.ValidationError, "Customer Name is required"):
				self.save(recon, rows, ref_key_3=blank)

	def test_unknown_sap_account_gets_a_clear_message(self):
		recon = make_recon("999990551", 100)
		entries = json.dumps([{"sapgl": "0000404", "amount": 100}])
		with self.assertRaisesRegex(frappe.ValidationError, "SAP GL Accounts master"):
			save_receipt(str(recon.name), "2026-11-01", entries, ref_key_3="Test Customer")

	def test_default_account_missing_from_the_master_is_left_blank(self):
		recon = make_recon("999990552", 100)
		details = get_transaction_details(str(recon.name))
		for value in details["defaults"].values():
			self.assertTrue(value is None or frappe.db.exists("Pos Sap Master", value))
