import datetime
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.statement_upload import BANK_HEADERS, parse_row, split_new_rows, upload_statement
from pos_recon.pos_reconciliation.testing import make_recon, make_terminal


class TestStatementUpload(IntegrationTestCase):
	def test_bank_row_is_cleaned(self):
		record = {
			"mid": "'02W000000044493", "tid": "'MH099422", "trandate": "01-05-2026 08:41", "stldate": "02-05-2026 00:00",
			"rrn": "'612108964433", "totalamount": "3150", "crdr": "Credit",
		}  # fmt: skip
		row = parse_row(record)
		self.assertEqual((row["mid"], row["tid"], row["rrn"]), ("02W000000044493", "MH099422", "612108964433"))
		self.assertEqual((row["trandate"], row["stldate"]), (datetime.date(2026, 5, 1), datetime.date(2026, 5, 2)))
		self.assertEqual(row["totalamount"], 3150.0)

	def test_bank_headers_map_to_statement_columns(self):
		self.assertEqual(BANK_HEADERS["tran date"], "trandate")
		self.assertEqual(BANK_HEADERS["txn amount"], "totalamount")

	def test_rows_already_loaded_are_skipped_and_reported(self):
		make_terminal()
		make_recon("999990911", 100)
		header = "tid,trandate,rrn,totalamount,crdr\n"
		body = "_TESTTID1,01-11-2026,999990911,100,\n_TESTTID1,01-11-2026,999990912,200,\n"
		file = frappe.get_doc(
			doctype="File", file_name="statement_test.csv", content=(header + body).encode(), is_private=1
		).insert()
		with patch("frappe.enqueue") as enqueue:
			result = upload_statement(file.file_url)
		self.assertEqual((result["new"], result["skipped"]), (1, 1))
		self.assertIn("1 rows are already there", result["summary"])
		enqueue.assert_called_once()

	def test_row_repeated_inside_the_file_counts_once(self):
		make_terminal()
		row = {"rrn": "999990913", "tid": "_TESTTID1", "trandate": datetime.date(2026, 11, 1), "totalamount": 50.0}
		self.assertEqual(len(split_new_rows([row, dict(row)])), 1)
