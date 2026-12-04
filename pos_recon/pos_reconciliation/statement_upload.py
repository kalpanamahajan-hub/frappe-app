import frappe
from frappe import _
from dateutil.parser import parse as parse_datetime
from frappe.utils import cstr, flt, getdate, now_datetime

from pos_recon.pos_reconciliation.reconciliation import normalize_rrn
from pos_recon.pos_reconciliation.statement_history import record_upload
from pos_recon.pos_reconciliation.upload_file import check_upload_file, read_records

COLUMNS = (
	"mid", "tid", "trandate", "stldate", "rrn", "totalamount", "mdr_rate", "mdr_amount", "servicetax",
	"netamount", "onus_offus", "crdr", "gst", "penaltygst", "paymentmode", "trantype",
)  # fmt: skip
REQUIRED_COLUMNS = ("tid", "trandate", "rrn", "totalamount")
TEXT_COLUMNS = ("mid", "tid", "rrn")  # banks prefix these with an apostrophe to keep them as text
DATE_COLUMNS = ("trandate", "stldate")
AMOUNT_COLUMNS = ("totalamount", "mdr_rate", "mdr_amount", "servicetax", "netamount", "gst", "penaltygst")
BANK_HEADERS = {
	"tran date": "trandate", "stl date": "stldate", "txn amount": "totalamount", "mdr rate": "mdr_rate",
	"mdr amount": "mdr_amount", "net amount": "netamount", "on us / off us": "onus_offus",
}  # fmt: skip
DUPLICATE_KEY = ("rrn", "tid", "trandate", "crdr", "totalamount")


@frappe.whitelist()
def upload_statement(file_url: str) -> dict:
	"""Queue the new rows of a bank POS statement file for loading into Pos Recon."""
	frappe.has_permission("Pos Recon", "create", throw=True)
	check_upload_file(file_url)
	file = frappe.get_doc("File", {"file_url": file_url})
	rows = get_statement_rows(file)
	check_terminals_exist(rows)
	new_count = len(split_new_rows(rows))
	skipped = len(rows) - new_count
	upload = record_upload(file, len(rows), new_count, skipped)
	if new_count:
		frappe.enqueue(
			"pos_recon.pos_reconciliation.statement_upload.process_statement",
			queue="long",
			timeout=3600,
			file_url=file_url,
			user=frappe.session.user,
			upload_name=upload.name,
		)
	return {"new": new_count, "skipped": skipped, "summary": describe(new_count, skipped)}


def describe(new_count: int, skipped: int) -> str:
	if not new_count:
		return _("All {0} rows are already there, so nothing was added.").format(skipped)
	if not skipped:
		return _("{0} new rows are being added.").format(new_count)
	return _("{0} rows are already there, so they were skipped. Only the {1} new rows are being added.").format(
		skipped, new_count
	)


def finish_upload(upload_name, rows_added: int):
	if upload_name:
		frappe.db.set_value("Pos Statement Upload", upload_name, {"rows_added": rows_added, "is_loaded": 1})
		frappe.db.commit()


def process_statement(file_url: str, user: str, upload_name: str | int | None = None) -> dict:
	try:
		summary = load_statement(file_url, user)
	except Exception as error:
		frappe.db.rollback()
		finish_upload(upload_name, 0)
		frappe.publish_realtime(
			"msgprint",
			{"message": _("Statement upload failed: {0}").format(error), "indicator": "red"},
			user=user,
		)
		raise
	finish_upload(upload_name, summary["loaded"])
	frappe.publish_realtime(
		"msgprint",
		{
			"title": _("Statement Uploaded"),
			"message": _("{0} rows loaded, {1} skipped as already loaded.").format(
				summary["loaded"], summary["skipped"]
			),
			"indicator": "green",
		},
		user=user,
	)
	return summary


def load_statement(file_url: str, user: str) -> dict:
	file = frappe.get_doc("File", {"file_url": file_url})
	rows = get_statement_rows(file)
	check_terminals_exist(rows)
	upload_fields = {
		"filename": file.file_name[:50],
		"uploaded_by": user,
		"uploaded_timestamp": now_datetime(),
	}
	new_rows = split_new_rows(rows)
	for row in new_rows:
		frappe.get_doc(doctype="Pos Recon", **row, **upload_fields).insert()
	return {"loaded": len(new_rows), "skipped": len(rows) - len(new_rows)}


def split_new_rows(rows: list[dict]) -> list[dict]:
	"""Rows not yet in Pos Recon; a row repeated inside the file counts once."""
	new_rows, seen = [], set()
	for row in rows:
		duplicate = {key: row[key] for key in DUPLICATE_KEY if row.get(key) is not None}
		identity = tuple(sorted(duplicate.items()))
		if identity in seen or frappe.db.exists("Pos Recon", duplicate):
			continue
		seen.add(identity)
		new_rows.append(row)
	return new_rows


def get_statement_rows(file) -> list[dict]:
	records = read_records(file, REQUIRED_COLUMNS, BANK_HEADERS)
	return [parse_row(record) for record in records if cstr(record.get("rrn")).strip() or cstr(record.get("tid")).strip()]  # skips the bank footer line


def parse_row(record: dict) -> dict:
	row = {column: record[column] for column in COLUMNS if column in record}
	for column in TEXT_COLUMNS:
		if column in row:
			row[column] = cstr(row[column]).strip().lstrip("'")
	row["rrn"] = normalize_rrn(row["rrn"])
	for column in DATE_COLUMNS:
		if row.get(column):
			row[column] = parse_date(row[column])
	for column in AMOUNT_COLUMNS:
		if column in row:
			row[column] = flt(row[column])
	return row


def parse_date(value):
	"""Bank files use day-first dates such as 01-05-2026 08:41."""
	return getdate(value) if not isinstance(value, str) else getdate(parse_datetime(value.strip(), dayfirst=True))


def check_terminals_exist(rows: list[dict]):
	tids = {row["tid"] for row in rows}
	known = set(frappe.get_all("Pos Tid Master", filters={"name": ("in", list(tids))}, pluck="name"))
	unknown = sorted(tids - known)
	if unknown:
		frappe.throw(_("Add these terminals in Pos Tid Master first: {0}").format(", ".join(unknown)))
