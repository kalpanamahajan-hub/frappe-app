from pathlib import Path

from pos_recon.pos_reconciliation.logs import check_admin
from pos_recon.www.pos_portal import set_portal_context

no_cache = 1
PUBLIC = Path(__file__).resolve().parent.parent / "public"
ASSETS = ("css/portal.css", "css/masters.css", "js/logs.js")


def get_context(context):
	set_portal_context(context, "/pos-logs")
	check_admin()
	context.asset_version = max(int((PUBLIC / asset).stat().st_mtime) for asset in ASSETS)
