(() => {
	const API = "/api/method/pos_recon.pos_reconciliation.masters.";
	const LOOKUP_API = "/api/method/pos_recon.pos_reconciliation.";
	const $ = (selector) => document.querySelector(selector);
	const state = { masters: [], current: null, data: null, editing: null };
	const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

	function serverMessage(data) {
		try {
			return JSON.parse(JSON.parse(data._server_messages)[0]).message.replace(/<[^>]+>/g, "");
		} catch {
			return data.exception || "Something went wrong";
		}
	}

	async function call(method, params = {}, post = false, base = API) {
		const body = new URLSearchParams(params);
		const response = await fetch(base + method + (post ? "" : "?" + body), post
			? { method: "POST", headers: { "X-Frappe-CSRF-Token": window.POS_MASTERS.csrfToken }, body }
			: undefined);
		const data = await response.json().catch(() => ({}));
		if (!response.ok) throw new Error(serverMessage(data));
		return data.message;
	}

	function toast(message, isError = false) {
		const el = $("#toast");
		el.textContent = message;
		el.classList.toggle("error", isError);
		el.classList.add("show");
		clearTimeout(el._timer);
		el._timer = setTimeout(() => el.classList.remove("show"), 4000);
	}

	function renderTabs() {
		$("#master-tabs").innerHTML = state.masters
			.map((m) => `<button type="button" class="tab ${m.doctype === state.current.doctype ? "active" : ""}" data-doctype="${escape(m.doctype)}">${escape(m.label)}</button>`)
			.join("");
	}

	function visibleRows() {
		const query = $("#search").value.trim().toLowerCase();
		const { rows, fields } = state.data;
		if (!query) return rows;
		return rows.filter((row) => fields.some((f) => String(display(f, row) ?? "").toLowerCase().includes(query)));
	}

	function display(field, row) {
		const value = row[field.fieldname];
		const choice = (state.data.choices[field.fieldname] || []).find((c) => c.value === String(value));
		return choice ? choice.label : value;
	}

	function renderTable() {
		const { fields } = state.data;
		const rows = visibleRows();
		$("#master-table thead").innerHTML = `<tr>${fields.map((f) => `<th>${escape(f.label)}</th>`).join("")}<th></th></tr>`;
		$("#master-table tbody").innerHTML = rows.length
			? rows.map((row) => `<tr>${fields.map((f) => `<td>${escape(display(f, row))}</td>`).join("")}
				<td class="actions">
					<button class="btn small secondary" data-edit="${escape(row.name)}">Edit</button>
					<button class="btn small danger" data-delete="${escape(row.name)}">Delete</button>
				</td></tr>`).join("")
			: `<tr><td class="empty" colspan="${fields.length + 1}">No records found</td></tr>`;
		$("#count").textContent = `${rows.length} of ${state.data.rows.length} records`;
		$("#add-btn").textContent = `+ Add ${state.current.label}`;
	}

	async function openMaster(master) {
		state.current = master;
		$("#search").value = "";
		renderTabs();
		$("#master-table tbody").innerHTML = `<tr><td class="empty">Loading…</td></tr>`;
		try {
			state.data = await call("get_master", { doctype: master.doctype });
			renderTable();
		} catch (error) {
			toast(error.message, true);
		}
	}

	function fieldHtml(field, value) {
		const required = field.reqd ? `<span class="req">*</span>` : "";
		const attrs = `name="${field.fieldname}" ${field.reqd ? "required" : ""}`;
		let input;
		if (field.fieldtype === "Select") {
			input = `<select ${attrs}><option value=""></option>${field.options.map((o) => `<option ${o === value ? "selected" : ""}>${escape(o)}</option>`).join("")}</select>`;
		} else if (state.data.choices[field.fieldname]) {
			const choices = state.data.choices[field.fieldname];
			input = `<select ${attrs}><option value=""></option>${choices.map((c) => `<option value="${escape(c.value)}" ${c.value === String(value) ? "selected" : ""}>${escape(c.label)}</option>`).join("")}</select>`;
		} else {
			const type = { Int: "number", Float: "number", Currency: "number", Date: "date" }[field.fieldtype] || "text";
			input = `<input type="${type}" ${type === "number" ? 'step="any"' : ""} value="${escape(value)}" ${attrs}>`;
		}
		return `<label class="field"><span>${escape(field.label)} ${required}</span>${input}</label>`;
	}

	const LOOKUPS = {
		"Pos System Users": { field: "empcode", fill: "emp_name", method: "employee_lookup.search_employees" },
		"Pos Dept Master": { field: "dept_id", fill: "dept_name", method: "department_lookup.search_departments" },
	};

	function setupLookup() {
		const lookup = LOOKUPS[state.current.doctype];
		const input = lookup && !state.editing && $(`#dialog-fields input[name="${lookup.field}"]`);
		if (!input) return;
		input.type = "text";
		input.autocomplete = "off";
		const list = document.createElement("ul");
		list.className = "suggest";
		list.hidden = true;
		input.parentElement.append(list);
		let timer;
		input.addEventListener("input", () => {
			clearTimeout(timer);
			timer = setTimeout(() => showSuggestions(lookup, input, list), 300);
		});
		list.addEventListener("mousedown", (event) => {
			const item = event.target.closest("[data-code]");
			if (!item) return;
			input.value = item.dataset.code;
			const target = $(`#dialog-fields input[name="${lookup.fill}"]`);
			if (target) target.value = item.dataset.name;
			list.hidden = true;
		});
		input.addEventListener("blur", () => (list.hidden = true));
	}

	async function showSuggestions(lookup, input, list) {
		const text = input.value.trim();
		if (!text) return (list.hidden = true);
		try {
			const result = await call(lookup.method, { text }, false, LOOKUP_API);
			if (input.value.trim() !== text) return;
			const items = result.items.map((i) => `<li data-code="${escape(i.code)}" data-name="${escape(i.name)}"><b>${escape(i.code)}</b> ${escape(i.name)}</li>`);
			const note = result.message ? `<li class="note">${escape(result.message)}</li>` : "";
			list.innerHTML = items.join("") + note || `<li class="note">Nothing found</li>`;
			list.hidden = false;
		} catch (error) {
			list.hidden = true;
		}
	}

	function openDialog(row) {
		state.editing = row ? row.name : null;
		$("#dialog-title").textContent = `${row ? "Edit" : "Add"} ${state.current.label}`;
		$("#dialog-fields").innerHTML = state.data.fields.map((f) => fieldHtml(f, row ? row[f.fieldname] : "")).join("");
		$("#dialog-error").textContent = "";
		$("#modal").hidden = false;
		$("#dialog-fields input, #dialog-fields select")?.focus();
		setupLookup();
	}

	const closeDialog = () => ($("#modal").hidden = true);

	async function save(event) {
		event.preventDefault();
		const values = Object.fromEntries(new FormData($("#master-form")));
		$("#save-btn").disabled = true;
		try {
			const params = { doctype: state.current.doctype, values: JSON.stringify(values) };
			if (state.editing) params.name = state.editing;
			await call("save_master", params, true);
			closeDialog();
			toast(state.editing ? "Updated" : "Added");
			await openMaster(state.current);
		} catch (error) {
			$("#dialog-error").textContent = error.message;
		} finally {
			$("#save-btn").disabled = false;
		}
	}

	async function remove(name) {
		if (!confirm("Delete this record? This cannot be undone.")) return;
		try {
			await call("delete_master", { doctype: state.current.doctype, name }, true);
			toast("Deleted");
			await openMaster(state.current);
		} catch (error) {
			toast(error.message, true);
		}
	}

	function bind() {
		$("#master-tabs").addEventListener("click", (event) => {
			const tab = event.target.closest("[data-doctype]");
			if (tab) openMaster(state.masters.find((m) => m.doctype === tab.dataset.doctype));
		});
		$("#master-table").addEventListener("click", (event) => {
			const edit = event.target.closest("[data-edit]");
			const del = event.target.closest("[data-delete]");
			if (edit) openDialog(state.data.rows.find((r) => String(r.name) === edit.dataset.edit));
			if (del) remove(del.dataset.delete);
		});
		$("#add-btn").addEventListener("click", () => openDialog(null));
		$("#cancel-btn").addEventListener("click", closeDialog);
		$("#master-form").addEventListener("submit", save);
		$("#search").addEventListener("input", renderTable);
		document.addEventListener("keydown", (event) => event.key === "Escape" && closeDialog());
	}

	async function init() {
		bind();
		try {
			state.masters = await call("get_masters");
			openMaster(state.masters[0]);
		} catch (error) {
			toast(error.message, true);
		}
	}
	init();
})();
