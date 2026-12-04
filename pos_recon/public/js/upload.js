(() => {
	const MAX_BYTES = 1024 * 1024;
	const $ = (selector) => document.querySelector(selector);
	const csrfHeaders = { "X-Frappe-CSRF-Token": window.POS_UPLOAD.csrfToken };

	function setStatus(message, isError = false) {
		const el = $("#status");
		el.textContent = message;
		el.classList.toggle("error", isError);
	}

	function serverMessage(data) {
		try {
			return JSON.parse(JSON.parse(data._server_messages)[0]).message;
		} catch {
			return data.exception;
		}
	}

	function validate(file) {
		if (!file) return "Please choose a file.";
		if (!/\.(csv|xlsx)$/i.test(file.name)) return "Please select a CSV or Excel (.xlsx) file.";
		if (file.size > MAX_BYTES) return "File size should not be more than 1MB.";
	}

	async function request(url, body) {
		const response = await fetch(url, { method: "POST", headers: csrfHeaders, body });
		const data = await response.json().catch(() => ({}));
		if (!response.ok) throw new Error(serverMessage(data) || response.statusText);
		return data.message;
	}

	async function upload(file) {
		const form = new FormData();
		form.append("file", file, file.name);
		form.append("is_private", 1);
		const uploaded = await request("/api/method/upload_file", form);
		return request(`/api/method/${window.POS_UPLOAD.method}`, new URLSearchParams({ file_url: uploaded.file_url }));
	}

	$("#upload-form")?.addEventListener("submit", async (event) => {
		event.preventDefault();
		const file = $("#statement-file").files[0];
		const problem = validate(file);
		if (problem) return setStatus(problem, true);
		$("#upload-btn").disabled = true;
		setStatus("Uploading…");
		try {
			const result = await upload(file);
			const { redirect } = window.POS_UPLOAD;
			if (redirect) {
				sessionStorage.setItem("pos_upload_notice", result?.summary || `${file.name} uploaded.`);
				if (result?.rrns) sessionStorage.setItem("pos_upload_rrns", JSON.stringify(result.rrns));
				location.href = redirect;
				return;
			}
			setStatus(result?.summary || `${file.name} uploaded. Rows are loading in the background; check the view tab shortly.`);
			event.target.reset();
			window.PosUploadHistory?.load();
		} catch (error) {
			setStatus(error.message, true);
		} finally {
			$("#upload-btn").disabled = false;
		}
	});
})();
