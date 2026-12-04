import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.access import sync_frappe_user
from pos_recon.pos_reconciliation.testing import make_recon, make_terminal
from pos_recon.pos_reconciliation.transactions import get_transaction_details, get_transactions

OWN_TID, OTHER_TID = "_TESTTID1", "_TESTTID2"


def make_system_user(empcode, role_id, active="Y"):
	doc = frappe.get_doc(doctype="Pos System Users", empcode=empcode, emp_name=f"Test {empcode}", role_id=role_id, active=active)
	doc.flags.ignore_links = True
	doc.insert()
	return frappe.db.get_value("User", {"pos_empcode": empcode})


def get_pos_roles(user):
	return {role for role in frappe.get_roles(user) if role.startswith("POS") or role == "System Manager"}


class TestAccess(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_terminal(OWN_TID, 9001)
		make_terminal(OTHER_TID, 9002)
		make_recon("999991001", 10, OWN_TID)
		make_recon("999991002", 20, OTHER_TID)
		cls.end_user = make_system_user("T90001", 30)
		frappe.get_doc(doctype="Pos Dept User Map", dept_id=9001, empcode="T90001").insert(ignore_links=True)

	def get_rrns(self, user):
		frappe.set_user(user)
		self.addCleanup(frappe.set_user, "Administrator")
		return {row.rrn for row in get_transactions("All Transactions") if row.rrn.startswith("99999100")}

	def test_legacy_role_ids_become_frappe_roles(self):
		cases = {100: {"POS Root", "System Manager"}, 1: {"POS Admin"}, 10: {"POS Uploader"}, 20: {"POS Reports"}, 30: {"POS End User"}}
		for index, (role_id, expected) in enumerate(cases.items()):
			user = make_system_user(f"T9100{index}", role_id)
			self.assertEqual(get_pos_roles(user), expected)
		both = make_system_user("T91009", 40)
		self.assertEqual(get_pos_roles(both), {"POS Report Uploader"})

	def test_changing_role_and_active_flag_updates_the_login(self):
		user = make_system_user("T91012", 30)
		doc = frappe.get_doc("Pos System Users", "T91012")
		doc.role_id, doc.active = 20, "N"
		sync_frappe_user(doc)
		self.assertEqual(get_pos_roles(user), {"POS Reports"})
		self.assertFalse(frappe.db.get_value("User", user, "enabled"))

	def test_end_user_sees_only_mapped_departments(self):
		self.assertEqual(self.get_rrns(self.end_user), {"999991001"})

	def test_end_user_cannot_open_another_departments_transaction(self):
		frappe.set_user(self.end_user)
		self.addCleanup(frappe.set_user, "Administrator")
		other = frappe.db.get_value("Pos Recon", {"rrn": "999991002"})
		self.assertRaises(frappe.PermissionError, get_transaction_details, other)
		self.assertTrue(get_transaction_details(frappe.db.get_value("Pos Recon", {"rrn": "999991001"}))["can_edit"])

	def test_uploader_and_admin_see_every_department(self):
		uploader = make_system_user("T91010", 10)
		self.assertEqual(self.get_rrns(uploader), {"999991001", "999991002"})
		self.assertEqual(self.get_rrns("Administrator"), {"999991001", "999991002"})

	def test_reports_user_sees_every_department_but_is_read_only(self):
		reports = make_system_user("T91011", 20)
		self.assertEqual(self.get_rrns(reports), {"999991001", "999991002"})
		frappe.set_user(reports)
		self.addCleanup(frappe.set_user, "Administrator")
		self.assertFalse(frappe.has_permission("Pos Receipt Details", "write"))
		self.assertFalse(frappe.has_permission("Pos Recon", "create"))
		self.assertTrue(frappe.has_permission("Pos Recon", "read"))
