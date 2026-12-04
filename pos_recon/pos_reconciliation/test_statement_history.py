import os
import tempfile
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.statement_history import get_uploads, open_statement
from pos_recon.pos_reconciliation.statement_upload import process_statement, upload_statement
from pos_recon.pos_reconciliation.testing import make_recon, make_terminal

HEADER = "tid,trandate,rrn,totalamount,crdr\n"
BODY = "_TESTTID1,01-11-2026,999991301,100,\n_TESTTID1,01-11-2026,999991302,200,\n_TESTTID1,01-11-2026,999991303,300,\n"


class TestStatementHistory(IntegrationTestCase):
	def upload(self, folder: str, body: str = BODY):
		make_terminal()
		make_recon("999991301", 100)
		file = frappe.get_doc(
			doctype="File", file_name="history_test.csv", content=(HEADER + body).encode(), is_private=1
		).insert()
		with patch.dict(frappe.conf, {"pos_statement_dir": folder}), patch("frappe.enqueue") as enqueue:
			upload_statement(file.file_url)
		return file, enqueue

	def test_upload_is_listed_with_counts_and_a_saved_copy(self):
		with tempfile.TemporaryDirectory() as folder:
			self.upload(folder)
			saved = os.listdir(folder)
			self.assertEqual(len(saved), 1)
			self.assertTrue(saved[0].endswith("_history_test.csv"))
			row = get_uploads()[0]
		self.assertEqual(row["filename"], "history_test.csv")
		self.assertEqual((row["total_rows"], row["new_rows"], row["skipped_rows"]), (3, 2, 1))
		self.assertRegex(row["date"], r"^\d{2}-\d{2}-\d{4}$")
		self.assertRegex(row["time"], r"^\d{2}:\d{2}:\d{2}$")

	def test_saved_csv_opens_inline_and_missing_file_is_rejected(self):
		with tempfile.TemporaryDirectory() as folder, patch.dict(frappe.conf, {"pos_statement_dir": folder}):
			self.upload(folder)
			name = get_uploads()[0]["name"]
			open_statement(name)
			self.assertEqual(frappe.response["filecontent"].decode(), HEADER + BODY)
			self.assertEqual(frappe.response["display_content_as"], "inline")
			os.remove(os.path.join(folder, os.listdir(folder)[0]))
			self.assertRaises(frappe.DoesNotExistError, open_statement, name)

	def test_rows_added_is_filled_in_when_the_background_load_finishes(self):
		with tempfile.TemporaryDirectory() as folder:
			file, enqueue = self.upload(folder, body="_TESTTID1,01-11-2026,999991311,50,\n_TESTTID1,01-11-2026,999991312,60,\n")
			upload_name = enqueue.call_args.kwargs["upload_name"]
			self.assertEqual(get_uploads()[0]["is_loaded"], 0)
			with patch("frappe.db.commit"):
				process_statement(file.file_url, frappe.session.user, upload_name)
		row = get_uploads()[0]
		self.assertEqual((row["is_loaded"], row["rows_added"], row["new_rows"]), (1, 2, 2))

	def test_upload_with_nothing_new_is_finished_at_once(self):
		with tempfile.TemporaryDirectory() as folder:
			_file, enqueue = self.upload(folder, body="_TESTTID1,01-11-2026,999991301,100,\n")
		enqueue.assert_not_called()
		row = get_uploads()[0]
		self.assertEqual((row["is_loaded"], row["rows_added"], row["new_rows"]), (1, 0, 0))
