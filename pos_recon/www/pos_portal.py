from pathlib import Path

import frappe
from frappe import _

from pos_recon.pos_reconciliation.access import PORTAL_ROLES
from pos_recon.pos_reconciliation.masters import can_manage_masters

no_cache = 1
PORTAL_CSS = Path(__file__).resolve().parent.parent / "public/css/portal.css"



def set_portal_context(context, route: str):
	"""Login/role guard and header values shared by portal pages."""
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = f"/login?redirect-to={route}"
		raise frappe.Redirect
	if not set(PORTAL_ROLES) & set(frappe.get_roles()):
		frappe.throw(_("You are not permitted to access the POS Receipt Portal"), frappe.PermissionError)

	context.no_breadcrumbs = True
	context.full_name = frappe.utils.get_fullname(frappe.session.user)
	context.initials = "".join(part[0] for part in context.full_name.split()[:2]).upper()
	context.asset_version = int(PORTAL_CSS.stat().st_mtime)


def get_context(context):
	set_portal_context(context, "/pos-portal")
	context.portal_links = get_links(
		can_upload=frappe.has_permission("Pos Recon", "create"),
		can_manage=can_manage_masters(),
		can_view_logs="System Manager" in frappe.get_roles(),
	)


def get_links(can_upload=False, can_manage=False, can_view_logs=False):
	links = []
	if can_upload:
		links.append(
			{
				"label": _("Upload POS statement"),
				"description": _("Upload a bank statement and review its transactions"),
				"url": "/pos-upload",
				"icon": "upload",
			}
		)
	links.append(
		{
			"label": _("List POS transactions"),
			"description": _("View and search uploaded transactions"),
			"url": "/pos-transactions",
			"icon": "list",
		}
	)
	if can_upload:
		links.append(
			{
				"label": _("Upload Non-PI Receipt Data"),
				"description": _("Upload ERP receipt numbers for POS transactions"),
				"url": "/pos-receipt-upload",
				"icon": "data",
			}
		)
	if can_manage:
		links.append(
			{
				"label": _("Manage And Add Masters"),
				"description": _("Add or update departments, terminals, SAP accounts and users"),
				"url": "/pos-masters",
				"icon": "masters",
			}
		)
	if can_view_logs:
		links.append(
			{
				"label": _("Logs"),
				"description": _("SAP activity, SAP errors and app errors (administrators only)"),
				"url": "/pos-logs",
				"icon": "logs",
			}
		)
	return links
