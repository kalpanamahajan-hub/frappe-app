from pathlib import Path

import frappe
from frappe import _

from pos_recon.pos_reconciliation.access import PORTAL_ROLES

no_cache = 1
PUBLIC = Path(__file__).resolve().parent.parent / "public"
ASSETS = ("css/transactions.css", "css/receipt.css", "js/receipt_form.js", "js/transactions.js")


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/pos-transactions"
		raise frappe.Redirect
	if not set(PORTAL_ROLES) & set(frappe.get_roles()):
		frappe.throw(_("You are not permitted to access the POS Receipt Portal"), frappe.PermissionError)

	context.no_breadcrumbs = True
	context.full_name = frappe.utils.get_fullname(frappe.session.user)
	context.initials = "".join(part[0] for part in context.full_name.split()[:2]).upper()
	context.can_upload = frappe.has_permission("Pos Recon", "create")
	context.can_fetch = frappe.has_permission("Pos Pi Outgoing", "write")
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.asset_version = max(int((PUBLIC / asset).stat().st_mtime) for asset in ASSETS)
