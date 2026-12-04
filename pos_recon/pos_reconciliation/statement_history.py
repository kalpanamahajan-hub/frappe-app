import mimetypes
import os
import re
import shutil

import frappe
from frappe import _
from frappe.utils import get_fullname, get_site_path, now_datetime

LIMIT = 100


def get_statement_dir() -> str:
	"""Folder keeping a copy of every uploaded statement: site config pos_statement_dir, else <site>/private/pos_statements."""
	path = frappe.conf.get("pos_statement_dir") or get_site_path("private", "pos_statements")
	os.makedirs(path, exist_ok=True)
	return path


def record_upload(file, total_rows: int, new_rows: int, skipped_rows: int):
	"""Keep a copy of the uploaded file and add it to the upload history."""
	upload = frappe.get_doc(
		doctype="Pos Statement Upload",
		filename=file.file_name[:140],
		uploaded_by=frappe.session.user,
		uploaded_on=now_datetime(),
		total_rows=total_rows,
		new_rows=new_rows,
		skipped_rows=skipped_rows,
		is_loaded=0 if new_rows else 1,
	).insert()
	safe_name = re.sub(r"[^\w.\-]", "_", os.path.basename(file.file_name))
	stored_file = f"{now_datetime():%Y%m%d_%H%M%S}_{upload.name}_{safe_name}"
	shutil.copyfile(file.get_full_path(), os.path.join(get_statement_dir(), stored_file))
	upload.db_set("stored_file", stored_file)
	return upload


@frappe.whitelist()
def get_uploads() -> list[dict]:
	"""Latest statement uploads, newest first."""
	frappe.has_permission("Pos Recon", "read", throw=True)
	rows = frappe.get_all(
		"Pos Statement Upload",
		fields=["name", "filename", "uploaded_by", "uploaded_on", "total_rows", "new_rows", "skipped_rows", "rows_added", "is_loaded"],
		order_by="creation desc, name desc",
		limit=LIMIT,
	)
	return [
		{
			**row,
			"uploaded_by": get_fullname(row.uploaded_by),
			"date": row.uploaded_on.strftime("%d-%m-%Y"),
			"time": row.uploaded_on.strftime("%H:%M:%S"),
			"uploaded_on": str(row.uploaded_on),
		}
		for row in rows
	]


@frappe.whitelist()
def open_statement(name: str | int):
	"""Show a saved statement: a CSV opens in the browser, an Excel file downloads."""
	frappe.has_permission("Pos Recon", "read", throw=True)
	upload = frappe.db.get_value("Pos Statement Upload", name, ["filename", "stored_file"], as_dict=True)
	path = upload and os.path.join(get_statement_dir(), os.path.basename(upload.stored_file or ""))
	if not (upload and upload.stored_file and os.path.isfile(path)):
		frappe.throw(_("The saved file for upload {0} was not found").format(name), frappe.DoesNotExistError)
	with open(path, "rb") as file:
		content = file.read()
	is_csv = upload.filename.lower().endswith(".csv")
	frappe.response.update(
		{
			"type": "download",
			"filename": upload.filename,
			"filecontent": content,
			"content_type": "text/plain; charset=utf-8" if is_csv else mimetypes.guess_type(upload.filename)[0],
			"display_content_as": "inline" if is_csv else "attachment",
		}
	)
