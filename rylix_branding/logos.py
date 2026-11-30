"""Rylix product logos for the upstream apps (apps screen and app switcher).

Upstream apps declare their logos in their own `add_to_apps_screen` hooks. Instead of
overwriting their files (not possible in a Press-built image), Rylix swaps the logo URLs
where Frappe hands them to the browser: the whitelisted `frappe.apps.get_apps` (apps
screen) and `bootinfo.app_data` (desk app switcher and sidebar).
"""

import frappe

IMAGES = "/assets/rylix_branding/images"
LOGOS = {
	"erpnext": f"{IMAGES}/rylix-books.svg",
	"hrms": f"{IMAGES}/rylix-people.svg",
	"crm": f"{IMAGES}/rylix-crm.svg",
}


@frappe.whitelist()
def get_apps():
	"""Override of frappe.apps.get_apps with Rylix logos."""
	from frappe.apps import get_apps as upstream_get_apps

	apps = upstream_get_apps()
	for app in apps:
		if app.get("name") in LOGOS:
			app["logo"] = LOGOS[app["name"]]
	return apps


def extend_bootinfo(bootinfo):
	"""Swap logos in the desk's app data."""
	for app in bootinfo.get("app_data") or []:
		if app.get("app_name") in LOGOS:
			app["app_logo_url"] = LOGOS[app["app_name"]]
