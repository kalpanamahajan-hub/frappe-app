import frappe
from frappe import _
from frappe.utils import cstr, flt, now_datetime

RRN_LENGTH = 15


def normalize_rrn(value) -> str:
	"""RRN as a digit string; spreadsheets often hand it over as a float like 123456789012.0."""
	if isinstance(value, float) and value.is_integer():
		value = int(value)
	rrn = cstr(value).strip()
	if rrn.endswith(".0"):
		rrn = rrn[:-2]
	if not rrn.isdigit() or len(rrn) > RRN_LENGTH:
		frappe.throw(_("RRN {0} must be up to {1} digits").format(frappe.bold(rrn), RRN_LENGTH))
	return rrn


def get_match_status(receipt_amount, statement_amount) -> str:
	if receipt_amount is None:
		return "Unmatched"
	if flt(receipt_amount, 2) == flt(statement_amount, 2):
		return "Matched"
	return "Amount Mismatch"


def set_updated(doc, by_field="updated_by", on_field="updated_on"):
	doc.set(by_field, frappe.session.user)
	doc.set(on_field, now_datetime())
