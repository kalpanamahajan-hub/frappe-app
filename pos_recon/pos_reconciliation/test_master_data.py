from frappe.tests import UnitTestCase

from pos_recon.patches.v1_0 import load_master_data, master_data


class TestMasterData(UnitTestCase):
	def test_row_counts_match_the_legacy_export(self):
		self.assertEqual(len(load_master_data.dept_masters()), 18)
		self.assertEqual(len(load_master_data.dept_user_maps()), 18)
		self.assertEqual(len(load_master_data.sap_masters()), 10)
		self.assertEqual(len(load_master_data.system_users()), 10)
		self.assertEqual(len(load_master_data.tid_masters()), 30)
		self.assertEqual(len(load_master_data.tid_dept_maps()), 36)

	def test_dates_are_read_as_month_day_year(self):
		self.assertEqual(master_data.to_date("08/01/21"), "2021-08-01")
		self.assertEqual(master_data.to_date("10/18/2021"), "2021-10-18")
		self.assertEqual(master_data.to_date("3/31/2050"), "2050-03-31")
		self.assertIsNone(master_data.to_date(None))

	def test_same_department_keeps_each_gl_row(self):
		hospital = [row for row in load_master_data.dept_masters() if row["dept_id"] == 1]
		self.assertEqual({row["sapgl"] for row in hospital}, {"449922", "834821"})
