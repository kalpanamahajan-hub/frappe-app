import frappe

from pos_recon.pos_reconciliation.external_lookup import MAX_SUGGESTIONS, get_json, search

EMPLOYEE_API_URL = "https://api.iitb.ac.in/common-api/api/v1/employee/search/"


def fetch_employees(text: str) -> list[dict]:
	"""Employees whose number starts with the text first, then the others that contain it (or have it in the name)."""
	needle = text.lower()
	employees = []
	for record in get_json(EMPLOYEE_API_URL + text):
		if not (isinstance(record, dict) and record.get("personnelNo")):
			continue
		code = str(record["personnelNo"])
		name = " ".join(filter(None, (record.get("firstname"), record.get("middlename"), record.get("lastname"))))
		if needle in code.lower() or needle in name.lower():
			employees.append({"code": code, "name": name})
	return sorted(employees, key=lambda e: (not e["code"].startswith(text), e["code"]))


def get_local_employees(text: str) -> list[dict]:
	return [
		{"code": row.empcode, "name": row.emp_name or ""}
		for row in frappe.get_all(
			"Pos System Users",
			filters={"empcode": ("like", f"{text}%")},
			fields=["empcode", "emp_name"],
			limit=MAX_SUGGESTIONS,
		)
	]


@frappe.whitelist()
def search_employees(text: str) -> dict:
	"""Employees matching the typed code, for the Employee Code box of Pos System Users."""
	return search("Pos System Users", "Employee", text, fetch_employees, get_local_employees)
