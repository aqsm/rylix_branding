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

# Framework lockdown, on every plan: customers run the business apps, not the framework.
# Blocked for customer users (their module profile); Users, Printing, Email, Contacts and
# Data (import) stay open so a customer admin can run their own team and documents.
LOCKDOWN_MODULES = [
	"Build",
	"Custom",
	"Studio",
	"Automation",
	"Integrations",
	"Website",
	"Flow",
	"Workflow",
	"ERPNext Integrations",
	"EDI",
	"Telephony",
]
LOCKDOWN_WORKSPACES = ["Build", "Automation", "Integrations", "Website", "Flow", "System"]
# Roles that open the framework's customisation and scripting; removed from customer users.
LOCKDOWN_ROLES = ("Script Manager", "Workspace Manager", "Website Manager")

# Point of Sale on every plan (owner decision, 30 Nov 2026): this workspace is never hidden.
POS_WORKSPACE = "POS"

# Users that never count toward a plan and never get a module profile.
SYSTEM_USERS = ("Administrator", "Guest")


def plan_blocks(plan):
	return list(dict.fromkeys(plan["block_modules"] + LOCKDOWN_MODULES))


def plan_hidden_workspaces(plan):
	return list(dict.fromkeys(plan["hide_workspaces"] + LOCKDOWN_WORKSPACES))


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

	from rylix_branding.setup import ensure_pos_workspace

	ensure_pos_workspace()

	profile = _upsert_module_profile(plan)
	for user in frappe.get_all(
		"User",
		filters={"user_type": "System User", "name": ("not in", SYSTEM_USERS)},
		pluck="name",
	):
		doc = frappe.get_doc("User", user)
		doc.module_profile = profile
		_copy_blocks(doc, profile).save(ignore_permissions=True)  # validate strips locked roles

	hide = plan_hidden_workspaces(plan)
	for ws in frappe.get_all("Workspace", filters={"public": 1}, fields=["name", "label"]):
		hidden = (ws.name in hide or ws.label in hide) and ws.name != POS_WORKSPACE
		frappe.db.set_value("Workspace", ws.name, "is_hidden", 1 if hidden else 0)

	frappe.db.set_default(APPLIED_KEY, _plan_fingerprint())
	frappe.clear_cache()


APPLIED_KEY = "rylix_applied_plan"


def _rules_version():
	"""Changes whenever the plan rules in this file change, so a deploy re-applies them.

	Press updates sites without a migrate when no schema changed, so after_migrate alone
	does not see new rules; the hourly and login check compares this instead.
	"""
	import hashlib
	import json

	rules = json.dumps([PLANS, LOCKDOWN_MODULES, LOCKDOWN_WORKSPACES, LOCKDOWN_ROLES, POS_WORKSPACE], sort_keys=True)
	return hashlib.sha1(rules.encode()).hexdigest()[:12]


def _plan_fingerprint():
	name = frappe.conf.get("rylix_plan") or ""
	return f"{name}|{frappe.conf.get('rylix_max_users') or ''}|{_rules_version()}"


def ensure_plan_applied(*args, **kwargs):
	"""Apply the plan if the site config changed since it was last applied.

	Press writes `rylix_plan` into site_config after the apps are installed, so the
	after_install hook can run before the plan is known. This runs on every login
	and hourly, and costs one cached default lookup when nothing changed.
	"""
	try:
		if not frappe.conf.get("rylix_plan"):
			return
		if frappe.db.get_default(APPLIED_KEY) == _plan_fingerprint():
			return
		apply_plan()
		frappe.db.commit()
	except Exception:
		frappe.log_error(title="Rylix: could not apply plan")


def _upsert_module_profile(plan):
	name = profile_name(plan)
	existing = set(frappe.get_all("Module Def", pluck="name"))
	doc = (
		frappe.get_doc("Module Profile", name)
		if frappe.db.exists("Module Profile", name)
		else frappe.new_doc("Module Profile")
	)
	doc.module_profile_name = name
	doc.set("block_modules", [{"module": m} for m in plan_blocks(plan) if m in existing])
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
	if not plan or doc.name in SYSTEM_USERS:
		return
	if doc.user_type and doc.user_type != "System User":
		return
	name = profile_name(plan)
	if frappe.db.exists("Module Profile", name):
		doc.module_profile = name
		_copy_blocks(doc, name)


def user_validate(doc, method=None):
	"""Framework lockdown on roles, and stop enabling more system users than the plan allows."""
	if doc.name not in SYSTEM_USERS and frappe.conf.get("rylix_plan"):
		kept = [r for r in doc.get("roles") or [] if r.role not in LOCKDOWN_ROLES]
		if len(kept) != len(doc.get("roles") or []):
			doc.set("roles", kept)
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


def create_owner(email, full_name="", password=None):
	"""Create the customer's own login (System Manager). Called by the owner console."""
	if frappe.db.exists("User", email):
		return email
	first, _sep, last = (full_name or email.split("@")[0]).partition(" ")
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first,
			"last_name": last,
			"user_type": "System User",
			"send_welcome_email": 0,
			"new_password": password,
		}
	)
	user.insert(ignore_permissions=True)
	user.add_roles("System Manager")
	frappe.db.commit()
	return email


def usage():
	"""Numbers the owner console reads back: enabled users and database size."""
	users = frappe.db.count(
		"User", {"enabled": 1, "user_type": "System User", "name": ("not in", SYSTEM_USERS)}
	)
	size = frappe.db.sql(
		"""select coalesce(sum(data_length + index_length), 0) / 1048576
		from information_schema.tables where table_schema = %s""",
		frappe.conf.db_name,
	)[0][0]
	name, _plan = current_plan()
	return {"plan": name, "users": users, "db_size_mb": round(float(size), 1)}


def recent_errors(since=None, limit=200):
	"""This site's Error Log entries since a time, for the owner console's error tracking."""
	filters = {"creation": (">", since)} if since else {}
	return frappe.get_all(
		"Error Log",
		filters=filters,
		fields=["name", "creation", "method", "error"],
		order_by="creation asc",
		limit=int(limit),
	)
