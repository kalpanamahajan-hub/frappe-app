import frappe
from frappe import _

LAYOUT_FIELDS = ("Column Break", "Section Break", "Tab Break")
MASTERS = {
	"Pos Dept Master": "Departments",
	"Pos Tid Master": "Terminals (TID)",
	"Pos Sap Master": "SAP GL Accounts",
	"Pos System Roles": "Roles",
	"Pos System Users": "System Users",
	"Pos Tid Dept Map": "TID to Department",
	"Pos Dept User Map": "Department Users",
}
DEPARTMENT_KEY_FIELDS = {"Pos Tid Dept Map": "dept_id", "Pos Dept User Map": "dept_id"}
MAX_ROWS = 5000


def can_manage_masters() -> bool:
	return frappe.has_permission("Pos Dept Master", "write")


def check_master(doctype: str):
	if doctype not in MASTERS:
		frappe.throw(_("{0} is not a master table").format(doctype))
	if not can_manage_masters():
		frappe.throw(_("You are not permitted to manage masters"), frappe.PermissionError)


def get_fields(doctype: str) -> list[dict]:
	return [
		{
			"fieldname": field.fieldname,
			"label": field.label,
			"fieldtype": field.fieldtype,
			"reqd": field.reqd,
			"options": [o for o in (field.options or "").split("\n") if o] if field.fieldtype == "Select" else field.options,
		}
		for field in frappe.get_meta(doctype).fields
		if field.fieldtype not in LAYOUT_FIELDS
	]


def get_department_choices() -> list[dict]:
	"""Department ids are not links (one id has several GL rows), so they are listed once by name."""
	rows = frappe.db.sql(
		"select dept_id, min(dept_name) from `tabPos Dept Master` group by dept_id order by dept_id", as_list=True
	)
	return [{"value": str(dept_id), "label": f"{dept_id} - {dept_name}"} for dept_id, dept_name in rows]


def get_choices(doctype: str) -> list[dict]:
	"""Names of a linked table with a short description for pick lists."""
	title_field = frappe.get_meta(doctype).title_field
	rows = frappe.get_all(doctype, fields=["name", title_field] if title_field else ["name"], limit=MAX_ROWS)
	return [
		{"value": row.name, "label": f"{row.name} - {row[title_field]}" if title_field and row[title_field] else row.name}
		for row in rows
	]


def check_department_key(doctype: str, data: dict):
	field = DEPARTMENT_KEY_FIELDS.get(doctype)
	if field and data.get(field) is not None and not frappe.db.exists("Pos Dept Master", {"dept_id": data[field]}):
		frappe.throw(_("Department {0} does not exist in the Departments master").format(data[field]))


@frappe.whitelist()
def get_masters() -> list[dict]:
	if not can_manage_masters():
		frappe.throw(_("You are not permitted to manage masters"), frappe.PermissionError)
	return [{"doctype": doctype, "label": _(label)} for doctype, label in MASTERS.items()]


@frappe.whitelist()
def get_master(doctype: str) -> dict:
	"""Fields, rows and pick lists for one master table."""
	check_master(doctype)
	fields = get_fields(doctype)
	rows = frappe.get_all(
		doctype,
		fields=["name", *(field["fieldname"] for field in fields)],
		order_by="creation asc, name asc",
		limit=MAX_ROWS,
	)
	choices = {field["fieldname"]: get_choices(field["options"]) for field in fields if field["fieldtype"] == "Link"}
	if doctype in DEPARTMENT_KEY_FIELDS:
		choices[DEPARTMENT_KEY_FIELDS[doctype]] = get_department_choices()
	return {"fields": fields, "rows": rows, "choices": choices}


@frappe.whitelist()
def save_master(doctype: str, values: str, name: str | None = None) -> str:
	"""Create a row, or update the row `name`, running the table's own checks."""
	check_master(doctype)
	allowed = {field["fieldname"] for field in get_fields(doctype)}
	data = {key: (value if value != "" else None) for key, value in frappe.parse_json(values).items() if key in allowed}
	check_department_key(doctype, data)
	if name:
		doc = frappe.get_doc(doctype, name)
		doc.update(data)
		doc.save()
	else:
		doc = frappe.get_doc(doctype=doctype, **data).insert()
	return doc.name


@frappe.whitelist()
def delete_master(doctype: str, name: str):
	check_master(doctype)
	if doctype == "Pos Dept Master":
		check_department_not_in_use(name)
	frappe.delete_doc(doctype, name)


def check_department_not_in_use(name: str):
	"""Mapping tables hold the department id as a number, so Frappe's link check cannot protect it."""
	dept_id = frappe.db.get_value("Pos Dept Master", name, "dept_id")
	if frappe.db.count("Pos Dept Master", {"dept_id": dept_id}) > 1:
		return
	for mapping in DEPARTMENT_KEY_FIELDS:
		if frappe.db.exists(mapping, {"dept_id": dept_id}):
			frappe.throw(_("Department {0} is used in {1}. Remove those rows first.").format(dept_id, _(MASTERS[mapping])))
