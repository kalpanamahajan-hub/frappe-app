import re

import frappe
import requests
from frappe import _

from pos_recon.pos_reconciliation.masters import check_master

MAX_SUGGESTIONS = 100
ALLOWED_TEXT = re.compile(r"^[\w .&()-]+$")
TIMEOUT_SECONDS = 10


def get_json(url: str):
	"""Headers (for example an API key) come from site config `pos_external_api_headers`."""
	response = requests.get(url, headers=frappe.conf.get("pos_external_api_headers") or {}, timeout=TIMEOUT_SECONDS)
	response.raise_for_status()
	return response.json()


def search(master: str, label: str, text: str, fetch, local) -> dict:
	"""`fetch(text)` gives API matches; rows already in the master are added after them."""
	check_master(master)
	text = (text or "").strip()
	if not text or not ALLOWED_TEXT.match(text):
		return {"items": [], "message": ""}
	try:
		items, message = fetch(text), ""
	except (requests.RequestException, ValueError) as error:
		frappe.log_error(f"{label} API failed for {text}: {error}", "POS external lookup")
		items, message = [], _("{0} API is not reachable").format(label)
	known = {item["code"] for item in items}
	items += [item for item in local(text) if item["code"] not in known]
	return {"items": items[:MAX_SUGGESTIONS], "message": message}
