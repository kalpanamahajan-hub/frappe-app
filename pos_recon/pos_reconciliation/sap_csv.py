import csv
import io
import os
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import flt, getdate, now_datetime

from pos_recon.pos_reconciliation.sap_outgoing import get_outgoing_dir
from pos_recon.pos_reconciliation.transactions import get_department_defaults

CURRENCY = "INR"
DOCUMENT_TYPE = "DZ"
ACCOUNT_WIDTH = 10


def get_bank_account(recon) -> str:
	bank_account = get_department_defaults(recon.tid, recon.trandate).get("sapbankgl")
	if not bank_account:
		frappe.throw(
			_("The department of terminal {0} has no bank GL. Set it under Manage And Add Masters first.").format(recon.tid)
		)
	return bank_account


def get_new_filename(folder: str) -> str:
	"""POS_<date>_<time>.csv, moved on by a second until neither the folder nor the table uses the name."""
	moment = now_datetime()
	while True:
		filename = f"POS_{moment:%Y%m%d_%H%M%S}.csv"
		if not os.path.exists(os.path.join(folder, filename)) and not frappe.db.exists("Pos Pi Outgoing", {"filename": filename}):
			return filename
		moment += timedelta(seconds=1)


def build_csv(receipt, entries: list[dict], bank_account: str, filename: str) -> str:
	"""Bank line for the total, then one line per GL entry with the amount negative."""
	date = getdate(receipt.doc_date).strftime("%Y%m%d")
	ref_keys = [receipt.ref_key_1 or "", receipt.ref_key_2 or "", receipt.ref_key_3 or ""]
	lines = [(bank_account, flt(receipt.totalamount), entries[0].get("sappc"))]
	lines += [(row["sapgl"], -flt(row["amount"]), row.get("sappc")) for row in entries]

	output = io.StringIO()
	writer = csv.writer(output, lineterminator="\n")
	for number, (account, amount, profit_center) in enumerate(lines, start=1):
		writer.writerow([
			date, date, CURRENCY, filename, receipt.rrn, "",
			str(account).zfill(ACCOUNT_WIDTH), "", "", repr(float(amount)), "", "",
			str(profit_center).zfill(ACCOUNT_WIDTH) if profit_center else "", "",
			receipt.rrn, *ref_keys[:2], ref_keys[2], number, DOCUMENT_TYPE,
		])  # fmt: skip
	return output.getvalue()


def create_outgoing_csv(receipt, entries: list[dict], bank_account: str) -> str:
	"""Queue the receipt for SAP: a Pos Pi Outgoing row and the CSV file in the SAP folder."""
	folder = get_outgoing_dir()
	filename = get_new_filename(folder)
	data = build_csv(receipt, entries, bank_account, filename)
	frappe.get_doc(doctype="Pos Pi Outgoing", rrn=receipt.name, status="Queued", filename=filename, pi_data=data).insert()
	with open(os.path.join(folder, filename), "w", newline="", encoding="utf-8") as file:
		file.write(data)
	return filename
