import frappe

from pos_recon.pos_reconciliation.external_lookup import MAX_SUGGESTIONS, get_json, search

DEPARTMENT_API_URL = "https://api.iitb.ac.in/common-api/api/v1/department"
CACHE_KEY = "pos_recon_departments"
CACHE_SECONDS = 3600


def get_departments() -> list[dict]:
	"""The API has no search, so the active departments are fetched once an hour and filtered here."""
	cached = frappe.cache.get_value(CACHE_KEY)
	if cached is None:
		cached = [
			{"code": str(record["deptCode"]), "name": record.get("deptName") or ""}
			for record in get_json(DEPARTMENT_API_URL)
			if isinstance(record, dict) and record.get("deptCode") and record.get("adminActive") != "N"
		]
		frappe.cache.set_value(CACHE_KEY, cached, expires_in_sec=CACHE_SECONDS)
	return cached


def fetch_departments(text: str) -> list[dict]:
	needle = text.lower()
	return [d for d in get_departments() if d["code"].startswith(needle) or needle in d["name"].lower()]


def get_local_departments(text: str) -> list[dict]:
	rows = frappe.db.sql(
		"""select dept_id, min(dept_name) from `tabPos Dept Master`
		where cast(dept_id as char) like %(id)s or dept_name like %(name)s group by dept_id limit %(limit)s""",
		{"id": f"{text}%", "name": f"%{text}%", "limit": MAX_SUGGESTIONS},
		as_list=True,
	)
	return [{"code": str(dept_id), "name": dept_name or ""} for dept_id, dept_name in rows]


@frappe.whitelist()
def search_departments(text: str) -> dict:
	"""Departments matching the typed text, for the Department Id box of Pos Dept Master."""
	return search("Pos Dept Master", "Department", text, fetch_departments, get_local_departments)
