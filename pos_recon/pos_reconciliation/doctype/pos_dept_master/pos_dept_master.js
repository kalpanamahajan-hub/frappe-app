frappe.ui.form.on("Pos Dept Master", {
	refresh(frm) {
		pos_recon.attach_lookup(frm, {
			fieldname: "dept_id",
			fill: "dept_name",
			method: "pos_recon.pos_reconciliation.department_lookup.search_departments",
		});
	},
});
