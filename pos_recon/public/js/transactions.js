(() => {
	const API = "/api/method/pos_recon.pos_reconciliation.transactions.";
	const FILE_API = "/api/method/pos_recon.pos_reconciliation.sap_outgoing.open_sap_file";
	const ERP_STATUS = "Recorded In SAP";
	const SENT_STATUS = "Sent to SAP";
	const ALL_STATUS = "All Transactions";
	const TOTAL_STATUSES = ["Pending", "Claimed", SENT_STATUS, ERP_STATUS];
	const WORKFLOW_STATUSES = ["Claimed", SENT_STATUS];
	const BASE_COLUMNS = [
		{ key: "rrn", label: "RRN", sort: true },
		{ key: "status", label: "Transaction Status", sort: true, filter: true },
		{ key: "tid", label: "TID", sort: true, filter: true },
		{ key: "dept_name", label: "Department/Section Name", sort: true, filter: true },
		{ key: "trandate", label: "Transaction Date", sort: true, filter: true },
		{ key: "stldate", label: "Settlement Date", sort: true },
		{ key: "totalamount", label: "Total Amount", sort: true, num: true },
	];
	const COLUMN_SETS = {
		standard: [
			...BASE_COLUMNS,
			{ key: "paymentmode", label: "Payment Mode", sort: true },
			{ key: "trantype", label: "Transaction Type", sort: true },
		],
		inprocess: [
			BASE_COLUMNS[0], BASE_COLUMNS[1], BASE_COLUMNS[2], BASE_COLUMNS[3], BASE_COLUMNS[4], BASE_COLUMNS[6],
			{ key: "ref_key_1", label: "Ref Key 1", sort: true, na: true },
			{ key: "ref_key_2", label: "Ref Key 2", sort: true, na: true },
			{ key: "ref_key_3", label: "Ref Key 3", sort: true, na: true },
			{ key: "updated_by", label: "Updated By", sort: true, na: true },
			{ key: "updated_on", label: "Updated On", sort: true, na: true },
			{ key: "sap_filename", label: "Filename", sort: true, na: true },
		],
		erp: [
			...BASE_COLUMNS,
			{ key: "mdr_amount", label: "MDR Amount", sort: true, num: true },
			{ key: "gst", label: "GST", sort: true, num: true },
			{ key: "netamount", label: "Net Amount", sort: true, num: true },
			{ key: "erp_docno", label: "ERP Doc No", sort: true, na: true },
			{ key: "ref_key_1", label: "Ref Key 1", sort: true, na: true },
			{ key: "ref_key_2", label: "Ref Key 2", sort: true, na: true },
			{ key: "ref_key_3", label: "Ref Key 3", sort: true, na: true },
			{ key: "sap_filename", label: "Filename", sort: true, na: true },
		],
	};
	const EYE_ICON = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>`;
	const FY_COUNT = 8;
	const $ = (selector) => document.querySelector(selector);
	const state = { columns: COLUMN_SETS.standard, rows: [], view: [], page: 1, sortKey: "trandate", sortDir: -1, columnFilters: {}, uploadedRrns: null };

	const escape = (value) =>
		String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
	const money = (value) =>
		value == null ? "" : Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2 });

	async function call(method, params = {}) {
		const response = await fetch(API + method + "?" + new URLSearchParams(params));
		const data = await response.json().catch(() => ({}));
		if (!response.ok) throw new Error(serverMessage(data) || response.statusText);
		return data.message;
	}

	function serverMessage(data) {
		try {
			return JSON.parse(JSON.parse(data._server_messages)[0]).message;
		} catch {
			return data.exception;
		}
	}

	function toast(message, isError = false) {
		const el = $("#toast");
		el.textContent = message;
		el.classList.toggle("error", isError);
		el.classList.add("show");
		clearTimeout(el._timer);
		el._timer = setTimeout(() => el.classList.remove("show"), 5000);
	}

	const pad = (number) => String(number).padStart(2, "0");
	const toDisplay = (iso) => (iso ? iso.split("-").reverse().join("-") : "");

	function toIso(text) {
		const match = /^(\d{2})-(\d{2})-(\d{4})$/.exec(text.trim());
		const iso = match && `${match[3]}-${match[2]}-${match[1]}`;
		return iso && !Number.isNaN(Date.parse(iso)) ? iso : "";
	}

	function setDate(input, iso) {
		input.value = toDisplay(iso);
	}

	function attachDatePicker(input) {
		input.type = "text";
		input.autocomplete = "off";
		input.placeholder = `${input.getAttribute("aria-label")} (dd-mm-yyyy)`;
		const picker = document.createElement("input");
		picker.type = "date";
		picker.tabIndex = -1;
		picker.className = "date-proxy";
		input.after(picker);
		input.addEventListener("click", () => {
			picker.value = toIso(input.value);
			picker.style.left = `${input.offsetLeft}px`;
			picker.style.top = `${input.offsetTop + input.offsetHeight}px`;
			picker.showPicker?.();
		});
		picker.addEventListener("change", () => {
			setDate(input, picker.value);
			load();
		});
	}

	async function setDefaultDates() {
		if (state.uploadedRrns) return;
		const latest = await call("get_latest_date").catch(() => "");
		if (!latest) return;
		const [year, month, day] = latest.split("-").map(Number);
		const start = new Date(year, month - 2, 1);
		start.setDate(Math.min(day, new Date(year, month - 1, 0).getDate()));
		setDate($("#from-date"), `${start.getFullYear()}-${pad(start.getMonth() + 1)}-${pad(start.getDate())}`);
		setDate($("#to-date"), latest);
		const financialYear = month >= 4 ? year : year - 1;
		const option = [...$("#fy-select").options].find((el) => Number(el.value) === financialYear);
		if (option) $("#fy-select").value = option.value;
	}

	function setupDates() {
		const today = new Date();
		document.querySelectorAll("#from-date, #to-date").forEach(attachDatePicker);
		const currentStart = today.getMonth() >= 3 ? today.getFullYear() : today.getFullYear() - 1;
		for (let year = currentStart; year > currentStart - FY_COUNT; year--) {
			$("#fy-select").add(new Option(`${year}-${String(year + 1).slice(2)}`, year));
		}
		$("#fy-select").addEventListener("change", (event) => {
			const year = Number(event.target.value);
			if (!year) return;
			setDate($("#from-date"), `${year}-04-01`);
			setDate($("#to-date"), `${year + 1}-03-31`);
			load();
		});
	}

	function showUploadScope() {
		const banner = $("#upload-scope");
		banner.hidden = !state.uploadedRrns;
		if (state.uploadedRrns) {
			banner.querySelector("span").textContent = `Showing ${state.uploadedRrns.length} RRNs from your uploaded file.`;
		}
	}

	async function load(keepScope = false) {
		if (!keepScope) state.uploadedRrns = null;
		showUploadScope();
		const status = document.querySelector("input[name=status]:checked").value;
		if ($("#fetch-btn")) $("#fetch-btn").style.display = status === SENT_STATUS ? "" : "none";
		const [fromText, toText] = [$("#from-date").value, $("#to-date").value];
		const [from, to] = [toIso(fromText), toIso(toText)];
		if ((fromText.trim() && !from) || (toText.trim() && !to)) return toast("Enter dates as dd-mm-yyyy", true);
		if (from && to && from > to) return toast("From date cannot be after To date", true);
		state.columns = status === ERP_STATUS ? COLUMN_SETS.erp : WORKFLOW_STATUSES.includes(status) ? COLUMN_SETS.inprocess : COLUMN_SETS.standard;
		renderHead();
		$("#txn-table tbody").innerHTML = `<tr><td colspan="${state.columns.length + 1}" class="empty">Loading…</td></tr>`;
		try {
			[state.rows, state.counts] = await Promise.all([
				call("get_transactions", { status, from_date: from, to_date: to }),
				call("get_status_counts", { from_date: from, to_date: to }),
			]);
			if (state.uploadedRrns) {
				const wanted = new Set(state.uploadedRrns);
				state.rows = state.rows.filter((row) => wanted.has(row.rrn));
			}
		} catch (error) {
			state.rows = [];
			state.counts = null;
			toast(error.message, true);
		}
		state.columnFilters = {};
		state.page = 1;
		buildColumnFilters();
		render();
	}

	function renderHead() {
		$("#txn-table thead tr:first-child").innerHTML =
			`<th class="action-col"></th>` +
			state.columns
				.map((c) => `<th data-key="${c.key}" ${c.sort ? "data-sort" : ""} ${c.filter ? "data-filter" : ""} class="${c.num ? "num" : ""}">${c.label}</th>`)
				.join("");
	}

	function buildColumnFilters() {
		const row = $(".filter-head");
		row.innerHTML = "";
		document.querySelectorAll("#txn-table thead tr:first-child th").forEach((th) => {
			const cell = document.createElement("th");
			if (th.hasAttribute("data-filter")) {
				const key = th.dataset.key;
				const values = [...new Set(state.rows.map((r) => r[key] ?? ""))].sort();
				const select = document.createElement("select");
				select.add(new Option("All", ""));
				values.forEach((value) => select.add(new Option(value || "(blank)", value)));
				select.addEventListener("change", () => {
					state.columnFilters[key] = select.value;
					state.page = 1;
					render();
				});
				cell.append(select);
			}
			row.append(cell);
		});
	}

	function applyView() {
		const query = $("#search").value.trim().toLowerCase();
		let rows = state.rows.filter((row) =>
			Object.entries(state.columnFilters).every(([key, value]) => !value || String(row[key] ?? "") === value)
		);
		if (query) {
			rows = rows.filter((row) =>
				state.columns.some(({ key }) => String(row[key] ?? "").toLowerCase().includes(query))
			);
		}
		const { sortKey, sortDir } = state;
		rows.sort((a, b) => {
			const x = a[sortKey] ?? "";
			const y = b[sortKey] ?? "";
			return (typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y))) * sortDir;
		});
		state.view = rows;
	}

	function totalCard(label, count, status, current) {
		return `<div class="total-card ${status === current ? "active" : ""}" data-status="${escape(status)}"><span>${escape(label)}</span><b>${Number(count).toLocaleString("en-IN")}</b></div>`;
	}

	function renderTotals() {
		const current = document.querySelector("input[name=status]:checked").value;
		if (!state.counts) return ($("#totals").innerHTML = "");
		const cards = TOTAL_STATUSES.map((status) => totalCard(status, state.counts[status] || 0, status, current));
		const total = TOTAL_STATUSES.reduce((sum, status) => sum + (state.counts[status] || 0), 0);
		$("#totals").innerHTML = cards.join("") + totalCard("Total", total, ALL_STATUS, current);
	}

	function render() {
		applyView();
		renderTotals();
		const size = Number($("#page-size").value);
		const pages = Math.max(1, Math.ceil(state.view.length / size));
		state.page = Math.min(state.page, pages);
		const start = (state.page - 1) * size;
		const slice = state.view.slice(start, start + size);

		$("#txn-table tbody").innerHTML = slice.length
			? slice.map(rowHtml).join("")
			: `<tr><td colspan="${state.columns.length + 1}" class="empty">No transactions found for these filters.</td></tr>`;

		$("#info").textContent = state.view.length
			? `Showing ${start + 1} to ${start + slice.length} of ${state.view.length} entries` +
				(state.view.length !== state.rows.length ? ` (filtered from ${state.rows.length})` : "")
			: "Showing 0 entries";
		renderPager(pages);

		document.querySelectorAll("th[data-sort]").forEach((th) => {
			th.classList.toggle("asc", th.dataset.key === state.sortKey && state.sortDir === 1);
			th.classList.toggle("desc", th.dataset.key === state.sortKey && state.sortDir === -1);
		});
	}

	function cellHtml(column, row) {
		const value = row[column.key];
		if (column.key === "rrn") return `<button class="rrn-link" data-name="${escape(row.name)}">${escape(value)}</button>`;
		if (column.key === "status") return `<span class="badge badge-${row.status.split(" ")[0]}">${escape(value)}</span>`;
		if (column.num) return money(value);
		if (column.key === "sap_filename" && value) {
			const url = `${FILE_API}?filename=${encodeURIComponent(value)}`;
			return `<a class="file-link" href="${url}" target="_blank" rel="noopener">${escape(value)}</a>`;
		}
		if (column.key === "updated_on" && value) return escape(String(value).slice(0, 19));
		return escape(column.na && !value ? "N.A." : value);
	}

	function rowHtml(row) {
		const cells = state.columns.map((c) => `<td class="${c.num ? "num" : ""}">${cellHtml(c, row)}</td>`).join("");
		return `<tr>
			<td class="action-col"><button class="view-btn" data-name="${escape(row.name)}" aria-label="View details">${EYE_ICON}</button></td>
			${cells}
		</tr>`;
	}

	function renderPager(pages) {
		const current = state.page;
		const numbers = [...new Set([1, current - 1, current, current + 1, pages])]
			.filter((n) => n >= 1 && n <= pages)
			.sort((a, b) => a - b);
		let html = `<button data-page="${current - 1}" ${current === 1 ? "disabled" : ""}>Previous</button>`;
		numbers.forEach((n, i) => {
			if (i && n - numbers[i - 1] > 1) html += `<button disabled>…</button>`;
			html += `<button data-page="${n}" class="${n === current ? "current" : ""}">${n}</button>`;
		});
		html += `<button data-page="${current + 1}" ${current === pages ? "disabled" : ""}>Next</button>`;
		$("#pager").innerHTML = html;
	}

	function exportRows() {
		return state.view.map((row) => state.columns.map(({ key }) => row[key] ?? ""));
	}

	function download(content, filename, type) {
		const link = document.createElement("a");
		link.href = URL.createObjectURL(new Blob([content], { type }));
		link.download = filename;
		link.click();
		URL.revokeObjectURL(link.href);
	}

	function tableHtml() {
		const head = state.columns.map(({ label }) => `<th>${label}</th>`).join("");
		const body = exportRows()
			.map((cells) => `<tr>${cells.map((c) => `<td>${escape(c)}</td>`).join("")}</tr>`)
			.join("");
		return `<table border="1" cellspacing="0" cellpadding="4"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
	}

	const exporters = {
		copy() {
			const text = [state.columns.map(({ label }) => label), ...exportRows()].map((r) => r.join("\t")).join("\n");
			navigator.clipboard.writeText(text).then(() => toast(`Copied ${state.view.length} rows`));
		},
		csv() {
			const quote = (value) => `"${String(value).replace(/"/g, '""')}"`;
			const csv = [state.columns.map(({ label }) => label), ...exportRows()].map((r) => r.map(quote).join(",")).join("\n");
			download(csv, "pos-transactions.csv", "text/csv");
		},
		excel() {
			download(`<html><meta charset="utf-8"><body>${tableHtml()}</body></html>`, "pos-transactions.xls", "application/vnd.ms-excel");
		},
		print() {
			const win = window.open("", "_blank");
			win.document.write(`<title>POS Transactions</title><style>body{font:12px sans-serif}table{border-collapse:collapse;width:100%}th{background:#eee}</style><h3>POS Transactions</h3>${tableHtml()}`);
			win.document.close();
			win.print();
		},
	};

	async function showDetails(name) {
		const details = await call("get_transaction_details", { name }).catch((error) => toast(error.message, true));
		if (!details) return;
		window.PosReceiptForm.render($("#details-pane"), details, {
			post,
			toast,
			onBack: () => showTab("list"),
			onSaved: (result) => {
				const radio = [...document.querySelectorAll("input[name=status]")].find((el) => el.value === result?.status);
				if (!radio) return showDetails(name).then(() => load());
				radio.checked = true;
				showTab("list");
				load();
			},
		});
		showTab("details");
	}

	function showTab(tab) {
		$("#list-pane").hidden = tab !== "list";
		$("#details-pane").hidden = tab !== "details";
	}

	async function uploadStatement(file) {
		const button = $("#upload-btn");
		button.disabled = true;
		const headers = { "X-Frappe-CSRF-Token": window.POS_TXN.csrfToken };
		try {
			const form = new FormData();
			form.append("file", file, file.name);
			form.append("is_private", 1);
			const response = await fetch("/api/method/upload_file", { method: "POST", body: form, headers });
			const data = await response.json();
			if (!response.ok) throw new Error(serverMessage(data) || "File upload failed");
			const result = await post("/api/method/pos_recon.pos_reconciliation.statement_upload.upload_statement", {
				file_url: data.message.file_url,
			});
			toast(result?.summary || `${file.name} uploaded. Loading rows in the background; the list refreshes shortly.`);
			setTimeout(load, 4000);
			setTimeout(load, 12000);
		} catch (error) {
			toast(error.message, true);
		} finally {
			button.disabled = false;
		}
	}

	async function post(url, params) {
		const response = await fetch(url, {
			method: "POST",
			headers: { "X-Frappe-CSRF-Token": window.POS_TXN.csrfToken },
			body: new URLSearchParams(params),
		});
		const data = await response.json().catch(() => ({}));
		if (!response.ok) throw new Error(serverMessage(data) || response.statusText);
		return data.message;
	}

	async function fetchErpNumbers() {
		const button = $("#fetch-btn");
		button.disabled = true;
		try {
			const result = await post("/api/method/pos_recon.pos_reconciliation.sap_ack.fetch_erp_numbers", {});
			toast(result.summary);
			load();
		} catch (error) {
			toast(error.message, true);
		} finally {
			button.disabled = false;
		}
	}

	function bind() {
		$("#apply-btn").addEventListener("click", load);
		document.querySelectorAll("input[name=status]").forEach((el) => el.addEventListener("change", load));
		$("#page-size").addEventListener("change", () => { state.page = 1; render(); });
		$("#search").addEventListener("input", () => { state.page = 1; render(); });
		$("#pager").addEventListener("click", (event) => {
			const page = Number(event.target.dataset.page);
			if (!page) return;
			state.page = page;
			render();
		});
		$("#txn-table thead").addEventListener("click", (event) => {
			const th = event.target.closest("th[data-sort]");
			if (!th) return;
			state.sortDir = state.sortKey === th.dataset.key ? -state.sortDir : 1;
			state.sortKey = th.dataset.key;
			render();
		});
		$("#txn-table tbody").addEventListener("click", (event) => {
			const link = event.target.closest(".rrn-link, .view-btn");
			if (link) showDetails(link.dataset.name);
		});
		document.querySelectorAll("[data-export]").forEach((btn) =>
			btn.addEventListener("click", () => exporters[btn.dataset.export]())
		);
		$("#fetch-btn")?.addEventListener("click", fetchErpNumbers);
		const uploadBtn = $("#upload-btn");
		if (uploadBtn) {
			uploadBtn.addEventListener("click", () => $("#upload-file").click());
			$("#upload-file").addEventListener("change", (event) => {
				const [file] = event.target.files;
				if (file) uploadStatement(file);
				event.target.value = "";
			});
		}
	}

	function applyPageParameters() {
		const status = new URLSearchParams(location.search).get("status");
		const radio = [...document.querySelectorAll("input[name=status]")].find((el) => el.value === status);
		if (radio) radio.checked = true;
		const notice = sessionStorage.getItem("pos_upload_notice");
		if (notice) {
			sessionStorage.removeItem("pos_upload_notice");
			toast(notice);
		}
	}

	function readUploadScope() {
		try {
			state.uploadedRrns = JSON.parse(sessionStorage.getItem("pos_upload_rrns"));
		} catch (error) {
			state.uploadedRrns = null;
		}
		sessionStorage.removeItem("pos_upload_rrns");
		$("#show-all-btn").addEventListener("click", () => load());
	}

	applyPageParameters();
	readUploadScope();
	setupDates();
	bind();
	setDefaultDates().then(() => load(true));
})();
