import frappe

from pos_recon.pos_reconciliation.access import sync_frappe_user


def execute():
	"""Give every system user its own Frappe role per legacy role id."""
	for empcode in frappe.get_all("Pos System Users", pluck="name"):
		sync_frappe_user(frappe.get_doc("Pos System Users", empcode))
