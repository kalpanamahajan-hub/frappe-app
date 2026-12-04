import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.upload_file import MAX_FILE_SIZE, check_upload_file


class TestUploadFileLimits(IntegrationTestCase):
	def make_file(self, name: str, content: bytes):
		return frappe.get_doc(
			doctype="File", file_name=name, content=content, is_private=1
		).insert()

	def test_csv_within_limit_is_accepted(self):
		file = self.make_file("limits_ok.csv", b"tid,rrn\n1,2\n")
		check_upload_file(file.file_url)

	def test_non_csv_file_is_rejected(self):
		file = self.make_file("limits_bad.txt", b"x")
		self.assertRaises(frappe.ValidationError, check_upload_file, file.file_url)

	def test_file_over_limit_is_rejected(self):
		file = self.make_file("limits_big.csv", b"x" * (MAX_FILE_SIZE + 1))
		self.assertRaises(frappe.ValidationError, check_upload_file, file.file_url)
