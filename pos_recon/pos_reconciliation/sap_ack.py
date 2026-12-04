import csv
import os

import frappe
from frappe import _
from frappe.utils import add_to_date, now_datetime, nowdate

from pos_recon.pos_reconciliation.sap_outgoing import get_outgoing_dir

SAP_URL = "https://erppiqty.iitb.ac.in:50245/dummy"
MINIMUM_AGE_MINUTES = 5
RRN_COLUMN, ITEM_TEXT_COLUMN, REF_KEY_COLUMNS = 4, 14, (15, 16, 17)


def read_csv_header(path: str) -> dict:
	"""RRN, item text and Ref Keys from the first line of a CSV in the SAP folder."""
	with open(path, newline="", encoding="utf-8") as file:
		row = next(csv.reader(file), None)
	if not row or len(row) <= REF_KEY_COLUMNS[-1]:
		frappe.throw(_("{0} is not a valid SAP file").format(os.path.basename(path)))
	return {
		"rrn": row[RRN_COLUMN],
		"item_text": row[ITEM_TEXT_COLUMN],
		"keys": [row[column] for column in REF_KEY_COLUMNS],
	}


def get_next_document_number() -> str:
	"""YYMM followed by a six digit counter, continuing from the highest number of the month."""
	prefix = now_datetime().strftime("%y%m")
	latest = frappe.db.sql(
		"select max(cast(erp_docno as unsigned)) from `tabPos Pi Outgoing` where erp_docno like %s",
		f"{prefix}%",
	)[0][0]
	return str((latest or int(prefix) * 10**6) + 1)


def call_sap_service(url: str, payload: dict, header: dict) -> dict:
	"""Demo stand-in for the SAP PI web service: it posts nothing and returns a fixed, successful answer.

	To go live, POST `payload` to `url` with the SAP user and password and return its "Records" answer.
	"""
	document_number = get_next_document_number()
	return {
		"Idocno": document_number.zfill(16),
		"Accnt_Document_No": document_number,
		"Ref_Doc_No": f"{document_number} {nowdate()[:4]}",
		"Header_Txt": header["rrn"],
		"Gl_Item_Text": header["item_text"],
		"Key1": header["keys"][0],
		"Key2": header["keys"][1],
		"Key3": header["keys"][2],
		"Doc_Type": "DZ",
		"Status": "S",
		"Status_Text": "Document posted (demo response)",
	}


def acknowledge_message(message, folder: str) -> bool:
	"""Send one queued CSV to SAP and store the answer on its Pos Pi Outgoing row."""
	path = os.path.join(folder, os.path.basename(message.filename))
	if not os.path.isfile(path):
		return False
	header = read_csv_header(path)
	payload = {
		"Records": {
			"Date": nowdate().replace("-", ""),
			"File_Name": message.filename,
			"ITEM_TEXT": header["item_text"],
		}
	}
	answer = call_sap_service(SAP_URL, payload, header)
	message.update(
		{
			"erp_docno": answer["Accnt_Document_No"],
			"ref_doc_no": answer["Ref_Doc_No"],
			"doc_type": answer["Doc_Type"],
			"status": answer["Status"],
			"status_text": answer["Status_Text"],
			"idoc_no": answer["Idocno"],
			"ackattempt": (message.ackattempt or 0) + 1,
			"acklastattempt": now_datetime(),
		}
	)
	message.save()
	return True


@frappe.whitelist()
def fetch_erp_numbers() -> dict:
	"""Button entry point: same work as the scheduled job, for users who may edit Pos Pi Outgoing."""
	frappe.has_permission("Pos Pi Outgoing", "write", throw=True)
	return acknowledge_queued_messages()


def acknowledge_due_messages() -> dict:
	"""Scheduled job: only files that have been queued for at least MINIMUM_AGE_MINUTES."""
	return acknowledge_queued_messages(MINIMUM_AGE_MINUTES)


def acknowledge_queued_messages(minimum_age_minutes: int = 0) -> dict:
	"""Ask SAP for the document number of every queued file that has no number yet."""
	folder = get_outgoing_dir()
	filters = {"status": "Queued", "filename": ("is", "set"), "erp_docno": ("is", "not set")}
	if minimum_age_minutes:
		filters["creation"] = ("<=", add_to_date(now_datetime(), minutes=-minimum_age_minutes))
	queued = frappe.get_all(
		"Pos Pi Outgoing",
		filters=filters,
		pluck="name",
		order_by="creation, name",
	)
	received = [name for name in queued if acknowledge_message(frappe.get_doc("Pos Pi Outgoing", name), folder)]
	return {
		"received": len(received),
		"waiting": len(queued) - len(received),
		"summary": _("{0} document numbers received from SAP, {1} files not found").format(
			len(received), len(queued) - len(received)
		),
	}
