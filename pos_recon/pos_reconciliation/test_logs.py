from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from pos_recon.pos_reconciliation.logs import LOGS, get_log


class TestLogs(IntegrationTestCase):
	def test_administrator_gets_every_log(self):
		for kind, log in LOGS.items():
			result = get_log(kind)
			self.assertEqual([c["key"] for c in result["columns"]], list(log["columns"]))
			self.assertIsInstance(result["rows"], list)

	def test_sap_activity_rows_carry_the_attempt_details(self):
		frappe.get_doc(doctype="Pos Pi Outgoing", rrn="999991201", status="Queued", filename="LOG_T.csv").insert(ignore_links=True)
		row = next(r for r in get_log("sap_activity")["rows"] if r["filename"] == "LOG_T.csv")
		self.assertEqual((row["rrn"], row["status"]), ("999991201", "Queued"))

	def test_only_system_manager_may_read_logs(self):
		with patch("frappe.get_roles", return_value=["POS Admin", "POS Root"]):
			self.assertRaises(frappe.PermissionError, get_log, "sap_activity")

	def test_unknown_log_is_rejected(self):
		self.assertRaises(frappe.ValidationError, get_log, "everything")
