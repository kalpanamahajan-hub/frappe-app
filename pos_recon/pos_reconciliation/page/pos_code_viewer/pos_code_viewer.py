from pathlib import Path

import frappe
from frappe import _

APP_ROOT = Path(__file__).resolve().parents[4]
ALLOWED_SUFFIXES = {".py", ".js", ".html", ".css", ".json", ".txt", ".md"}
SKIPPED_PARTS = {"__pycache__", ".git", ".ruff_cache", "node_modules"}
VIEWER_ROLES = ("System Manager", "POS Root", "POS Admin")
GROUPS = (
	("Tests", "pos_recon/pos_reconciliation", ".py", "test_"),
	("Business logic", "pos_recon/pos_reconciliation", ".py", False),
	("Table rules and definitions", "pos_recon/pos_reconciliation/doctype", None, True),
	("Web pages", "pos_recon/www", None, True),
	("Page templates", "pos_recon/templates", None, True),
	("Browser scripts", "pos_recon/public/js", None, True),
	("Styles", "pos_recon/public/css", None, True),
	("Data patches", "pos_recon/patches", None, True),
	("App settings", "pos_recon", None, False),
)


def check_access():
	if not set(VIEWER_ROLES) & set(frappe.get_roles()):
		frappe.throw(_("You are not permitted to view the code"), frappe.PermissionError)


def is_viewable(path: Path) -> bool:
	return (
		path.is_file()
		and path.suffix in ALLOWED_SUFFIXES
		and path.name != "__init__.py"
		and not SKIPPED_PARTS & set(path.parts)
	)


def list_group(folder: str, suffix: str | None, recursive: bool) -> list[str]:
	base = APP_ROOT / folder
	paths = base.rglob("*") if recursive is True else base.glob("*")
	prefix = recursive if isinstance(recursive, str) else ""
	return sorted(
		str(path.relative_to(APP_ROOT))
		for path in paths
		if is_viewable(path) and (suffix is None or path.suffix == suffix) and path.name.startswith(prefix)
	)


@frappe.whitelist()
def get_files() -> list[dict]:
	"""App source files grouped by purpose; a file appears in the first group that lists it."""
	check_access()
	seen, groups = set(), []
	for label, folder, suffix, recursive in GROUPS:
		files = [path for path in list_group(folder, suffix, recursive) if path not in seen and (label == "Tests" or "/test_" not in path)]
		if label == "App settings":
			files = [path for path in files if path.count("/") == 1]
		seen.update(files)
		groups.append({"label": _(label), "files": files})
	return [group for group in groups if group["files"]]


@frappe.whitelist()
def get_file(path: str) -> dict:
	check_access()
	target = (APP_ROOT / path).resolve()
	if not target.is_relative_to(APP_ROOT) or not is_viewable(target):
		frappe.throw(_("This file cannot be viewed"), frappe.PermissionError)
	text = target.read_text(encoding="utf-8", errors="replace")
	return {"path": path, "code": text, "lines": text.count("\n") + 1}
