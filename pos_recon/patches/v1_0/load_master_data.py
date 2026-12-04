import frappe

from pos_recon.patches.v1_0 import master_data as data


def execute():
	"""Load the legacy masters; a table that already has rows is left alone."""
	loaders = (
		("Pos Sap Master", sap_masters),
		("Pos System Users", system_users),
		("Pos Dept Master", dept_masters),
		("Pos Dept User Map", dept_user_maps),
		("Pos Tid Master", tid_masters),
		("Pos Tid Dept Map", tid_dept_maps),
	)
	for doctype, rows in loaders:
		if not frappe.db.count(doctype):
			for values in rows():
				insert(doctype, **values)


def insert(doctype: str, **values):
	"""Legacy data has dangling references and overlapping dates, so checks are skipped on purpose."""
	doc = frappe.get_doc(doctype=doctype, **values)
	doc.flags.ignore_links = True
	doc.flags.ignore_validate = True
	doc.insert()


def sap_masters():
	return [{"sapid": sapid, "sapdesc": sapdesc} for sapid, sapdesc in data.SAP_MASTER]


def system_users():
	return [
		{"empcode": empcode, "emp_name": name, "role_id": role_id, "active": active}
		for empcode, name, role_id, active in data.SYSTEM_USERS
	]


def dept_masters():
	return [
		{
			"dept_id": dept_id,
			"dept_name": name,
			"sapgl": sapgl,
			"sappc": sappc,
			"sapbankgl": sapbankgl,
			"date_from": data.to_date(date_from),
			"date_to": data.to_date(date_to),
			"document_type": document_type,
			"cust_receipts_document_type": receipts_type,
			"current_year": current_year,
			"cust_invoice_document_type": invoice_type,
		}
		for (
			dept_id, name, sapgl, sappc, sapbankgl, date_from, date_to,
			document_type, receipts_type, current_year, invoice_type,
		) in data.DEPT_MASTER
	]  # fmt: skip


def dept_user_maps():
	return [{"dept_id": dept_id, "empcode": empcode} for dept_id, empcode in data.DEPT_USER_MAP]


def tid_masters():
	return [{"mid": mid, "tid": tid, "active": "Y"} for mid, tid in data.TID_MASTER]


def tid_dept_maps():
	return [
		{
			"tid": tid,
			"dept_id": dept_id,
			"date_from": data.to_date(date_from),
			"date_to": data.to_date(date_to),
			"active": "Y",
		}
		for tid, dept_id, date_from, date_to in data.TID_DEPT_MAP
	]
