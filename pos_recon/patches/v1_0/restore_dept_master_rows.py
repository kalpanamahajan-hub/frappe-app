import frappe

from pos_recon.patches.v1_0.rename_dept_master_for_numbering import LEGACY_TABLE, TABLE


def execute():
	"""Copy rows parked by the rename patch into the numbered table, then drop the old one."""
	if not frappe.db.sql("show tables like %s", LEGACY_TABLE):
		return
	columns = [row[0] for row in frappe.db.sql(f"show columns from `{TABLE}`") if row[0] != "name"]
	legacy = {row[0] for row in frappe.db.sql(f"show columns from `{LEGACY_TABLE}`")}
	shared = [column for column in columns if column in legacy]
	rows = frappe.db.sql(
		"select {} from `{}` order by creation".format(", ".join(f"`{c}`" for c in shared), LEGACY_TABLE),
		as_dict=True,
	)
	for row in rows:
		frappe.get_doc(doctype="Pos Dept Master", **row).db_insert()
	frappe.db.sql_ddl(f"drop table `{LEGACY_TABLE}`")
