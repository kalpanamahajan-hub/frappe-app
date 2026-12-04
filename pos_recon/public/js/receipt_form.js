window.PosReceiptForm = (() => {
	const API = "/api/method/pos_recon.pos_reconciliation.receipt_entry.";
	const LIMITS = { ref_key_3: 20, ref_key_1: 12, ref_key_2: 12 };
	const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
	const money = (value) => Number(value || 0).toFixed(2);
	const VENDOR_SEARCH = "/api/method/pos_recon.pos_reconciliation.vendor_lookup.search_vendors";

	function options(masters, selected, blank, blankLabel = "— none —") {
		const empty = blank ? `<option value="">${blankLabel}</option>` : "";
		return (
			empty +
			masters
				.map((m) => `<option value="${escape(m.sapid)}" ${m.sapid === selected ? "selected" : ""}>${escape(m.sapid)} - ${escape(m.sapdesc)}</option>`)
				.join("")
		);
	}

	function rowHtml(masters, entry, locked) {
		return `<tr>
			<td><select class="gl" ${locked}>${options(masters, entry.sapgl, true, "— select —")}</select></td>
			<td><select class="pc" ${locked}>${options(masters, entry.sappc, true)}</select></td>
			<td><input class="amount" type="number" step="0.01" min="0" value="${money(entry.amount)}" ${locked}></td>
			<td><button type="button" class="link remove-row" ${locked}>Remove</button></td>
		</tr>`;
	}

	function field(label, id, value, { max, readonly, required } = {}) {
		const hint = max ? `<span class="hint">Max ${max} char</span>` : "";
		return `<label for="${id}">${required ? "*" : ""}${label}</label>
			<div><input id="${id}" value="${escape(value)}" ${max ? `maxlength="${max}"` : ""} ${readonly ? "readonly" : ""}> ${hint}</div>`;
	}

	function initialEntries({ gl_entries: saved, defaults, statement }) {
		if (saved.length) return saved;
		return [{ sapgl: defaults.sapgl, sappc: defaults.sappc, amount: statement.totalamount }];
	}

	function template(details) {
		const { statement: s, receipt: r, status, sap_masters: masters } = details;
		const locked = status === "Recorded In SAP" || !details.can_edit ? "disabled" : "";
		const entries = initialEntries(details).map((entry) => rowHtml(masters, entry, locked)).join("");
		return `
			<div class="receipt-tabs">
				<button type="button" class="receipt-tab" id="back-btn">Transaction List</button>
				<span class="receipt-tab active">Transaction Details</span>
			</div>
			<h2 class="receipt-title">Enter Receipt Details</h2>
			<div class="receipt-meta">
				<span>RRN: <strong>${escape(s.rrn)}</strong></span>
				<span>Status: <span class="badge badge-${escape(status.split(" ")[0])}">${escape(status)}</span></span>
			</div>
			<div class="erp-note">
				If you wish to enter receipt you have generated in ERP manually, click on
				<input id="erp-no" placeholder="ERP receipt no" maxlength="30" ${locked}>
				<button type="button" class="btn" id="erp-save" ${locked}>Save ERP Receipt No</button>
			</div>
			<fieldset class="receipt-fields" ${locked}>
				<legend>Receipt Details</legend>
				<div class="form-grid">
					${field("Reference", "reference", s.rrn, { readonly: true })}
					${field("Item Text", "item-text", s.rrn, { readonly: true })}
					<label for="doc-date">Document Date</label>
					<div><input id="doc-date" type="date" value="${escape(r?.doc_date || s.trandate)}"></div>
					${field("Total Amount", "total", money(s.totalamount), { readonly: true })}
					${field("Ref. Key 3 / Customer Name", "ref-key-3", r?.ref_key_3, { max: LIMITS.ref_key_3, required: true })}
					${field("Ref. Key 1", "ref-key-1", r?.ref_key_1, { max: LIMITS.ref_key_1 })}
					${field("Ref. Key 2", "ref-key-2", r?.ref_key_2, { max: LIMITS.ref_key_2 })}
				</div>
				<table class="gl-table">
					<thead><tr><th>General Ledger*</th><th>Profit Center</th><th>Amount*</th><th><button type="button" class="link" id="add-row" ${locked}>Add Row</button></th></tr></thead>
					<tbody>${entries}</tbody>
				</table>
				<div class="form-actions"><button type="button" class="btn btn-primary" id="save-receipt" ${locked}>${{ Pending: "Claim", Claimed: "Send to SAP" }[status] || "Save Receipt"}</button></div>
			</fieldset>
			${locked ? `<p class="muted">This transaction is already recorded in SAP and cannot be changed.</p>` : ""}`;
	}

	function collectEntries(pane) {
		return [...pane.querySelectorAll(".gl-table tbody tr")].map((tr) => ({
			sapgl: tr.querySelector(".gl").value,
			sappc: tr.querySelector(".pc").value,
			amount: tr.querySelector(".amount").value,
		}));
	}

	function attachVendorSuggestions(input, api) {
		const list = document.createElement("ul");
		list.className = "suggest";
		list.hidden = true;
		input.parentElement.classList.add("suggest-host");
		input.parentElement.append(list);
		input.autocomplete = "off";
		let timer;
		input.addEventListener("input", () => {
			clearTimeout(timer);
			timer = setTimeout(async () => {
				const text = input.value.trim();
				if (!text) return (list.hidden = true);
				try {
					const result = await api.post(VENDOR_SEARCH, { text });
					if (input.value.trim() !== text) return;
					const items = result.items.map((v) => `<li data-name="${escape(v.name)}"><b>${escape(v.name)}</b> <small>${escape(v.code)}</small></li>`);
					const note = result.message ? `<li class="note">${escape(result.message)}</li>` : "";
					list.innerHTML = items.join("") + note || `<li class="note">Nothing found</li>`;
					list.hidden = false;
				} catch (error) {
					list.hidden = true;
				}
			}, 300);
		});
		list.addEventListener("mousedown", (event) => {
			const item = event.target.closest("[data-name]");
			if (!item) return;
			input.value = item.dataset.name.slice(0, LIMITS.ref_key_3);
			list.hidden = true;
		});
		input.addEventListener("blur", () => (list.hidden = true));
	}

	function bind(pane, details, api) {
		const name = details.statement.name;
		const value = (id) => pane.querySelector(id).value.trim();
		const run = async (button, action, message) => {
			button.disabled = true;
			try {
				const result = await action();
				api.toast(typeof message === "function" ? message(result) : message);
				api.onSaved(result);
			} catch (error) {
				api.toast(error.message, true);
			} finally {
				button.disabled = false;
			}
		};

		pane.querySelector("#back-btn").addEventListener("click", api.onBack);
		attachVendorSuggestions(pane.querySelector("#ref-key-3"), api);
		pane.querySelector("#add-row").addEventListener("click", () => {
			pane.querySelector(".gl-table tbody").insertAdjacentHTML(
				"beforeend",
				rowHtml(details.sap_masters, { sapgl: details.defaults.sapgl, amount: 0 }, "")
			);
		});
		pane.querySelector(".gl-table tbody").addEventListener("click", (event) => {
			if (event.target.classList.contains("remove-row")) event.target.closest("tr").remove();
		});
		pane.querySelector("#save-receipt").addEventListener("click", (event) =>
			run(
				event.target,
				() =>
					api.post(API + "save_receipt", {
						name,
						doc_date: value("#doc-date"),
						ref_key_1: value("#ref-key-1"),
						ref_key_2: value("#ref-key-2"),
						ref_key_3: value("#ref-key-3"),
						entries: JSON.stringify(collectEntries(pane)),
					}),
				(result) => (result?.csv_file ? `Receipt saved. SAP file created: ${result.csv_file}` : "Receipt saved")
			)
		);
		pane.querySelector("#erp-save").addEventListener("click", (event) =>
			run(event.target, async () => {
				await api.post(API + "save_erp_receipt_no", { name, receipt_docno: value("#erp-no") });
				return { status: "Recorded In SAP" };
			}, "ERP receipt number saved")
		);
	}

	function render(pane, details, api) {
		pane.innerHTML = template(details);
		bind(pane, details, api);
	}

	return { render };
})();
