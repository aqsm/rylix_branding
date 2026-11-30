import frappe

APP_NAME = "Rylix Suite"
LOGO = "/assets/rylix_branding/images/rylix-logo.svg"
FAVICON = "/assets/rylix_branding/images/rylix-favicon.svg"

# Upstream names shown on the apps screen, app switcher and sidebar, renamed to Rylix products.
# Frappe passes these titles through translation, so user Translation records rename them
# without touching upstream code.
RENAMES = {
	"ERPNext": "Rylix Books",
	"Frappe HR": "Rylix People",
	"Frappe CRM": "Rylix CRM",
	"CRM": "Rylix CRM",
	"Accounting": "Books",
	"Stock": "Inventory",
	"Frappe Framework": "Rylix Admin",
}
LANGUAGES = ("en", "ar", "fr")


def apply_branding():
	"""Point the site's name, logo and product names at Rylix. Safe to run repeatedly."""
	frappe.db.set_single_value("System Settings", "app_name", APP_NAME)
	frappe.db.set_single_value(
		"Website Settings",
		{
			"app_name": APP_NAME,
			"app_logo": LOGO,
			"favicon": FAVICON,
			"splash_image": LOGO,
		},
	)
	frappe.db.set_single_value("Navbar Settings", "app_logo", LOGO)
	apply_renames()
	ensure_pos_workspace()
	frappe.clear_cache()


def apply_renames():
	for lang in LANGUAGES:
		if not frappe.db.exists("Language", lang):
			continue
		for source, target in RENAMES.items():
			existing = frappe.db.get_value(
				"Translation", {"language": lang, "source_text": source}, "name"
			)
			if existing:
				frappe.db.set_value("Translation", existing, "translated_text", target)
			else:
				frappe.get_doc(
					{
						"doctype": "Translation",
						"language": lang,
						"source_text": source,
						"translated_text": target,
					}
				).insert(ignore_permissions=True)


POS_SHORTCUTS = [
	("Point of Sale", "Page", "point-of-sale"),
	("POS Invoice", "DocType", "POS Invoice"),
	("POS Profile", "DocType", "POS Profile"),
	("Open Till", "DocType", "POS Opening Entry"),
	("Close Till", "DocType", "POS Closing Entry"),
	("Items", "DocType", "Item"),
]


POS_WORKSPACE_NAME = "POS"


def ensure_pos_workspace():
	try:
		_ensure_pos_workspace()
	except Exception:
		# Never let the POS workspace block branding or plan limits.
		frappe.log_error(title="Rylix: could not create the POS workspace")


def _ensure_pos_workspace():
	"""A public "Point of Sale" workspace on every plan (owner decision, 30 Nov 2026).

	ERPNext keeps POS inside Accounts and Selling; this gives it one visible place, including on
	Books Lite where the Stock workspace is hidden. Safe to run repeatedly.
	"""
	import json

	# Named "POS": a workspace called "Point of Sale" would clash with the point-of-sale page route.
	name = POS_WORKSPACE_NAME
	if not frappe.db.exists("DocType", "POS Invoice") or not frappe.db.exists("Module Def", "Selling"):
		return
	content = [
		{"id": "rylixposhd", "type": "header", "data": {"text": '<span class="h4"><b>Point of Sale (POS)</b></span>', "col": 12}}
	] + [
		{"id": f"rylixpos{i:02d}", "type": "shortcut", "data": {"shortcut_name": label, "col": 4}}
		for i, (label, _t, _l) in enumerate(POS_SHORTCUTS)
	]
	shortcuts = [
		{"label": label, "type": link_type, "link_to": link_to, "color": "Grey"}
		for label, link_type, link_to in POS_SHORTCUTS
		if link_type != "Page" or frappe.db.exists("Page", link_to)
	]
	if frappe.db.exists("Workspace", name):
		doc = frappe.get_doc("Workspace", name)
	else:
		doc = frappe.new_doc("Workspace")
		doc.label = name
	doc.update(
		{
			"title": name,
			"module": "Selling",
			"public": 1,
			"is_hidden": 0,
			"type": "Workspace",
			"icon": "monitor",
			"content": json.dumps(content),
		}
	)
	doc.set("shortcuts", shortcuts)
	doc.flags.ignore_permissions = True
	doc.save(ignore_permissions=True)
