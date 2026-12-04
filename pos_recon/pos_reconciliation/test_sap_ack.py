import os
import tempfile
from unittest.mock import patch

import frappe
from frappe.utils import add_to_date, now_datetime
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.sap_ack import acknowledge_due_messages, fetch_erp_numbers
from pos_recon.pos_reconciliation.transactions import get_status
from pos_recon.pos_reconciliation.testing import make_receipt, make_recon, make_terminal

LINE = "20261101,20261101,INR,{file},{rrn},,0000251111,,,100.0,,,0001110000,,{rrn},K1,K2,Name,1,DZ\n"


class TestSapAck(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_terminal()
		cls.folder = tempfile.mkdtemp()
		cls.enterClassContext(patch.dict(frappe.conf, {"pos_sap_outgoing_dir": cls.folder}))

	def queue(self, rrn, filename, status="Queued", write_file=True):
		make_recon(rrn, 100)
		make_receipt(rrn, 100)
		frappe.get_doc(doctype="Pos Pi Outgoing", rrn=rrn, filename=filename, status=status, pi_data="x").insert()
		if write_file:
			with open(os.path.join(self.folder, filename), "w") as file:
				file.write(LINE.format(file=filename, rrn=rrn))

	def get_message(self, rrn):
		return frappe.get_doc("Pos Pi Outgoing", {"rrn": rrn})

	def test_queued_file_gets_a_document_number_and_the_answer_is_saved(self):
		self.queue("999991101", "POS_T_1.csv")
		self.assertEqual(get_status("999991101"), "Sent to SAP")
		result = fetch_erp_numbers()
		message = self.get_message("999991101")
		self.assertEqual(result["received"], 1)
		self.assertRegex(message.erp_docno, r"^\d{10}$")
		self.assertEqual((message.status, message.doc_type, message.ackattempt), ("S", "DZ", 1))
		self.assertTrue(message.ref_doc_no and message.idoc_no and message.status_text and message.acklastattempt)
		self.assertEqual(get_status("999991101"), "Recorded In SAP")

	def test_scheduled_job_waits_five_minutes_but_the_button_does_not(self):
		self.queue("999991106", "POS_T_6.csv")
		self.assertEqual(acknowledge_due_messages()["received"], 0)
		self.assertIsNone(self.get_message("999991106").erp_docno)
		frappe.db.set_value("Pos Pi Outgoing", {"rrn": "999991106"}, "creation", add_to_date(now_datetime(), minutes=-6))
		self.assertEqual(acknowledge_due_messages()["received"], 1)
		self.assertTrue(self.get_message("999991106").erp_docno)

	def test_button_processes_a_fresh_row_at_once(self):
		self.queue("999991107", "POS_T_7.csv")
		self.assertEqual(fetch_erp_numbers()["received"], 1)

	def test_document_numbers_are_unique_and_a_second_call_changes_nothing(self):
		self.queue("999991102", "POS_T_2.csv")
		self.queue("999991103", "POS_T_3.csv")
		fetch_erp_numbers()
		numbers = {self.get_message(rrn).erp_docno for rrn in ("999991102", "999991103")}
		self.assertEqual(len(numbers), 2)
		self.assertEqual(fetch_erp_numbers()["received"], 0)
		self.assertEqual(self.get_message("999991102").ackattempt, 1)

	def test_missing_files_and_legacy_rows_are_left_alone(self):
		self.queue("999991104", "POS_T_4.csv", write_file=False)
		self.queue("999991105", "POS_T_5.csv", status=None)
		result = fetch_erp_numbers()
		self.assertEqual(result["waiting"], 1)
		self.assertFalse(self.get_message("999991104").erp_docno)
		self.assertFalse(self.get_message("999991105").erp_docno)

	def test_users_without_write_access_are_refused(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		self.assertRaises(frappe.PermissionError, fetch_erp_numbers)


class TestSapAckSchedule(IntegrationTestCase):
	def test_job_is_scheduled(self):
		jobs = frappe.get_hooks("scheduler_events")["cron"]["*/5 * * * *"]
		self.assertIn("pos_recon.pos_reconciliation.sap_ack.acknowledge_due_messages", jobs)
