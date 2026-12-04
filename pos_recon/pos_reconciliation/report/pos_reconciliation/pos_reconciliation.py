# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

from pos_recon.pos_reconciliation.reconciliation import get_match_status

STATUSES = ("Matched", "Amount Mismatch", "Unmatched")
STATUS_COLORS = {"Matched": "#29CD42", "Amount Mismatch": "#ECAD4B", "Unmatched": "#CB2929"}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows = get_data(filters)
	return get_columns(), rows, None, get_chart(rows), get_summary(rows)


def get_columns():
	return [
		{"fieldname": "trandate", "label": _("Transaction Date"), "fieldtype": "Date", "width": 120},
		{
			"fieldname": "tid",
			"label": _("TID"),
			"fieldtype": "Link",
			"options": "Pos Tid Master",
			"width": 110,
		},
		{
			"fieldname": "dept_id",
			"label": _("Department"),
			"fieldtype": "Int",
			"width": 160,
		},
		{"fieldname": "rrn", "label": _("RRN"), "fieldtype": "Data", "width": 140},
		{"fieldname": "paymentmode", "label": _("Payment Mode"), "fieldtype": "Data", "width": 110},
		{
			"fieldname": "statement_amount",
			"label": _("Statement Amount"),
			"fieldtype": "Currency",
			"width": 140,
		},
		{"fieldname": "receipt_amount", "label": _("Receipt Amount"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "difference", "label": _("Difference"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 140},
		{"fieldname": "netamount", "label": _("Net Amount"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "mdr_amount", "label": _("MDR Amount"), "fieldtype": "Currency", "width": 110},
	]


def get_data(filters):
	conditions = ""
	if filters.dept_id:
		conditions += " and m.dept_id = %(dept_id)s"
	if filters.tid:
		conditions += " and r.tid = %(tid)s"
	rows = frappe.db.sql(
		f"""
		select r.trandate, r.tid, m.dept_id, r.rrn, r.paymentmode, r.netamount, r.mdr_amount,
			r.totalamount as statement_amount, d.totalamount as receipt_amount
		from `tabPos Recon` r
		left join `tabPos Receipt Details` d on d.name = r.rrn
		left join `tabPos Tid Dept Map` m on m.tid = r.tid and m.active = 'Y'
			and r.trandate >= m.date_from and r.trandate <= coalesce(m.date_to, '9999-12-31')
		where r.trandate between %(from_date)s and %(to_date)s {conditions}
		order by r.trandate, r.tid, r.rrn
		""",
		filters,
		as_dict=True,
	)
	for row in rows:
		row.status = get_match_status(row.receipt_amount, row.statement_amount)
		if row.receipt_amount is not None:
			row.difference = flt(row.statement_amount) - flt(row.receipt_amount)
	if filters.status:
		rows = [row for row in rows if row.status == filters.status]
	return rows


def get_chart(rows):
	counts = {status: 0 for status in STATUSES}
	for row in rows:
		counts[row.status] += 1
	return {
		"data": {
			"labels": [_(s) for s in STATUSES],
			"datasets": [{"name": _("Entries"), "values": list(counts.values())}],
		},
		"type": "donut",
		"colors": [STATUS_COLORS[s] for s in STATUSES],
	}


def get_summary(rows):
	summary = []
	for status, indicator in zip(STATUSES, ("Green", "Orange", "Red"), strict=True):
		matching = [row for row in rows if row.status == status]
		summary.append(
			{"label": _(status), "value": len(matching), "indicator": indicator, "datatype": "Int"}
		)
	total = sum(flt(row.statement_amount) for row in rows)
	summary.append({"label": _("Statement Total"), "value": total, "datatype": "Currency"})
	return summary
