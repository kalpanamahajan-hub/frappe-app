frappe.ui.form.on("Pos System Users", {
	refresh(frm) {
		pos_recon.attach_lookup(frm, {
			fieldname: "empcode",
			fill: "emp_name",
			method: "pos_recon.pos_reconciliation.employee_lookup.search_employees",
		});
	},
});
