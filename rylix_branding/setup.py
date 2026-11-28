import frappe

APP_NAME = "Rylix Suite"
LOGO = "/assets/rylix_branding/images/rylix-logo.svg"
FAVICON = "/assets/rylix_branding/images/rylix-favicon.svg"


def apply_branding():
	"""Point the site's name, logo and favicon at Rylix. Safe to run repeatedly."""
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
	frappe.clear_cache()
