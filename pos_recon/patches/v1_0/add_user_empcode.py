import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_field


def execute():
	"""Keep the employee code on the Frappe user so the username can be changed freely."""
	create_custom_field(
		"User",
		{
			"fieldname": "pos_empcode",
			"label": "POS Employee Code",
			"fieldtype": "Data",
			"unique": 1,
			"insert_after": "username",
		},
	)
	for empcode in frappe.get_all("Pos System Users", pluck="name"):
		user = frappe.db.get_value("User", {"username": empcode})
		if user:
			frappe.db.set_value("User", user, "pos_empcode", empcode)
