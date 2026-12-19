"""
Immigration requirements for a Swiss employee sent to the UK subsidiary of
their Swiss employer for up to two years.

The route chosen is the Senior or Specialist Worker visa (Global Business
Mobility). It fits because the employee is already employed by the overseas
group (3 years), is being assigned to a UK branch of the same group, and the
assignment is temporary. Every requirement below carries the official page it
came from.
"""
from datetime import date

from .engine.sources import link

# Fees from the GOV.UK "how much it costs" page and the Home Office sponsor guidance.
VISA_FEE_UP_TO_3_YEARS_GBP = 819.0          # applying from outside the UK
HEALTHCARE_SURCHARGE_PER_YEAR_GBP = 1_035.0
CERTIFICATE_OF_SPONSORSHIP_FEE_GBP = 525.0
# Immigration Skills Charge: first 12 months, then each additional 6 months.
SKILLS_CHARGE = {
    "medium_large": {"first_12_months": 1_320.0, "each_extra_6_months": 660.0},
    "small_charitable": {"first_12_months": 480.0, "each_extra_6_months": 240.0},
}
SPONSOR_SIZE_LABELS = {
    "medium_large": "Medium or large sponsor",
    "small_charitable": "Small or charitable sponsor",
}


def _three_months_before(d: date) -> date:
    month = d.month - 3
    year = d.year
    if month < 1:
        month += 12
        year -= 1
    # Cap the day at 28 so we never build an impossible date such as 30 February.
    return date(year, month, min(d.day, 28))


