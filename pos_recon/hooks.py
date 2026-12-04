app_name = "pos_recon"
app_title = "POS Reconciliation"
app_publisher = "POS Team"
app_description = "POS terminal statement reconciliation and SAP posting"
app_email = "pos@example.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "pos_recon",
# 		"logo": "/assets/pos_recon/logo.png",
# 		"title": "POS Reconciliation",
# 		"route": "/pos_recon",
# 		"has_permission": "pos_recon.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `pos_recon/dock/pos_recon/pos_recon.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_js = "/assets/pos_recon/js/desk_lookup.js"
app_include_css = "/assets/pos_recon/css/desk_lookup.css"

# include js, css files in header of web template
# web_include_css = "/assets/pos_recon/css/pos_recon.css"
# web_include_js = "/assets/pos_recon/js/pos_recon.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "pos_recon/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "pos_recon/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
role_home_page = {role: "pos-portal" for role in ("System Manager", "POS Root", "POS Admin", "POS Uploader", "POS Reports", "POS End User", "POS Report Uploader")}

doc_events = {
	"Pos System Users": {
		"on_update": "pos_recon.pos_reconciliation.access.sync_frappe_user",
		"on_trash": "pos_recon.pos_reconciliation.access.disable_frappe_user",
	}
}

scheduler_events = {
	"cron": {
		"*/5 * * * *": ["pos_recon.pos_reconciliation.sap_ack.acknowledge_due_messages"],
	}
}
