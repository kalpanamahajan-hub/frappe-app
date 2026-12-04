import frappe
from frappe import _
from frappe.utils import getdate

from pos_recon.pos_reconciliation.access import check_department_access, get_department_scope

STATUSES = ("Pending", "Claimed", "Sent to SAP", "Recorded In SAP")
ALL_STATUSES = "All Transactions"


@frappe.whitelist()
def get_transactions(status: str = "Pending", from_date: str | None = None, to_date: str | None = None):
	"""Statement rows with their status: Pending (no receipt), Claimed (receipt saved), Sent to SAP (queued for SAP), Recorded In SAP."""
	frappe.has_permission("Pos Recon", "read", throw=True)
	if status not in (*STATUSES, ALL_STATUSES):
		frappe.throw(_("Invalid status {0}").format(status))
	scope, scope_params = get_department_scope()
	rows = frappe.db.sql(
		f"""
		select r.name, r.rrn, r.tid, r.trandate, r.stldate, r.totalamount, r.paymentmode, r.trantype,
			r.mdr_amount, r.gst, r.netamount, d.ref_key_1, d.ref_key_2, d.ref_key_3, d.updated_by, d.updated_on,
			{ERP_DOCNO_SQL} as erp_docno, {SAP_FILENAME_SQL} as sap_filename,
			{DEPARTMENT_NAME_SQL} as dept_name, {status_sql()} as status
		from `tabPos Recon` r
		left join `tabPos Receipt Details` d on d.name = r.rrn
		where r.trandate between %(from_date)s and %(to_date)s {scope}
		order by r.trandate desc, r.rrn desc
		""",
		{"from_date": getdate(from_date or "1900-01-01"), "to_date": getdate(to_date or "9999-12-31"), **scope_params},
		as_dict=True,
	)
	if status != ALL_STATUSES:
		rows = [row for row in rows if row.status == status]
	return rows


@frappe.whitelist()
def get_status_counts(from_date: str | None = None, to_date: str | None = None) -> dict[str, int]:
	"""Number of transactions in each status between the dates, for the departments the user may see."""
	frappe.has_permission("Pos Recon", "read", throw=True)
	scope, scope_params = get_department_scope()
	rows = frappe.db.sql(
		f"""select {status_sql()} as status, count(*) from `tabPos Recon` r
		where r.trandate between %(from_date)s and %(to_date)s {scope} group by status""",
		{"from_date": getdate(from_date or "1900-01-01"), "to_date": getdate(to_date or "9999-12-31"), **scope_params},
	)
	counts = dict(rows)
	return {status: counts.get(status, 0) for status in STATUSES}


@frappe.whitelist()
def get_latest_date() -> str:
	"""Newest transaction date the user may see, or today when there is none."""
	frappe.has_permission("Pos Recon", "read", throw=True)
	scope, scope_params = get_department_scope()
	latest = frappe.db.sql(f"select max(r.trandate) from `tabPos Recon` r where 1 = 1 {scope}", scope_params)[0][0]
	return str(latest or getdate())


DEPARTMENT_NAME_SQL = """(
	select dm.dept_name from `tabPos Tid Dept Map` m
	join `tabPos Dept Master` dm on dm.dept_id = m.dept_id
	where m.tid = r.tid and m.active = 'Y' and r.trandate >= m.date_from
		and r.trandate <= coalesce(m.date_to, '9999-12-31')
	order by m.date_from desc, m.name desc, dm.name limit 1
)"""


ERP_DOCNO_SQL = """coalesce(
	(select n.receipt_docno from `tabPos Nonpi Receipt` n
		where n.rrn = r.rrn and ifnull(n.receipt_docno, '') != ''),
	(select o.erp_docno from `tabPos Pi Outgoing` o
		where o.rrn = r.rrn and ifnull(o.erp_docno, '') != '' order by o.name desc limit 1)
)"""
SAP_FILENAME_SQL = """(
	select o.filename from `tabPos Pi Outgoing` o
	where o.rrn = r.rrn and ifnull(o.filename, '') != '' order by o.name desc limit 1
)"""


def status_sql():
	recorded = """exists(select 1 from `tabPos Pi Outgoing` o where o.rrn = r.rrn and ifnull(o.erp_docno, '') != '')
		or exists(select 1 from `tabPos Nonpi Receipt` n where n.rrn = r.rrn and ifnull(n.receipt_docno, '') != '')"""
	sent = "exists(select 1 from `tabPos Pi Outgoing` o where o.rrn = r.rrn)"
	claimed = "exists(select 1 from `tabPos Receipt Details` d where d.name = r.rrn)"
	return (
		f"case when {recorded} then 'Recorded In SAP' when {sent} then 'Sent to SAP' "
		f"when {claimed} then 'Claimed' else 'Pending' end"
	)


def get_status(rrn: str) -> str:
	return frappe.db.sql(f"select {status_sql()} from `tabPos Recon` r where r.rrn = %s limit 1", rrn)[0][0]


def get_department_defaults(tid: str, trandate) -> dict:
	rows = frappe.db.sql(
		"""
		select dm.sapgl, dm.sappc, dm.sapbankgl from `tabPos Tid Dept Map` m
		join `tabPos Dept Master` dm on dm.dept_id = m.dept_id
		where m.tid = %(tid)s and m.active = 'Y' and %(date)s >= m.date_from
			and %(date)s <= coalesce(m.date_to, '9999-12-31')
		order by m.date_from desc, m.name desc, dm.name
		limit 1
		""",
		{"tid": tid, "date": trandate},
		as_dict=True,
	)
	return rows[0] if rows else {}


def keep_known_sap_accounts(defaults: dict) -> dict:
	"""A default GL missing from the SAP master cannot be saved, so leave it blank for the user to pick."""
	return {key: value if frappe.db.exists("Pos Sap Master", value) else None for key, value in defaults.items()}


@frappe.whitelist()
def get_transaction_details(name: str | int):
	"""Statement row, status, receipt with its GL entries, ERP documents and SAP choices for the form."""
	recon = frappe.get_doc("Pos Recon", name)
	recon.check_permission("read")
	check_department_access(recon.name)
	receipt = frappe.db.get_value("Pos Receipt Details", recon.rrn, "*", as_dict=True)
	return {
		"can_edit": frappe.has_permission("Pos Receipt Details", "write"),
		"statement": {**recon.as_dict(no_default_fields=True), "name": recon.name},
		"status": get_status(recon.rrn),
		"receipt": receipt,
		"gl_entries": frappe.get_doc("Pos Receipt Details", recon.rrn).get_gl_entries() if receipt else [],
		"defaults": keep_known_sap_accounts(get_department_defaults(recon.tid, recon.trandate)),
		"sap_masters": frappe.get_all("Pos Sap Master", fields=["sapid", "sapdesc"], order_by="sapid"),
		"erp": frappe.get_all(
			"Pos Pi Outgoing",
			filters={"rrn": recon.rrn},
			fields=["status", "doc_type", "erp_docno", "ref_doc_no", "updated_on", "status_text"],
		),
	}
