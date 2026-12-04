import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.testing import make_receipt, make_recon, make_terminal
from pos_recon.pos_reconciliation.transactions import get_latest_date, get_status_counts, get_transaction_details, get_transactions

DATES = {"from_date": "2026-11-01", "to_date": "2026-11-01"}


class TestTransactions(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_terminal()
		make_recon("999990601", 100)
		make_recon("999990602", 50)
		make_receipt("999990602", 50)
		make_recon("999990603", 70)
		make_receipt("999990603", 70)
		frappe.get_doc(doctype="Pos Nonpi Receipt", rrn="999990603", receipt_docno="ERP-1").insert()
		make_recon("999990604", 30)
		make_receipt("999990604", 30)
		frappe.get_doc(doctype="Pos Pi Outgoing", rrn="999990604", status="Queued").insert(ignore_links=True)

	def test_blank_dates_mean_no_date_limit(self):
		rows = get_transactions("All Transactions", from_date="", to_date="")
		self.assertTrue({"999990601", "999990602", "999990603"} <= {row.rrn for row in rows})

	def get_statuses(self, status):
		return {
			row.rrn: row.status for row in get_transactions(status, **DATES) if row.rrn.startswith("99999060")
		}

	def test_status_filters(self):
		self.assertEqual(
			self.get_statuses("All Transactions"),
			{
				"999990601": "Pending",
				"999990602": "Claimed",
				"999990603": "Recorded In SAP",
				"999990604": "Sent to SAP",
			},
		)
		self.assertEqual(set(self.get_statuses("Pending")), {"999990601"})
		self.assertEqual(set(self.get_statuses("Claimed")), {"999990602"})
		self.assertEqual(set(self.get_statuses("Sent to SAP")), {"999990604"})
		self.assertEqual(set(self.get_statuses("Recorded In SAP")), {"999990603"})

	def test_department_and_details(self):
		row = next(r for r in get_transactions("Pending", **DATES) if r.rrn == "999990601")
		self.assertTrue(row.dept_name)
		details = get_transaction_details(row.name)
		self.assertEqual(details["statement"]["rrn"], "999990601")
		self.assertEqual(str(details["statement"]["name"]), str(row.name))
		self.assertIsNone(details["receipt"])

	def test_rejects_unknown_status(self):
		self.assertRaises(frappe.ValidationError, get_transactions, "Bogus", **DATES)

	def test_claimed_rows_carry_ref_keys_and_audit_fields(self):
		row = next(r for r in get_transactions("Claimed", **DATES) if r.rrn == "999990602")
		for field in ("ref_key_1", "ref_key_2", "ref_key_3", "updated_by", "updated_on"):
			self.assertIn(field, row)

	def test_latest_date_is_the_newest_transaction_date(self):
		self.assertGreaterEqual(get_latest_date(), "2026-11-01")

	def test_status_counts_cover_every_status(self):
		counts = get_status_counts()
		self.assertEqual(list(counts), ["Pending", "Claimed", "Sent to SAP", "Recorded In SAP"])
		self.assertTrue(all(counts[status] >= 1 for status in counts))
