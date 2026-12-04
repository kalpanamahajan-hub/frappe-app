import csv
import json
import os
import tempfile
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.receipt_entry import save_receipt
from pos_recon.pos_reconciliation.testing import make_recon, make_terminal


class TestSapCsv(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_terminal()
		for sapid in ("0834821", "1110000"):
			frappe.get_doc(doctype="Pos Sap Master", sapid=sapid, sapdesc=sapid).insert(ignore_if_duplicate=True)

	def save(self, recon, rows, saves=2, **extra):
		"""Save `saves` times: the first moves Pending to Claimed, the next ones are Claimed saves."""
		with tempfile.TemporaryDirectory() as folder, patch.dict(frappe.conf, {"pos_sap_outgoing_dir": folder}):
			for _save in range(saves):
				result = save_receipt(str(recon.name), "2026-11-01", json.dumps(rows), **{"ref_key_3": "Test Customer", **extra})
			files = os.listdir(folder)
			content = open(os.path.join(folder, files[0])).read() if files else ""
		return result, files, content

	def test_saving_an_in_process_receipt_writes_a_csv_and_queues_it(self):
		recon = make_recon("999990901", 150)
		result, files, content = self.save(
			recon, [{"sapgl": "0834821", "sappc": "1110000", "amount": 150}], ref_key_1="OPD/NE/22", ref_key_3="A B"
		)
		self.assertEqual(files, [result["csv_file"]])
		self.assertEqual(result["status"], "Sent to SAP")
		self.assertRegex(result["csv_file"], r"^POS_\d{8}_\d{6}\.csv$")
		bank_line, gl_line = list(csv.reader(content.splitlines()))
		self.assertEqual(len(bank_line), 20)
		self.assertEqual(
			bank_line[:3] + bank_line[4:5] + bank_line[6:7] + bank_line[9:10] + bank_line[12:13],
			["20261101", "20261101", "INR", "999990901", "_BANK".zfill(10), "150.0", "0001110000"],
		)
		self.assertEqual((gl_line[6], gl_line[9], gl_line[18], gl_line[19]), ("0000834821", "-150.0", "2", "DZ"))
		self.assertEqual((bank_line[14], bank_line[15], bank_line[17]), ("999990901", "OPD/NE/22", "A B"))
		queued = frappe.get_doc("Pos Pi Outgoing", {"rrn": "999990901"})
		self.assertEqual((queued.filename, queued.pi_data), (result["csv_file"], content))

	def test_each_gl_entry_gets_its_own_negative_line(self):
		recon = make_recon("999990902", 100)
		_result, _files, content = self.save(
			recon, [{"sapgl": "0834821", "amount": 60}, {"sapgl": "1110000", "amount": 40}]
		)
		rows = list(csv.reader(content.splitlines()))
		self.assertEqual([row[9] for row in rows], ["100.0", "-60.0", "-40.0"])
		self.assertEqual([row[18] for row in rows], ["1", "2", "3"])

	def test_saving_a_pending_transaction_does_not_write_a_file(self):
		recon = make_recon("999990903", 100)
		result, files, _content = self.save(recon, [{"sapgl": "0834821", "amount": 100}], saves=1)
		self.assertIsNone(result["csv_file"])
		self.assertEqual(files, [])
		self.assertFalse(frappe.db.exists("Pos Pi Outgoing", {"rrn": "999990903"}))

	def test_saving_again_while_queued_does_not_write_another_file(self):
		recon = make_recon("999990905", 100)
		result, files, _content = self.save(recon, [{"sapgl": "0834821", "amount": 100}], saves=3)
		self.assertIsNone(result["csv_file"])
		self.assertEqual(len(files), 1)
		self.assertEqual(frappe.db.count("Pos Pi Outgoing", {"rrn": "999990905"}), 1)

	def test_department_without_a_bank_gl_is_refused_when_writing_the_csv(self):
		make_terminal("_TESTTID9", 9009, bank_account=None)
		recon = make_recon("999990904", 100, "_TESTTID9")
		self.save(recon, [{"sapgl": "0834821", "amount": 100}], saves=1)
		with self.assertRaisesRegex(frappe.ValidationError, "no bank GL"):
			self.save(recon, [{"sapgl": "0834821", "amount": 100}], saves=1)
		self.assertFalse(frappe.db.exists("Pos Pi Outgoing", {"rrn": "999990904"}))
