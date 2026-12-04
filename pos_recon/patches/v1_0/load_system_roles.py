import frappe

from pos_recon.pos_reconciliation.access import LEGACY_ROLES, ensure_roles, sync_frappe_user


def execute():
	"""Load the legacy role list, create the Frappe roles and a login for every system user."""
	ensure_roles()
	for role_id, (role_desc, _frappe_roles) in LEGACY_ROLES.items():
		if not frappe.db.exists("Pos System Roles", role_id):
			frappe.get_doc(doctype="Pos System Roles", role_id=role_id, role_desc=role_desc).insert()
	for empcode in frappe.get_all("Pos System Users", pluck="name"):
		sync_frappe_user(frappe.get_doc("Pos System Users", empcode))
