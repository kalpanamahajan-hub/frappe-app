frappe.pages["pos-code-viewer"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("POS Code Viewer"), single_column: false });
	const method = "pos_recon.pos_reconciliation.page.pos_code_viewer.pos_code_viewer.";
	page.sidebar.html(`<div class="code-files" style="max-height:80vh;overflow:auto"></div>`);
	page.main.html(`
		<div class="code-head text-muted"></div>
		<pre class="code-body" style="max-height:75vh;overflow:auto;padding:14px;border-radius:8px;background:var(--control-bg);font-size:12.5px;line-height:1.55;tab-size:4"></pre>`);
	const head = page.main.find(".code-head");
	const body = page.main.find(".code-body");

	function show(path) {
		frappe.call({ method: method + "get_file", args: { path } }).then(({ message }) => {
			head.text(`${message.path} · ${message.lines} lines · read-only`);
			body.text(message.code).scrollTop(0);
			page.sidebar.find(".file").removeClass("active").filter((_, el) => el.dataset.path === path).addClass("active");
		});
	}

	frappe.call({ method: method + "get_files" }).then(({ message }) => {
		const html = message
			.map((group) => `
				<div class="mb-3"><div class="text-muted small font-weight-bold mb-1">${frappe.utils.escape_html(group.label)}</div>
				${group.files.map((path) => `<div><a class="file" href="#" data-path="${frappe.utils.escape_html(path)}">${frappe.utils.escape_html(path.split("/").slice(1).join("/"))}</a></div>`).join("")}</div>`)
			.join("");
		page.sidebar.find(".code-files").html(html);
		page.sidebar.on("click", ".file", (event) => {
			event.preventDefault();
			show(event.currentTarget.dataset.path);
		});
		show("pos_recon/pos_reconciliation/transactions.py");
	});
};
