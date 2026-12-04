import os
import tempfile
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.testing import make_recon, make_terminal
from pos_recon.pos_reconciliation.sap_outgoing import export_csv_files, open_sap_file

LINES = "20250307,20250307,INR,T_TEST.csv,111,,0000251111,,,25.0\n20250307,20250307,INR,T_TEST.csv,111,,0000834821,,,-25.0"


class TestSapOutgoing(IntegrationTestCase):
	def make_message(self, filename, pi_data):
		doc = frappe.get_doc(doctype="Pos Pi Outgoing", rrn="999990801", filename=filename, pi_data=pi_data)
		doc.flags.ignore_links = True
		return doc.insert()

	def test_messages_with_a_filename_are_saved_as_csv_files(self):
		self.make_message("T_TEST.csv", LINES)
		self.make_message(None, '{"queued": "without a file name"}')
		with tempfile.TemporaryDirectory() as folder, patch.dict(frappe.conf, {"pos_sap_outgoing_dir": folder}):
			paths = export_csv_files()
			saved = os.listdir(folder)
			with open(os.path.join(folder, "T_TEST.csv")) as file:
				content = file.read()
		self.assertIn("T_TEST.csv", saved)
		self.assertEqual(content, LINES + "\n")
		self.assertTrue(all(path.endswith(".csv") for path in paths))

	def test_filename_cannot_escape_the_folder(self):
		self.make_message("../../escape.csv", LINES)
		with tempfile.TemporaryDirectory() as folder, patch.dict(frappe.conf, {"pos_sap_outgoing_dir": folder}):
			export_csv_files()
			self.assertIn("escape.csv", os.listdir(folder))

	def test_open_sap_file_shows_the_csv_inline_and_rejects_unknown_names(self):
		make_terminal()
		make_recon("999990801", 25)
		self.make_message("T_OPEN.csv", LINES)
		with tempfile.TemporaryDirectory() as folder, patch.dict(frappe.conf, {"pos_sap_outgoing_dir": folder}):
			open_sap_file("../../T_OPEN.csv")
			self.assertEqual(frappe.response["filename"], "T_OPEN.csv")
			self.assertEqual(frappe.response["display_content_as"], "inline")
			self.assertEqual(frappe.response["filecontent"].decode(), LINES + "\n")
			self.assertRaises(frappe.DoesNotExistError, open_sap_file, "missing.csv")
