// Copyright (c) 2026, POS Team and contributors
// For license information, please see license.txt

frappe.ui.form.on("Pos Receipt Details", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(
			__("Add GL Entry"),
			() => frappe.new_doc("Pos Receipt Gl Entry", { rrn: frm.doc.name }),
			__("Create")
		);
		if (frappe.model.can_create("Pos Nonpi Receipt")) {
			frm.add_custom_button(
				__("Non-PI Receipt"),
				async () => {
					if (await frappe.db.exists("Pos Nonpi Receipt", frm.doc.name)) {
						frappe.set_route("Form", "Pos Nonpi Receipt", frm.doc.name);
					} else {
						frappe.new_doc("Pos Nonpi Receipt", { rrn: frm.doc.name });
					}
				},
				__("Create")
			);
		}
		if (frappe.model.can_create("Pos Pi Outgoing")) {
			frm.add_custom_button(__("Send to SAP"), () =>
				frm.call("queue_pi_message").then((r) => {
					frappe.show_alert({ message: __("Queued as Pos Pi Outgoing {0}", [r.message]), indicator: "green" });
					frm.reload_doc();
				})
			);
		}
		show_gl_summary(frm);
	},
});

async function show_gl_summary(frm) {
	const rows = await frappe.db.get_list("Pos Receipt Gl Entry", {
		filters: { rrn: frm.doc.name },
		fields: ["crdr", "amount"],
		limit: 500,
	});
	if (!rows.length) {
		frm.dashboard.set_headline(__("No GL entries yet. Use Create > Add GL Entry."), "orange");
		return;
	}
	const total = (codes) => rows.filter((row) => codes.includes((row.crdr || "").toUpperCase())).reduce((sum, row) => sum + flt(row.amount), 0);
	frm.dashboard.set_headline(
		__("{0} GL entries · Debit {1} · Credit {2}", [rows.length, format_currency(total(["DR", "D", "S"])), format_currency(total(["CR", "C", "H"]))])
	);
}
