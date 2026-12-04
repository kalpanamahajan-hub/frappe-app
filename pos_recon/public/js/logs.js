(() => {
	const API = "/api/method/pos_recon.pos_reconciliation.logs.get_log";
	const $ = (selector) => document.querySelector(selector);
	const state = { kind: "sap_activity", columns: [], rows: [] };
	const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
	const LONG_TEXT = new Set(["err_text", "error", "status_text"]);

	async function load() {
		$("#count").textContent = "Loading…";
		try {
			const response = await fetch(`${API}?kind=${state.kind}`);
			const data = await response.json().catch(() => ({}));
			if (!response.ok) throw new Error("You are not permitted to view the logs");
			({ columns: state.columns, rows: state.rows } = data.message);
		} catch (error) {
			state.columns = [];
			state.rows = [];
			$("#count").textContent = error.message;
			return render();
		}
		render();
	}

	function render() {
		const needle = $("#search").value.trim().toLowerCase();
		const rows = state.rows.filter((row) => !needle || Object.values(row).some((v) => String(v).toLowerCase().includes(needle)));
		$("#log-table thead").innerHTML = `<tr>${state.columns.map((c) => `<th>${escape(c.label)}</th>`).join("")}</tr>`;
		$("#log-table tbody").innerHTML = rows.length
			? rows.map((row) => `<tr>${state.columns.map((c) => cell(c.key, row[c.key])).join("")}</tr>`).join("")
			: `<tr><td colspan="${state.columns.length || 1}" class="muted">No log entries.</td></tr>`;
		if (state.columns.length) $("#count").textContent = `${rows.length} of ${state.rows.length} latest entries`;
	}

	function cell(key, value) {
		return LONG_TEXT.has(key) ? `<td><pre class="log-text">${escape(value)}</pre></td>` : `<td>${escape(value)}</td>`;
	}

	$("#log-tabs").addEventListener("click", (event) => {
		const tab = event.target.closest("[data-kind]");
		if (!tab) return;
		document.querySelectorAll("#log-tabs .tab").forEach((el) => el.classList.toggle("active", el === tab));
		state.kind = tab.dataset.kind;
		load();
	});
	$("#search").addEventListener("input", render);
	$("#refresh-btn").addEventListener("click", load);
	load();
})();
