import frappe

LOGIN_DOMAIN = "pos.local"
POS_ROLES = ("POS Root", "POS Admin", "POS Uploader", "POS Reports", "POS End User", "POS Report Uploader")
PORTAL_ROLES = ("System Manager", *POS_ROLES)
ALL_DEPARTMENT_ROLES = ("System Manager", "POS Root", "POS Admin", "POS Uploader", "POS Reports", "POS Report Uploader")
LEGACY_ROLES = {
	100: ("ROOT", ("POS Root", "System Manager")),
	1: ("Admin", ("POS Admin",)),
	10: ("Uploader", ("POS Uploader",)),
	20: ("Reports", ("POS Reports",)),
	30: ("EndUser", ("POS End User",)),
	40: ("Report+Uploader", ("POS Report Uploader",)),
}


def ensure_roles():
	for role_name in POS_ROLES:
		if not frappe.db.exists("Role", role_name):
			frappe.get_doc(doctype="Role", role_name=role_name).insert(ignore_permissions=True)


def get_frappe_roles(role_id) -> tuple[str, ...]:
	return LEGACY_ROLES.get(int(role_id or 0), ("", ()))[1]


def sync_frappe_user(doc, method=None):
	"""Create or update the Frappe login for a Pos System Users row: roles from its role id, enabled from Active."""
	ensure_roles()
	user_name = frappe.db.get_value("User", {"pos_empcode": doc.empcode})
	if user_name:
		user = frappe.get_doc("User", user_name)
	else:
		user = frappe.get_doc(
			doctype="User",
			email=f"{doc.empcode}@{LOGIN_DOMAIN}",
			username=doc.empcode,
			pos_empcode=doc.empcode,
			first_name=doc.emp_name or doc.empcode,
			send_welcome_email=0,
			user_type="System User",
		)
	user.enabled = 1 if doc.active == "Y" else 0
	wanted = get_frappe_roles(doc.role_id)
	user.set("roles", [row for row in user.roles if row.role not in (*POS_ROLES, "System Manager")])
	for role in wanted:
		user.append("roles", {"role": role})
	user.save(ignore_permissions=True)


def disable_frappe_user(doc, method=None):
	"""A deleted Pos System Users row can no longer log in."""
	user_name = frappe.db.get_value("User", {"pos_empcode": doc.empcode})
	if user_name:
		frappe.db.set_value("User", user_name, "enabled", 0)


def sees_all_departments(user: str | None = None) -> bool:
	return bool(set(ALL_DEPARTMENT_ROLES) & set(frappe.get_roles(user)))


def get_department_ids(user: str | None = None) -> list[int]:
	empcode = frappe.db.get_value("User", user or frappe.session.user, "pos_empcode")
	return frappe.get_all("Pos Dept User Map", filters={"empcode": empcode or ""}, pluck="dept_id")


def get_department_scope() -> tuple[str, dict]:
	"""SQL condition on `r` (Pos Recon) limiting a user to the departments mapped to them."""
	if sees_all_departments():
		return "", {}
	return (
		"""and exists(select 1 from `tabPos Tid Dept Map` scope where scope.tid = r.tid and scope.active = 'Y'
			and r.trandate >= scope.date_from and r.trandate <= coalesce(scope.date_to, '9999-12-31')
			and scope.dept_id in %(scope_dept_ids)s)""",
		{"scope_dept_ids": get_department_ids() or [0]},
	)


def check_department_access(recon_name):
	scope, params = get_department_scope()
	if scope and not frappe.db.sql(f"select 1 from `tabPos Recon` r where r.name = %(name)s {scope}", {**params, "name": recon_name}):
		frappe.throw(frappe._("You are not permitted to access this transaction"), frappe.PermissionError)
