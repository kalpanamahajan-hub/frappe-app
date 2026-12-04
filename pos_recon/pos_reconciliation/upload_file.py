import frappe
from frappe import _
from frappe.utils import cstr
from frappe.utils.csvutils import read_csv_content
from frappe.utils.xlsxutils import read_xlsx_file_from_attached_file

MAX_FILE_SIZE = 1024 * 1024


def check_upload_file(file_url: str):
	"""Accept only CSV or Excel files up to 1MB."""
	file = frappe.get_doc("File", {"file_url": file_url})
	if not file.file_name.lower().endswith((".csv", ".xlsx")):
		frappe.throw(_("Please upload a CSV or Excel (.xlsx) file."))
	if file.file_size > MAX_FILE_SIZE:
		frappe.throw(_("File size should not be more than 1MB."))


def read_records(file, required_columns: tuple[str, ...], aliases: dict[str, str] | None = None) -> list[dict]:
	"""Rows of a CSV or Excel file as dicts keyed by lower-cased header names (renamed through `aliases`); blank rows are dropped."""
	if file.file_name.lower().endswith(".xlsx"):
		raw_rows = read_xlsx_file_from_attached_file(file_url=file.file_url)
	else:
		raw_rows = read_csv_content(file.get_content())
	if not raw_rows:
		frappe.throw(_("The file is empty"))
	aliases = aliases or {}
	header = [cstr(column).strip().lower() for column in raw_rows[0]]
	header = [aliases.get(column, column) for column in header]
	missing = [column for column in required_columns if column not in header]
	if missing:
		frappe.throw(_("Missing columns in the file: {0}").format(", ".join(missing)))
	return [dict(zip(header, values, strict=False)) for values in raw_rows[1:] if any(values)]