def skills_charge(sponsor_size: str, years: int) -> float:
    rates = SKILLS_CHARGE[sponsor_size]
    extra_half_years = max(0, (years * 12 - 12) // 6)
    return rates["first_12_months"] + rates["each_extra_6_months"] * extra_half_years


def build_immigration(years: int, sponsor_size: str, start: date) -> dict:
    visa_fee = VISA_FEE_UP_TO_3_YEARS_GBP
    healthcare = HEALTHCARE_SURCHARGE_PER_YEAR_GBP * years
    cos = CERTIFICATE_OF_SPONSORSHIP_FEE_GBP
    isc = skills_charge(sponsor_size, years)

    costs = [
        {"label": "Visa application fee (outside the UK, stay of up to 3 years)", "amount_gbp": visa_fee,
         "paid_by": "Employee (usually reimbursed by the employer)", "sources": link("visa_ssw_cost")},
        {"label": f"Immigration Health Surcharge (£{HEALTHCARE_SURCHARGE_PER_YEAR_GBP:,.0f} a year x {years})",
         "amount_gbp": healthcare, "paid_by": "Employee (usually reimbursed by the employer)",
         "sources": link("visa_ssw_cost")},
        {"label": "Certificate of Sponsorship", "amount_gbp": cos, "paid_by": "UK employer (sponsor)",
         "sources": link("visa_sponsor_guidance")},
        {"label": f"Immigration Skills Charge ({SPONSOR_SIZE_LABELS[sponsor_size].lower()})", "amount_gbp": isc,
         "paid_by": "UK employer (sponsor)", "sources": link("visa_sponsor_guidance")},
    ]
    total = sum(c["amount_gbp"] for c in costs)

    apply_from = _three_months_before(start)
    latest_comfortable = date.fromordinal(start.toordinal() - 6 * 7)   # leaves 3 weeks for the decision + a buffer

    return {
        "route": "Senior or Specialist Worker visa (Global Business Mobility)",
        "summary": (
            "The employee needs a UK work visa before starting work in the UK. The Senior or Specialist Worker "
            "route is for existing employees of an overseas business sent to its UK branch or subsidiary."
        ),
        "work_permit": {
            "title": "Work permit",
            "requirements": [
                {"text": "A Senior or Specialist Worker visa (Global Business Mobility). Swiss nationals need a work visa "
                         "for work in the UK even though they can visit without one.",
                 "sources": link("visa_ssw_overview", "visa_gbm_rules")},
                {"text": "A valid Certificate of Sponsorship from the UK employer. The visa application must be made within "
                         "3 months of getting it.",
                 "sources": link("visa_ssw_eligibility")},
                {"text": "The employee has worked for the employer outside the UK. If paid under £73,900 a year, at least "
                         "12 months of that work is required. This employee has 3 years, so the condition is met.",
                 "sources": link("visa_ssw_eligibility")},
                {"text": "A job on the Home Office's list of eligible occupations, paid at least £52,500 a year or the "
                         "occupation's 'going rate', whichever is higher. CHF 170,000 is comfortably above £52,500.",
                 "sources": link("visa_ssw_eligibility")},
                {"text": "Maximum stay is the Certificate of Sponsorship period plus 14 days, up to 5 years, so a 2-year "
                         "assignment fits. The route does not lead to settlement.",
                 "sources": link("visa_ssw_overview", "visa_gbm_rules")},
                {"text": "At least £1,270 in savings held for 28 days, unless the employer certifies on the certificate that "
                         "it will cover the employee's costs for the first month.",
                 "sources": link("visa_ssw_cost")},
            ],
        },
        "business_visit": {
            "title": "Business visit before the assignment",
            "needs_visa": False,
            "requirements": [
                {"text": "No visa is needed for a short business visit. Swiss citizens must instead get an Electronic "
                         "Travel Authorisation (ETA) before travelling. A visit can last up to 6 months.",
                 "sources": link("visit_swiss_eta", "visit_check_visa")},
                {"text": "Permitted business activities include meetings, events and conferences. Doing work for the UK "
                         "company is not allowed on a visit, so any hands-on work must wait for the work visa.",
                 "sources": link("visit_swiss_eta", "visit_eta_rules")},
                {"text": "The ETA fee is set by the Home Office and is not included in the totals here. Check the GOV.UK ETA "
                         "service for the current fee when applying.",
                 "sources": link("visit_eta_rules")},
            ],
        },
        "passport": {
            "title": "Passport",
            "requirements": [
                {"text": "A valid passport or other travel document showing the employee's identity and nationality is "
                         "needed for the visa application, and it must be valid for the whole planned stay.",
                 "sources": link("visa_ssw_documents")},
            ],
        },
        "company_must_do": {
            "title": "What the company must do",
            "requirements": [
                {"text": "The UK subsidiary must hold a sponsor licence that covers Global Business Mobility workers "
                         "(it applies for one if it does not already have it).",
                 "sources": link("visa_sponsor_licence", "visa_sponsor_guidance")},
                {"text": "Assign a Certificate of Sponsorship to the employee and pay the certificate fee and the "
                         "Immigration Skills Charge.",
                 "sources": link("visa_sponsor_guidance")},
                {"text": "Optionally certify on the certificate that the company will cover the employee's maintenance "
                         "for the first month (up to £1,270), so the employee needs no savings evidence.",
                 "sources": link("visa_ssw_cost")},
                {"text": "Apply for a Swiss certificate of coverage (PDA1) so the employee stays in Swiss social security "
                         "and no UK National Insurance is due.",
                 "sources": link("uk_swiss_social_security")},
                {"text": "Run the employee through UK payroll (PAYE) from the first day of work.",
                 "sources": link("uk_new_employee_abroad")},
            ],
        },
        "timeline": {
            "title": "How long it takes",
            "steps": [
                {"text": f"The visa can be applied for up to 3 months before the start date, so from {apply_from:%d %B %Y} "
                         f"for a start on {start:%d %B %Y}.",
                 "sources": link("visa_ssw_eligibility")},
                {"text": "Once the application, biometrics and documents are in, a decision usually takes 3 weeks for "
                         "applications made from outside the UK.",
                 "sources": link("visa_processing_times")},
                {"text": f"Plan to apply by about {latest_comfortable:%d %B %Y} (6 weeks before the start) to leave room "
                         "for the 3-week decision plus time for biometrics and any follow-up questions.",
                 "sources": link("visa_processing_times")},
                {"text": "If the UK employer has no sponsor licence yet, add time for that application before anything "
                         "else can start. Check the current licence processing time on GOV.UK.",
                 "sources": link("visa_sponsor_licence")},
            ],
            "decision_weeks": 3,
            "apply_from": apply_from.isoformat(),
            "apply_by": latest_comfortable.isoformat(),
        },
        "costs": {
            "title": "How much it costs",
            "items": costs,
            "total_gbp": total,
            "sponsor_size": sponsor_size,
            "note": "Per employee, for the length of assignment chosen. Excludes the ETA fee and any sponsor licence fee.",
        },
    }
