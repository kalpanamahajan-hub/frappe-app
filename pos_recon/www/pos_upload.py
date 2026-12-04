from pathlib import Path

import frappe
from frappe import _

from pos_recon.www.pos_portal import set_portal_context

no_cache = 1
PUBLIC = Path(__file__).resolve().parent.parent / "public"
ASSETS = ("css/portal.css", "css/upload.css", "js/upload.js", "js/upload_history.js")


def set_upload_context(context, route: str, doctype: str, upload: dict):
	"""Shared setup for the upload pages; the template reads `upload` for texts and the API method."""
	set_portal_context(context, route)
	context.asset_version = max(int((PUBLIC / asset).stat().st_mtime) for asset in ASSETS)
	context.can_upload = frappe.has_permission(doctype, "create")
	context.csrf_token = frappe.sessions.get_csrf_token()
	context.upload = upload


def get_context(context):
	set_upload_context(
		context,
		"/pos-upload",
		"Pos Recon",
		{
			"title": _("Upload POS statement"),
			"method": "pos_recon.pos_reconciliation.statement_upload.upload_statement",
			"history": True,
			"tabs": [
				{"label": _("Upload POS statement"), "url": "/pos-upload", "active": True},
				{"label": _("View POS Statement"), "url": "/pos-transactions"},
			],
			"hint": _("Please select a CSV or Excel (.xlsx) file. File size should not be more than 1MB"),
			"notes": [
				_("Kindly upload pos statement in CSV or Excel (.xlsx) format and file size should not be more than 1MB."),
				_("Reuploading of same file or data again will update the records."),
			],
		},
	)
