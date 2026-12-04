import frappe


def execute():
	"""Uploads recorded before Rows Added existed finished loading long ago: use their New Rows."""
	frappe.db.sql("update `tabPos Statement Upload` set rows_added = new_rows, is_loaded = 1 where is_loaded = 0")
