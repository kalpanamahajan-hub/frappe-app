from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.report.receipts_not_in_statement.receipts_not_in_statement import execute
from pos_recon.pos_reconciliation.testing import make_receipt, make_recon, make_terminal


class TestReceiptsNotInStatement(IntegrationTestCase):
	def test_lists_only_receipts_without_statement_rows(self):
		make_terminal()
		make_receipt("601", 100)
		make_receipt("602", 100)
		make_recon("601", 100)
		_columns, rows = execute({"from_date": "2026-11-01", "to_date": "2026-11-01"})
		rrns = {row.rrn for row in rows}
		self.assertIn("602", rrns)
		self.assertNotIn("601", rrns)
