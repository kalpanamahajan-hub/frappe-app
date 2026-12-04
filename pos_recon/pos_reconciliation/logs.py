import frappe
from frappe import _

ADMIN_ROLE = "System Manager"
LIMIT = 200
MAX_TEXT = 2000
LOGS = {
	"sap_activity": {
		"doctype": "Pos Pi Outgoing",
		"columns": {
			"creation": "Created", "rrn": "RRN", "filename": "Filename", "status": "Status", "erp_docno": "SAP Doc No",
			"ackattempt": "Attempts", "acklastattempt": "Last Attempt", "status_text": "Message",
		},
	},
	"sap_errors": {
		"doctype": "Pos Pi Err Log",
		"columns": {
			"err_recorded_on": "Time", "rrn": "RRN", "process_name": "Process", "filename": "Filename", "err_text": "Error",
		},
	},
	"app_errors": {
		"doctype": "Error Log",
		"columns": {"creation": "Time", "method": "Title", "error": "Error"},
		"or_filters": [["method", "like", "POS%"], ["error", "like", "%pos_recon%"]],
	},
}  # fmt: skip


def check_admin():
	if ADMIN_ROLE not in frappe.get_roles():
		frappe.throw(_("Only an administrator can view the logs"), frappe.PermissionError)


@frappe.whitelist()
def get_log(kind: str) -> dict:
	"""Latest rows of one log, for System Managers only."""
	check_admin()
	log = LOGS.get(kind)
	if not log:
		frappe.throw(_("Unknown log {0}").format(kind))
	rows = frappe.get_all(
		log["doctype"],
		fields=list(log["columns"]),
		or_filters=log.get("or_filters"),
		order_by="creation desc",
		limit=LIMIT,
	)
	for row in rows:
		for key, value in row.items():
			row[key] = str(value)[:MAX_TEXT] if value is not None else ""
	return {"columns": [{"key": key, "label": label} for key, label in log["columns"].items()], "rows": rows}
