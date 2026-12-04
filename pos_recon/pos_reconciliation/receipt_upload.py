import frappe
from frappe import _
from frappe.utils import cstr

from pos_recon.pos_reconciliation.reconciliation import normalize_rrn
from pos_recon.pos_reconciliation.upload_file import check_upload_file, read_records

REQUIRED_COLUMNS = ("rrn", "receipt_docno")
DOCNO_LENGTH = 20
MAX_ERRORS_SHOWN = 5
MAX_MISSING_SHOWN = 5


@frappe.whitelist()
def upload_receipts(file_url: str) -> dict:
	"""Record ERP receipt numbers (rrn, receipt_docno) so those transactions become Recorded In SAP."""
	frappe.has_permission("Pos Recon", "create", throw=True)
	frappe.has_permission("Pos Nonpi Receipt", "create", throw=True)
	frappe.has_permission("Pos Nonpi Receipt", "write", throw=True)
	check_upload_file(file_url)
	file = frappe.get_doc("File", {"file_url": file_url})
	rows = parse_rows(read_records(file, REQUIRED_COLUMNS))
	summary = {"created": 0, "already_present": 0, "skipped": 0}
	for rrn, receipt_docno in rows.items():
		summary[save_receipt_docno(rrn, receipt_docno)] += 1
	missing = get_rrns_without_statement(list(rows))
	summary["not_in_statement"] = len(missing)
	summary["summary"] = describe(summary, missing)
	summary["rrns"] = list(rows)
	return summary


def describe(summary: dict, missing: list[str]) -> str:
	text = _("{0} new receipts added.").format(summary["created"])
	if summary["already_present"]:
		text += " " + _("{0} receipts are already there, so they were skipped.").format(summary["already_present"])
	if summary["skipped"]:
		text += " " + _("{0} skipped (already recorded through SAP).").format(summary["skipped"])
	if missing:
		shown = ", ".join(missing[:MAX_MISSING_SHOWN]) + ("…" if len(missing) > MAX_MISSING_SHOWN else "")
		text += " " + _("{0} RRN(s) are not in any uploaded statement yet: {1}").format(len(missing), shown)
	return text


def parse_rows(records: list[dict]) -> dict[str, str]:
	"""RRN to receipt number; any bad row rejects the whole file."""
	rows, errors = {}, []
	for number, record in enumerate(records, start=2):
		try:
			rrn, receipt_docno = parse_row(record)
			if rows.get(rrn, receipt_docno) != receipt_docno:
				frappe.throw(_("RRN {0} appears twice with different receipt numbers").format(rrn))
			rows[rrn] = receipt_docno
		except frappe.ValidationError as error:
			errors.append(_("Row {0}: {1}").format(number, frappe.utils.strip_html(str(error))))
	if errors:
		more = len(errors) - MAX_ERRORS_SHOWN
		frappe.throw("<br>".join(errors[:MAX_ERRORS_SHOWN] + ([_("and {0} more").format(more)] if more > 0 else [])))
	return rows


def parse_row(record: dict) -> tuple[str, str]:
	receipt_docno = cstr(record["receipt_docno"]).strip()
	if receipt_docno.endswith(".0"):
		receipt_docno = receipt_docno[:-2]
	if not receipt_docno:
		frappe.throw(_("receipt_docno is required"))
	if len(receipt_docno) > DOCNO_LENGTH:
		frappe.throw(_("receipt_docno can have at most {0} characters").format(DOCNO_LENGTH))
	return normalize_rrn(record["rrn"]), receipt_docno


def is_recorded_through_sap(rrn: str) -> bool:
	return bool(frappe.db.exists("Pos Pi Outgoing", {"rrn": rrn, "erp_docno": ("is", "set")}))


def save_receipt_docno(rrn: str, receipt_docno: str) -> str:
	"""Returns which summary bucket the row belongs to."""
	if is_recorded_through_sap(rrn):
		return "skipped"
	if frappe.db.exists("Pos Nonpi Receipt", rrn):
		return "already_present"
	frappe.get_doc(doctype="Pos Nonpi Receipt", rrn=rrn, receipt_docno=receipt_docno).insert()
	return "created"


def get_rrns_without_statement(rrns: list[str]) -> list[str]:
	known = set(frappe.get_all("Pos Recon", filters={"rrn": ("in", rrns)}, pluck="rrn"))
	return [rrn for rrn in rrns if rrn not in known]
