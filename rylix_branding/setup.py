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
