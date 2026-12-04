import frappe
import requests
from frappe import _

from pos_recon.pos_reconciliation.external_lookup import ALLOWED_TEXT, MAX_SUGGESTIONS, get_json

VENDOR_API_URL = "https://api.iitb.ac.in/common-api/api/v1/vendor/search/"


def fetch_vendors(text: str) -> list[dict]:
	"""Vendors whose name starts with the text first, then the others that contain it (or its vendor number)."""
	needle = text.lower()
	vendors = []
	for record in get_json(VENDOR_API_URL + text):
		if not (isinstance(record, dict) and record.get("vendorNo")):
			continue
		name = " ".join(filter(None, (record.get("name1"), record.get("name2")))).strip()
		code = str(record["vendorNo"])
		if name and (needle in name.lower() or needle in code.lower()):
			vendors.append({"code": code, "name": name})
	return sorted(vendors, key=lambda vendor: (not vendor["name"].lower().startswith(needle), vendor["name"]))


@frappe.whitelist()
def search_vendors(text: str) -> dict:
	"""Vendor names matching the typed text, for the Ref. Key 3 / Customer Name box of the receipt form."""
	frappe.has_permission("Pos Receipt Details", "write", throw=True)
	text = (text or "").strip()
	if not text or not ALLOWED_TEXT.match(text):
		return {"items": [], "message": ""}
	try:
		items, message = fetch_vendors(text), ""
	except (requests.RequestException, ValueError) as error:
		frappe.log_error(f"Vendor API failed for {text}: {error}", "POS external lookup")
		items, message = [], _("Vendor API is not reachable")
	return {"items": items[:MAX_SUGGESTIONS], "message": message}
