"""Plan limits for a Rylix site.

Each customer site has `rylix_plan` in its site config (set by deploy/new-tenant.sh).
This module turns that plan into upstream Frappe settings, so no upstream code changes:

* a Module Profile that hides the modules the plan doesn't include, given to every user,
* hidden workspaces in the sidebar,
* a cap on the number of enabled users.

`rylix_max_users` in site config overrides the plan's default user cap, so the owner
console can sell extra seats without a new plan.
"""

import frappe
from frappe import _

PLANS = {
	"books-lite": {
		"label": "Books Lite",
		# Customers, suppliers and items live in Selling, Buying and Stock, so those
		# modules stay reachable; only their sidebar workspaces are hidden.
		"block_modules": [
			"CRM",
			"Projects",
			"Manufacturing",
			"Support",
			"Assets",
			"Maintenance",
			"Quality Management",
			"Subcontracting",
			"Telephony",
		],
		"hide_workspaces": [
			"Buying",
			"Stock",
			"CRM",
			"Manufacturing",
			"Projects",
			"Quality",
			"Support",
			"Assets",
		],
		"max_users": 3,
	},
	# "Business" in the pricing study (T186): full Books, selling, buying, stock, point of
	# sale, banking. Manufacturing, projects, assets, quality, maintenance, subcontracting,
	# CRM and helpdesk stay Enterprise-only. CRM and HR are paid add-ons (installed apps).
	"pro": {
		"label": "Pro",
		"block_modules": [
			"CRM",
			"Projects",
			"Manufacturing",
			"Support",
			"Assets",
			"Maintenance",
			"Quality Management",
			"Subcontracting",
		],
		"hide_workspaces": ["CRM", "Manufacturing", "Projects", "Quality", "Support", "Assets"],
		"max_users": 20,
	},
	# Full ERP plus Rylix CRM and Rylix People (HR and payroll). 0 = no user cap.
	"enterprise": {"label": "Enterprise", "block_modules": [], "hide_workspaces": [], "max_users": 0},
}

# Users that never count toward a plan and never get a module profile.
SYSTEM_USERS = ("Administrator", "Guest")


def current_plan():
	name = frappe.conf.get("rylix_plan")
	return name, PLANS.get(name)


def profile_name(plan):
	return f"Rylix {plan['label']}"


def max_users():
	_name, plan = current_plan()
	override = frappe.conf.get("rylix_max_users")
	if override is not None:
		return int(override)
	return plan["max_users"] if plan else 0


def apply_plan():
	"""Bring the site in line with its plan. Safe to run repeatedly."""
	_name, plan = current_plan()
	if not plan:
		return

	profile = None
	if plan["block_modules"]:
		profile = _upsert_module_profile(plan)
		for user in frappe.get_all(
			"User",
			filters={"user_type": "System User", "name": ("not in", SYSTEM_USERS)},
			pluck="name",
		):
			doc = frappe.get_doc("User", user)
			doc.module_profile = profile
			_copy_blocks(doc, profile).save(ignore_permissions=True)

	for ws in frappe.get_all("Workspace", filters={"public": 1}, fields=["name", "label"]):
		hidden = ws.name in plan["hide_workspaces"] or ws.label in plan["hide_workspaces"]
		frappe.db.set_value("Workspace", ws.name, "is_hidden", 1 if hidden else 0)

	frappe.clear_cache()


def _upsert_module_profile(plan):
	name = profile_name(plan)
	existing = set(frappe.get_all("Module Def", pluck="name"))
	doc = (
		frappe.get_doc("Module Profile", name)
		if frappe.db.exists("Module Profile", name)
		else frappe.new_doc("Module Profile")
	)
	doc.module_profile_name = name
	doc.set("block_modules", [{"module": m} for m in plan["block_modules"] if m in existing])
	doc.save(ignore_permissions=True)
	return doc.name


def _copy_blocks(user_doc, profile):
	user_doc.set(
		"block_modules",
		[{"module": d.module} for d in frappe.get_doc("Module Profile", profile).block_modules],
	)
	return user_doc


def user_before_insert(doc, method=None):
	"""New users get the plan's module profile."""
	_name, plan = current_plan()
	if not plan or not plan["block_modules"] or doc.name in SYSTEM_USERS:
		return
	if doc.user_type and doc.user_type != "System User":
		return
	name = profile_name(plan)
	if frappe.db.exists("Module Profile", name):
		doc.module_profile = name
		_copy_blocks(doc, name)


def user_validate(doc, method=None):
	"""Stop enabling more system users than the plan allows."""
	limit = max_users()
	if not limit or doc.name in SYSTEM_USERS or not doc.enabled or doc.user_type != "System User":
		return
	if not doc.is_new() and frappe.db.get_value("User", doc.name, "enabled"):
		return  # already counted
	count = frappe.db.count(
		"User",
		{
			"enabled": 1,
			"user_type": "System User",
			"name": ("not in", (*SYSTEM_USERS, doc.name)),
		},
	)
	if count >= limit:
		frappe.throw(
			_("Your plan includes {0} users. Upgrade your plan to add more.").format(limit),
			title=_("User limit reached"),
		)
