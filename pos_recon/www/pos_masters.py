from pathlib import Path

import frappe
from frappe import _

from pos_recon.pos_reconciliation.masters import can_manage_masters
from pos_recon.www.pos_portal import set_portal_context

no_cache = 1
PUBLIC = Path(__file__).resolve().parent.parent / "public"
ASSETS = ("css/portal.css", "css/masters.css", "js/masters.js")


def get_context(context):
	set_portal_context(context, "/pos-masters")
	if not can_manage_masters():
		frappe.throw(_("You are not permitted to manage masters"), frappe.PermissionError)
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.asset_version = max(int((PUBLIC / asset).stat().st_mtime) for asset in ASSETS)
