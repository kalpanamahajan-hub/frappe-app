// Copyright (c) 2026, POS Team and contributors
// For license information, please see license.txt

frappe.listview_settings["Pos Recon"] = {
	onload(listview) {
		if (!frappe.model.can_create("Pos Recon")) return;
		listview.page.add_inner_button(__("Upload Statement"), () => upload_statement()).addClass("btn-primary");
		listview.page.add_inner_button(__("Reconciliation Report"), () =>
			frappe.set_route("query-report", "POS Reconciliation")
		);
		if (frappe.utils.get_url_arg("upload_statement")) upload_statement();
	},
};

function upload_statement() {
	const dialog = new frappe.ui.Dialog({
		title: __("Upload Bank POS Statement"),
		fields: [
			{
				fieldname: "file_url",
				fieldtype: "Attach",
				label: __("Statement File (CSV or XLSX)"),
				reqd: 1,
				options: { restrictions: { allowed_file_types: [".csv", ".xlsx"] } },
			},
			{
				fieldtype: "HTML",
				options: `<p class="text-muted small">${__(
					"Header row must contain: mid, tid, trandate, stldate, rrn, totalamount, mdr_rate, mdr_amount, servicetax, netamount, onus_offus, crdr, gst, penaltygst, paymentmode, trantype"
				)}</p>`,
			},
		],
		primary_action_label: __("Upload"),
		primary_action({ file_url }) {
			frappe
				.call("pos_recon.pos_reconciliation.statement_upload.upload_statement", { file_url })
				.then(() => {
					dialog.hide();
					frappe.show_alert({ message: __("Processing in the background. You will be notified when done."), indicator: "blue" });
				});
		},
	});
	dialog.show();
}
