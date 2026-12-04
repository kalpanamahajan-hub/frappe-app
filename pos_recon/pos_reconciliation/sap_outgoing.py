import os

import frappe
from frappe import _
from frappe.utils import get_site_path

from pos_recon.pos_reconciliation.access import check_department_access


def get_outgoing_dir() -> str:
	"""Folder SAP picks files from: site config pos_sap_outgoing_dir, else <site>/private/sap_outgoing."""
	path = frappe.conf.get("pos_sap_outgoing_dir") or get_site_path("private", "sap_outgoing")
	os.makedirs(path, exist_ok=True)
	return path


def export_csv_files() -> list[str]:
	"""Save every Pos Pi Outgoing message that has a filename as a CSV file in the SAP folder."""
	folder = get_outgoing_dir()
	messages = frappe.get_all(
		"Pos Pi Outgoing",
		filters={"filename": ("is", "set"), "pi_data": ("is", "set")},
		fields=["filename", "pi_data"],
		order_by="creation, name",
	)
	paths = []
	for message in messages:
		path = os.path.join(folder, os.path.basename(message.filename))
		with open(path, "w", newline="", encoding="utf-8") as file:
			file.write(message.pi_data.rstrip("\n") + "\n")
		paths.append(path)
	return paths


@frappe.whitelist()
def open_sap_file(filename: str):
	"""Show a CSV sent to SAP in the browser, for a transaction the user may read."""
	frappe.has_permission("Pos Pi Outgoing", "read", throw=True)
	filename = os.path.basename(filename or "")
	message = frappe.db.get_value("Pos Pi Outgoing", {"filename": filename}, ["rrn", "pi_data"], as_dict=True)
	recon = message and frappe.db.get_value("Pos Recon", {"rrn": message.rrn}, "name")
	if not recon:
		frappe.throw(_("File {0} was not found").format(filename), frappe.DoesNotExistError)
	check_department_access(recon)
	path = os.path.join(get_outgoing_dir(), filename)
	if os.path.isfile(path):
		with open(path, "rb") as file:
			content = file.read()
	else:
		content = (message.pi_data or "").rstrip("\n").encode("utf-8") + b"\n"
	frappe.response.update(
		{
			"type": "download",
			"filename": filename,
			"filecontent": content,
			"content_type": "text/plain; charset=utf-8",
			"display_content_as": "inline",
		}
	)
