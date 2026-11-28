"""Lebanese defaults.

ERPNext's setup wizard seeds a "Lebanon Tax" template at 10% VAT; Lebanon's standard VAT
rate is 11%. These hooks correct the rate as the wizard creates the account and templates.
"""

import frappe

UPSTREAM_RATE = 10.0
LEBANON_VAT = 11.0


def _is_lebanese(company):
	return bool(company) and frappe.db.get_value("Company", company, "country") == "Lebanon"


def fix_vat_account(doc, method=None):
	if (
		doc.account_type == "Tax"
		and (doc.account_name or "").strip().upper() == "VAT"
		and float(doc.tax_rate or 0) == UPSTREAM_RATE
		and _is_lebanese(doc.company)
	):
		doc.tax_rate = LEBANON_VAT


def fix_tax_template(doc, method=None):
	if not _is_lebanese(doc.company):
		return
	for row in doc.get("taxes") or []:
		field = "rate" if row.meta.has_field("rate") else "tax_rate"
		if float(row.get(field) or 0) == UPSTREAM_RATE:
			row.set(field, LEBANON_VAT)
