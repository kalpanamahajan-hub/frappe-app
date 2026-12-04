// Copyright (c) 2026, POS Team and contributors
// For license information, please see license.txt

frappe.ui.form.on("Pos Recon", {
	async refresh(frm) {
		if (frm.is_new()) return;
		const { message } = await frappe.db.get_value("Pos Receipt Details", frm.doc.rrn, "totalamount");
		const receipt_amount = message?.totalamount;
		let status = __("Unmatched");
		let color = "red";
		if (receipt_amount != null) {
			const matched = flt(receipt_amount, 2) === flt(frm.doc.totalamount, 2);
			status = matched ? __("Matched") : __("Amount Mismatch: receipt {0}", [format_currency(receipt_amount)]);
			color = matched ? "green" : "orange";
			frm.add_custom_button(__("Open Receipt"), () => frappe.set_route("Form", "Pos Receipt Details", frm.doc.rrn));
		} else if (frappe.model.can_create("Pos Receipt Details")) {
			frm.add_custom_button(__("Create Receipt"), () =>
				frappe.new_doc("Pos Receipt Details", {
					rrn: frm.doc.rrn,
					doc_date: frm.doc.trandate,
					totalamount: frm.doc.totalamount,
				})
			);
		}
		frm.page.set_indicator(status, color);
	},
});
