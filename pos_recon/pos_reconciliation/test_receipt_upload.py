import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.receipt_upload import upload_receipts
from pos_recon.pos_reconciliation.testing import make_recon, make_terminal
from pos_recon.pos_reconciliation.transactions import get_status, get_transactions


class TestReceiptUpload(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_terminal()

	def upload(self, body: str, header="RRN,receipt_docno\n"):
		file = frappe.get_doc(
			doctype="File", file_name="erp_numbers_test.csv", content=(header + body).encode(), is_private=1
		).insert()
		return upload_receipts(file.file_url)

	def test_uploaded_numbers_make_transactions_recorded_in_erp(self):
		make_recon("999990901", 100)
		result = self.upload("999990901,2607000001\n")
		self.assertEqual((result["created"], result["already_present"], result["skipped"]), (1, 0, 0))
		self.assertEqual(result["rrns"], ["999990901"])
		self.assertEqual(get_status("999990901"), "Recorded In SAP")
		row = next(r for r in get_transactions("Recorded In SAP", "", "") if r.rrn == "999990901")
		self.assertEqual(row.erp_docno, "2607000001")

	def test_existing_receipts_are_skipped_and_only_new_ones_added(self):
		make_recon("999990902", 100)
		self.upload("999990902,2607000002\n")
		result = self.upload("999990902,2607000003\n999990909,2607000009\n")
		self.assertEqual((result["created"], result["already_present"]), (1, 1))
		self.assertEqual(frappe.db.get_value("Pos Nonpi Receipt", "999990902", "receipt_docno"), "2607000002")
		self.assertIn("1 receipts are already there", result["summary"])

	def test_rrn_recorded_through_sap_is_skipped(self):
		frappe.get_doc(doctype="Pos Pi Outgoing", rrn="999990903", erp_docno="SAP-1").insert(ignore_links=True)
		result = self.upload("999990903,2607000004\n")
		self.assertEqual(result["skipped"], 1)
		self.assertFalse(frappe.db.exists("Pos Nonpi Receipt", "999990903"))

	def test_rrns_without_a_statement_row_are_reported(self):
		result = self.upload("999990904,2607000005\n")
		self.assertEqual(result["not_in_statement"], 1)
		self.assertIn("999990904", result["summary"])

	def test_excel_style_numbers_and_header_case_are_accepted(self):
		result = self.upload("999990905.0,2607000006.0\n", header="rrn,Receipt_DocNo\n")
		self.assertEqual(frappe.db.get_value("Pos Nonpi Receipt", "999990905", "receipt_docno"), "2607000006")
		self.assertEqual(result["created"], 1)

	def test_one_bad_row_rejects_the_whole_file(self):
		body = "999990906,2607000007\nnot-an-rrn,2607000008\n999990907,\n"
		self.assertRaises(frappe.ValidationError, self.upload, body)
		self.assertFalse(frappe.db.exists("Pos Nonpi Receipt", "999990906"))

	def test_same_rrn_with_two_numbers_is_rejected(self):
		self.assertRaises(frappe.ValidationError, self.upload, "999990908,111\n999990908,222\n")

	def test_missing_column_is_rejected(self):
		self.assertRaises(frappe.ValidationError, self.upload, "1\n", header="rrn\n")
