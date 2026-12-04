import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.page.pos_code_viewer.pos_code_viewer import get_file, get_files


class TestCodeViewer(IntegrationTestCase):
	def test_lists_the_app_source_without_caches(self):
		paths = [path for group in get_files() for path in group["files"]]
		self.assertIn("pos_recon/pos_reconciliation/transactions.py", paths)
		self.assertFalse([path for path in paths if "__pycache__" in path or path.endswith(".pyc")])
		self.assertEqual(len(paths), len(set(paths)))

	def test_reads_a_file(self):
		result = get_file("pos_recon/pos_reconciliation/transactions.py")
		self.assertIn("def get_transactions", result["code"])

	def test_cannot_read_outside_the_app(self):
		for path in ("../../../sites/common_site_config.json", "pos_recon/../../pyproject.toml", "/etc/passwd"):
			self.assertRaises(frappe.PermissionError, get_file, path)

	def test_users_without_a_viewer_role_are_refused(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		self.assertRaises(frappe.PermissionError, get_files)
