import frappe

TABLE = "tabPos Dept Master"
LEGACY_TABLE = "tabPos Dept Master Legacy"


def execute():
	"""Park an old dept_id-named table so model sync can recreate it with numbered rows."""
	if not frappe.db.table_exists("Pos Dept Master") or not has_text_name_column():
		return
	frappe.db.sql_ddl(f"rename table `{TABLE}` to `{LEGACY_TABLE}`")


def has_text_name_column() -> bool:
	data_type = frappe.db.sql(
		"""select data_type from information_schema.columns
		where table_schema = database() and table_name = %s and column_name = 'name'""",
		TABLE,
	)
	return bool(data_type) and data_type[0][0] in ("varchar", "char")
