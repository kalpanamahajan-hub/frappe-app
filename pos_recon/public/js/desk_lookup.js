window.pos_recon = window.pos_recon || {};

pos_recon.attach_lookup = (frm, { fieldname, fill, method }) => {
	const control = frm.fields_dict[fieldname];
	if (!frm.is_new() || !control?.$input || control.$input.data("pos-lookup")) return;
	control.$input.data("pos-lookup", 1).attr("autocomplete", "off");
	const list = $('<ul class="pos-lookup-list" hidden></ul>').appendTo(control.$wrapper.find(".control-input-wrapper"));
	let timer;

	const show = async (text) => {
		const { message } = await frappe.call({ method, args: { text }, type: "GET" });
		if (control.$input.val().trim() !== text) return;
		const items = message.items.map(
			(item) => `<li data-code="${frappe.utils.escape_html(item.code)}" data-name="${frappe.utils.escape_html(item.name)}"><b>${frappe.utils.escape_html(item.code)}</b> ${frappe.utils.escape_html(item.name)}</li>`
		);
		if (message.message) items.push(`<li class="note">${frappe.utils.escape_html(message.message)}</li>`);
		list.html(items.join("") || '<li class="note">Nothing found</li>').prop("hidden", false);
	};

	control.$input.on("input", () => {
		clearTimeout(timer);
		const text = control.$input.val().trim();
		if (!text) return list.prop("hidden", true);
		timer = setTimeout(() => show(text), 300);
	});
	control.$input.on("blur", () => setTimeout(() => list.prop("hidden", true), 150));
	list.on("mousedown", "li[data-code]", async (event) => {
		event.preventDefault();
		const { code, name } = event.currentTarget.dataset;
		list.prop("hidden", true);
		await frm.set_value(fieldname, control.df.fieldtype === "Int" ? Number(code) : code);
		await frm.set_value(fill, name);
	});
};
