from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.report.pos_reconciliation.pos_reconciliation import execute
from pos_recon.pos_reconciliation.testing import TEST_DEPT_ID, make_receipt, make_recon, make_terminal

FILTERS = {"from_date": "2026-11-01", "to_date": "2026-11-01"}


class TestPosReconciliationReport(IntegrationTestCase):
	def setUp(self):
		make_terminal()

	def get_statuses(self, **filters):
		_columns, rows, *_ = execute({**FILTERS, **filters})
		return {row.rrn: (row.status, row.dept_id) for row in rows}

	def test_statuses_and_department(self):
		make_receipt("501", 100)
		make_receipt("502", 80)
		make_recon("501", 100)
		make_recon("502", 90)
		make_recon("503", 10)
		dept = TEST_DEPT_ID
		statuses = self.get_statuses()
		self.assertEqual(statuses["501"], ("Matched", dept))
		self.assertEqual(statuses["502"], ("Amount Mismatch", dept))
		self.assertEqual(statuses["503"], ("Unmatched", dept))
		self.assertEqual(set(self.get_statuses(status="Unmatched")), {"503"})
