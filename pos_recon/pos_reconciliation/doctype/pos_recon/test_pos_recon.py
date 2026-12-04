# Copyright (c) 2026, POS Team and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.statement_upload import load_statement
from pos_recon.pos_reconciliation.testing import TEST_TID, make_terminal

HEADER = "mid,tid,trandate,stldate,rrn,totalamount,mdr_rate,mdr_amount,netamount,crdr\n"


def make_file(rows):
	content = HEADER + "".join(
		f"_TESTMID,{tid},2026-11-01,2026-11-02,{rrn},{amount},1.5,1,{amount},CR\n"
		for tid, rrn, amount in rows
	)
	return frappe.get_doc(doctype="File", file_name="statement.csv", content=content, is_private=1).insert()


class IntegrationTestPosRecon(IntegrationTestCase):
	def setUp(self):
		make_terminal()

	def test_load_statement_fills_upload_columns(self):
		file = make_file([(TEST_TID, 401, 100), (TEST_TID, 402, 50)])
		self.assertEqual(load_statement(file.file_url, "Administrator"), {"loaded": 2, "skipped": 0})
		row = frappe.get_doc("Pos Recon", {"rrn": "401"})
		self.assertEqual(
			(row.filename, row.uploaded_by, row.totalamount), ("statement.csv", "Administrator", 100)
		)
		self.assertIsNotNone(row.uploaded_timestamp)

	def test_same_rows_are_loaded_once(self):
		rows = [(TEST_TID, 403, 100)]
		load_statement(make_file(rows).file_url, "Administrator")
		self.assertEqual(
			load_statement(make_file(rows).file_url, "Administrator"), {"loaded": 0, "skipped": 1}
		)

	def test_unknown_terminal_is_reported(self):
		file = make_file([("_UNKNOWN", 404, 10)])
		with self.assertRaisesRegex(frappe.ValidationError, "_UNKNOWN"):
			load_statement(file.file_url, "Administrator")

	def test_missing_columns_are_reported(self):
		file = frappe.get_doc(
			doctype="File", file_name="bad.csv", content="tid,rrn\nT,1\n", is_private=1
		).insert()
		with self.assertRaisesRegex(frappe.ValidationError, "trandate"):
			load_statement(file.file_url, "Administrator")
