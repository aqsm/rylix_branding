app_name = "rylix_branding"
app_title = "Rylix Suite"
app_publisher = "Rylix"
app_description = "Rylix Suite branding for Frappe sites"
app_email = "hello@rylix.io"
app_license = "mit"

app_logo_url = "/assets/rylix_branding/images/rylix-logo.svg"

# Desk styling (colours only; layout stays upstream)
app_include_css = "/assets/rylix_branding/css/rylix.css"
web_include_css = "/assets/rylix_branding/css/rylix.css"

# Rylix product logos for ERPNext / HR / CRM on the apps screen and in the app switcher
override_whitelisted_methods = {"frappe.apps.get_apps": "rylix_branding.logos.get_apps"}
extend_bootinfo = "rylix_branding.logos.extend_bootinfo"

website_context = {
	"favicon": "/assets/rylix_branding/images/rylix-favicon.svg",
	"splash_image": "/assets/rylix_branding/images/rylix-logo.svg",
}

# apply_plan at install too, so a site Press creates with `rylix_plan` in its config is limited from the start
after_install = ["rylix_branding.setup.apply_branding", "rylix_branding.plans.apply_plan"]
after_migrate = ["rylix_branding.setup.apply_branding", "rylix_branding.plans.apply_plan"]

# The plan in site config can arrive after install (Press writes it later): re-check it
on_session_creation = "rylix_branding.plans.ensure_plan_applied"
scheduler_events = {"hourly": ["rylix_branding.plans.ensure_plan_applied"]}

# Lebanese VAT is 11%; ERPNext's setup data seeds 10%
doc_events = {
	"Account": {"before_insert": "rylix_branding.lebanon.fix_vat_account"},
	"Sales Taxes and Charges Template": {"before_insert": "rylix_branding.lebanon.fix_tax_template"},
	"Purchase Taxes and Charges Template": {"before_insert": "rylix_branding.lebanon.fix_tax_template"},
	"Item Tax Template": {"before_insert": "rylix_branding.lebanon.fix_tax_template"},
	# Plan limits (see plans.py)
	"User": {
		"before_insert": "rylix_branding.plans.user_before_insert",
		"validate": "rylix_branding.plans.user_validate",
	},
}
