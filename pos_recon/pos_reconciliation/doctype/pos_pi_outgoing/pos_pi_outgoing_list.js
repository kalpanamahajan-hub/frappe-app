// Copyright (c) 2026, POS Team and contributors
// For license information, please see license.txt

frappe.listview_settings["Pos Pi Outgoing"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const colors = { Queued: "blue", Sent: "orange", Acknowledged: "green", Failed: "red" };
		return [__(doc.status || "Unknown"), colors[doc.status] || "gray", "status,=," + doc.status];
	},
};
