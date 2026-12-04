import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from pos_recon.pos_reconciliation.access import check_department_access
from pos_recon.pos_reconciliation.sap_csv import create_outgoing_csv, get_bank_account
from pos_recon.pos_reconciliation.transactions import get_status

REF_KEY_LENGTHS = {"ref_key_1": 12, "ref_key_2": 12, "ref_key_3": 20}
CREDIT = "Cr"


def get_open_statement(name: str | int):
	"""Statement row the user may read, rejected once it is recorded in SAP."""
	recon = frappe.get_doc("Pos Recon", name)
	recon.check_permission("read")
	check_department_access(recon.name)
	if get_status(recon.rrn) == "Recorded In SAP":
		frappe.throw(_("This transaction is already recorded in SAP"))
	return recon


def check_entries(entries: list[dict], total: float):
	if not entries:
		frappe.throw(_("Add at least one general ledger row"))
	for row in entries:
		if not row.get("sapgl"):
			frappe.throw(_("General Ledger is required in every row"))
		for account in (row["sapgl"], row.get("sappc")):
			if account and not frappe.db.exists("Pos Sap Master", account):
				frappe.throw(
					_("SAP account {0} is not in the SAP GL Accounts master. Add it under Manage And Add Masters first").format(account)
				)
		if flt(row.get("amount")) <= 0:
			frappe.throw(_("Amount must be greater than zero in every row"))
	if abs(sum(flt(row["amount"]) for row in entries) - flt(total)) > 0.005:
		frappe.throw(_("Row amounts must add up to the total amount {0}").format(flt(total, 2)))


def check_ref_keys(ref_keys: dict):
	if not (ref_keys.get("ref_key_3") or "").strip():
		frappe.throw(_("Ref. Key 3 / Customer Name is required"))
	for field, limit in REF_KEY_LENGTHS.items():
		if len(ref_keys.get(field) or "") > limit:
			frappe.throw(_("{0} can have at most {1} characters").format(field, limit))


@frappe.whitelist()
def save_receipt(
	name: str | int,
	doc_date: str,
	entries: str,
	ref_key_1: str | None = None,
	ref_key_2: str | None = None,
	ref_key_3: str | None = None,
):
	"""Create or update the receipt and replace its GL entries.

	The first save moves a Pending transaction to Claimed. Saving a Claimed transaction
	writes its CSV file in the SAP folder and moves it to Sent to SAP (once, until SAP has answered).
	"""
	frappe.has_permission("Pos Receipt Details", "write", throw=True)
	recon = get_open_statement(name)
	rows = frappe.parse_json(entries)
	check_entries(rows, recon.totalamount)
	ref_keys = {"ref_key_1": ref_key_1, "ref_key_2": ref_key_2, "ref_key_3": ref_key_3}
	check_ref_keys(ref_keys)
	is_new = not frappe.db.exists("Pos Receipt Details", recon.rrn)
	is_queued = frappe.db.exists("Pos Pi Outgoing", {"rrn": recon.rrn, "status": "Queued"})
	needs_csv = not is_new and not is_queued
	bank_account = get_bank_account(recon) if needs_csv else None

	if not is_new:
		receipt = frappe.get_doc("Pos Receipt Details", recon.rrn)
		receipt.update({"doc_date": doc_date, "totalamount": recon.totalamount, **ref_keys})
		receipt.save()
	else:
		receipt = frappe.get_doc(
			doctype="Pos Receipt Details",
			rrn=recon.rrn,
			doc_date=doc_date,
			totalamount=recon.totalamount,
			**ref_keys,
		).insert()

	frappe.db.delete("Pos Receipt Gl Entry", {"rrn": receipt.name})
	for row in rows:
		frappe.get_doc(
			doctype="Pos Receipt Gl Entry",
			rrn=receipt.name,
			crdr=CREDIT,
			amount=flt(row["amount"]),
			sapgl=row["sapgl"],
			sappc=row.get("sappc") or None,
			updated_by=frappe.session.user,
			updated_on=now_datetime(),
		).insert()
	csv_file = create_outgoing_csv(receipt, rows, bank_account) if needs_csv else None
	return {"name": receipt.name, "csv_file": csv_file, "status": get_status(receipt.name)}


@frappe.whitelist()
def save_erp_receipt_no(name: str | int, receipt_docno: str):
	"""Mark a transaction as recorded in SAP using a receipt created there manually."""
	frappe.has_permission("Pos Nonpi Receipt", "create", throw=True)
	recon = get_open_statement(name)
	receipt_docno = (receipt_docno or "").strip()
	if not receipt_docno:
		frappe.throw(_("Enter the ERP receipt number"))
	values = {
		"receipt_docno": receipt_docno,
		"last_updated_by": frappe.session.user,
		"last_updated_on": now_datetime(),
	}
	if frappe.db.exists("Pos Nonpi Receipt", recon.rrn):
		frappe.db.set_value("Pos Nonpi Receipt", recon.rrn, values)
	else:
		frappe.get_doc(doctype="Pos Nonpi Receipt", rrn=recon.rrn, **values).insert()
	return recon.rrn
