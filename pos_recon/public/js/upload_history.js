window.PosUploadHistory = (() => {
	const API = "/api/method/pos_recon.pos_reconciliation.statement_history.";
	const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
	const count = (value) => Number(value || 0).toLocaleString("en-IN");

	function rowHtml(row) {
		const link = `${API}open_statement?name=${encodeURIComponent(row.name)}`;
		return `<tr>
			<td>${escape(row.date)}</td><td>${escape(row.time)}</td><td>${escape(row.uploaded_by)}</td>
			<td><a class="file-link" href="${link}" target="_blank" rel="noopener">${escape(row.filename)}</a></td>
			<td class="num">${count(row.total_rows)}</td><td class="num">${count(row.new_rows)}</td><td class="num">${row.is_loaded ? count(row.rows_added) : "Adding…"}</td><td class="num">${count(row.skipped_rows)}</td>
		</tr>`;
	}

	let polls = 0;

	async function refresh() {
		const body = document.querySelector("#history-table tbody");
		try {
			const response = await fetch(API + "get_uploads");
			const data = await response.json().catch(() => ({}));
			if (!response.ok) throw new Error();
			body.innerHTML = data.message.length
				? data.message.map(rowHtml).join("")
				: `<tr><td colspan="8" class="empty">No statements uploaded yet.</td></tr>`;
			if (data.message.some((row) => !row.is_loaded) && polls++ < 30) setTimeout(refresh, 3000);
		} catch (error) {
			body.innerHTML = `<tr><td colspan="8" class="empty">Upload history could not be loaded.</td></tr>`;
		}
	}

	function load() {
		polls = 0;
		return refresh();
	}

	document.addEventListener("DOMContentLoaded", load);
	return { load };
})();
