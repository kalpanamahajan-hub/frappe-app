// Copyright (c) 2026, POS Team and contributors
// For license information, please see license.txt

frappe.query_reports["POS Reconciliation"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.add_months(frappe.datetime.get_today(), -1),
			reqd: 1,
		},
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "dept_id", label: __("Department ID"), fieldtype: "Int" },
		{ fieldname: "tid", label: __("TID"), fieldtype: "Link", options: "Pos Tid Master" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: ["", "Matched", "Amount Mismatch", "Unmatched"],
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		const colors = { Matched: "green", "Amount Mismatch": "orange", Unmatched: "red" };
		if (column.fieldname === "status" && data?.status) {
			return `<span class="indicator-pill ${colors[data.status]}">${value}</span>`;
		}
		if (column.fieldname === "rrn" && data?.receipt_amount != null) {
			return `<a href="/desk/pos-receipt-details/${encodeURIComponent(data.rrn)}">${value}</a>`;
		}
		return value;
	},
};
