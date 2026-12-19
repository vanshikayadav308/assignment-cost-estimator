"""
Registry of official pages that every figure and rule in the tool comes from.

Every row the API returns carries a list of ids from this registry, and the
front end turns them into links. Keeping them in one place means a source can
be checked or replaced in one edit, and nothing can appear on screen without a
link behind it.

Only government, tax authority or regulator pages belong here.
"""

SOURCES = {
    # --- UK income tax and National Insurance -------------------------------
    "uk_income_tax": {
        "label": "GOV.UK: Income Tax rates and Personal Allowances",
        "url": "https://www.gov.uk/income-tax-rates",
        "publisher": "HM Revenue & Customs / GOV.UK",
    },
    "uk_income_tax_past": {
        "label": "GOV.UK: Income Tax rates and allowances, current and past years",
        "url": "https://www.gov.uk/government/publications/rates-and-allowances-income-tax/income-tax-rates-and-allowances-current-and-past",
        "publisher": "HM Revenue & Customs / GOV.UK",
    },
    "uk_employer_rates": {
        "label": "GOV.UK: Rates and thresholds for employers 2026 to 2027",
        "url": "https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027",
        "publisher": "HM Revenue & Customs / GOV.UK",
    },
    "uk_new_employee_abroad": {
        "label": "GOV.UK: New employee coming to work from abroad",
        "url": "https://www.gov.uk/guidance/new-employee-coming-to-work-from-abroad",
        "publisher": "HM Revenue & Customs / GOV.UK",
    },
    # --- UK treatment of relocation benefits --------------------------------
    "uk_removal_cap": {
        "label": "HMRC Employment Income Manual EIM03103: the £8,000 removal exemption",
        "url": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03103",
        "publisher": "HM Revenue & Customs",
    },
    "uk_removal_temp_housing": {
        "label": "HMRC Employment Income Manual EIM03117: temporary living accommodation",
        "url": "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03117",
        "publisher": "HM Revenue & Customs",
    },
    "uk_removal_categories": {
        "label": "GOV.UK: Relocation expenses (480: Appendix 7)",
        "url": "https://www.gov.uk/guidance/relocation-expenses-480-appendix-7",
        "publisher": "HM Revenue & Customs / GOV.UK",
    },
    # --- Social security: which country applies -----------------------------
    "uk_swiss_social_security": {
        "label": "GOV.UK: Social security contributions for workers coming to the UK from Switzerland",
        "url": "https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland",
        "publisher": "HM Revenue & Customs / GOV.UK",
    },
    # --- Swiss social security ----------------------------------------------
    "ch_social_rates": {
        "label": "Swiss Federal Social Insurance Office: contribution rates as at 1 Jan 2026",
        "url": "https://sozialversicherungen.admin.ch/de/d/6877/download",
        "publisher": "Bundesamt für Sozialversicherungen (BSV)",
    },
    "ch_alv_info": {
        "label": "AHV-IV information centre: unemployment insurance (ALV) contributions",
        "url": "https://www.ahv-iv.ch/p/2.08.d",
        "publisher": "AHV/IV information centre (Swiss federal social insurance)",
    },
    # --- Swiss income tax (hypothetical tax) --------------------------------
    "ch_federal_tariff": {
        "label": "ESTV circular 2-215-D-2025: federal tax tariff and deductions for 2026",
        "url": "https://www.estv.admin.ch/dam/de/sd-web/vFK3ntWLQ4s4/2-215-D-2025-d.pdf",
        "publisher": "Eidgenössische Steuerverwaltung (ESTV)",
    },
    "ch_zurich_tariff": {
        "label": "ESTV Kantonsblatt Zürich: cantonal tariff and deductions from tax period 2026",
        "url": "https://www.estv2.admin.ch/stp/kb/zh-de.pdf",
        "publisher": "Eidgenössische Steuerverwaltung (ESTV)",
    },
    "ch_zurich_canton_multiple": {
        "label": "Canton of Zürich: Staatssteuerfuss 95% for 2026 and 2027",
        "url": "https://www.zh.ch/de/steuern-finanzen/steuern/steuerstatistiken/aktuelle-gemeinde-steuerfuesse.html",
        "publisher": "Kanton Zürich",
    },
    "ch_zurich_city_multiple": {
        "label": "City of Zürich budget 2026: municipal tax multiple of 119%",
        "url": "https://www.stadt-zuerich.ch/content/dam/web/de/aktuell/publikationen/2025/budget/budget-2026-beschluss-gemeinderat.pdf",
        "publisher": "Stadt Zürich",
    },
    "ch_tax_calculator": {
        "label": "ESTV tax calculator (use it to cross-check the Swiss figure)",
        "url": "https://swisstaxcalculator.estv.admin.ch/#/calculator/income-wealth-tax",
        "publisher": "Eidgenössische Steuerverwaltung (ESTV)",
    },
    # --- Immigration ---------------------------------------------------------
    "visa_ssw_overview": {
        "label": "GOV.UK: Senior or Specialist Worker visa (Global Business Mobility)",
        "url": "https://www.gov.uk/senior-specialist-worker-visa",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_ssw_eligibility": {
        "label": "GOV.UK: Senior or Specialist Worker visa: eligibility",
        "url": "https://www.gov.uk/senior-specialist-worker-visa/eligibility",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_ssw_cost": {
        "label": "GOV.UK: Senior or Specialist Worker visa: how much it costs",
        "url": "https://www.gov.uk/senior-specialist-worker-visa/how-much-it-costs",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_ssw_documents": {
        "label": "GOV.UK: Senior or Specialist Worker visa: documents you need",
        "url": "https://www.gov.uk/senior-specialist-worker-visa/documents-you-need-to-apply",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_processing_times": {
        "label": "GOV.UK: Visa processing times for applications outside the UK",
        "url": "https://gov.uk/visa-processing-times",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_sponsor_licence": {
        "label": "GOV.UK: UK visa sponsorship for employers",
        "url": "https://www.gov.uk/uk-visa-sponsorship-employers",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_sponsor_guidance": {
        "label": "Home Office: Sponsor a Global Business Mobility worker (sponsor guidance)",
        "url": "https://assets.publishing.service.gov.uk/media/6605989ae8c442197c220317/Sponsor-Global-Business-Mobility-worker-04-24-v1.0.pdf",
        "publisher": "Home Office / GOV.UK",
    },
    "visa_gbm_rules": {
        "label": "Immigration Rules: Appendix Global Business Mobility routes",
        "url": "https://www.gov.uk/guidance/immigration-rules/immigration-rules-appendix-global-business-mobility-routes",
        "publisher": "Home Office / GOV.UK",
    },
    "visit_swiss_eta": {
        "label": "GOV.UK: Visiting the UK as an EU, EEA or Swiss citizen",
        "url": "https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen",
        "publisher": "Home Office / GOV.UK",
    },
    "visit_check_visa": {
        "label": "GOV.UK: Check if you need a UK visa (Switzerland, tourism or short visit)",
        "url": "https://www.gov.uk/check-uk-visa/y/switzerland/no/tourism",
        "publisher": "Home Office / GOV.UK",
    },
    "visit_eta_rules": {
        "label": "GOV.UK: What you can and cannot do with an ETA",
        "url": "https://www.gov.uk/eta/what-you-can-cannot-do",
        "publisher": "Home Office / GOV.UK",
    },
}


def link(*ids):
    """Turn source ids into the small dicts the API sends to the front end.

    Raises KeyError on an unknown id on purpose: a typo here should fail loudly
    in the tests rather than silently ship a row with no source.
    """
    return [{"id": i, **SOURCES[i]} for i in ids]
