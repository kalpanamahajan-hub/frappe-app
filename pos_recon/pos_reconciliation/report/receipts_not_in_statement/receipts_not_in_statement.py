# Copyright (c) 2026, POS Team and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{
			"fieldname": "rrn",
			"label": _("RRN"),
			"fieldtype": "Link",
			"options": "Pos Receipt Details",
			"width": 160,
		},
		{"fieldname": "doc_date", "label": _("Document Date"), "fieldtype": "Date", "width": 130},
		{"fieldname": "totalamount", "label": _("Total Amount"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "ref_key_1", "label": _("Reference Key 1"), "fieldtype": "Data", "width": 130},
		{"fieldname": "ref_key_2", "label": _("Reference Key 2"), "fieldtype": "Data", "width": 130},
		{"fieldname": "ref_key_3", "label": _("Reference Key 3"), "fieldtype": "Data", "width": 160},
	]
	data = frappe.db.sql(
		"""
		select d.name as rrn, d.doc_date, d.totalamount, d.ref_key_1, d.ref_key_2, d.ref_key_3
		from `tabPos Receipt Details` d
		where d.doc_date between %(from_date)s and %(to_date)s
			and not exists (select 1 from `tabPos Recon` r where r.rrn = d.name)
		order by d.doc_date, d.name
		""",
		filters,
		as_dict=True,
	)
	return columns, data
