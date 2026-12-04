import frappe

from pos_recon.pos_reconciliation.access import PORTAL_ROLES
from pos_recon.pos_reconciliation.logs import ADMIN_ROLE
from pos_recon.pos_reconciliation.masters import can_manage_masters


@frappe.whitelist()
def get_my_sections() -> list[str]:
	"""Hub sidebar sections the logged-in user may open (same rules as the portal pages)."""
	if frappe.session.user == "Guest" or not set(PORTAL_ROLES) & set(frappe.get_roles()):
		return []
	can_upload = frappe.has_permission("Pos Recon", "create")
	sections = ["home"]
	if can_upload:
		sections.append("upload-statement")
	sections.append("list-transactions")
	if can_upload:
		sections.append("upload-receipt")
	if can_manage_masters():
		sections.append("masters")
	if ADMIN_ROLE in frappe.get_roles():
		sections.append("logs")
	return sections
