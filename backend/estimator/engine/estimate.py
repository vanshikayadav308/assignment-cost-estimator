"""
Builds the employer cost estimate for a Switzerland -> UK assignment.

The table follows the layout the brief asks for:
  1. Home pay            salary and bonus as if the employee had stayed home
  2. Assignment benefits each tagged taxable cash / taxable benefit in kind / not taxable
  3. Host tax & charges  UK income tax on assignment pay (including tax on tax) + employer charges
  4. Deductions          hypothetical Swiss tax and social security

Money is held as plain floats inside the calculation and rounded to pence only
when a row is written out, so each row on screen is exactly what gets added up.
"""
from . import swiss, uk
from .sources import link

# Tags the UI shows next to each benefit.
CASH = "Taxable cash"
BIK = "Taxable benefit in kind"
EXEMPT = "Not taxable in the UK"

REMOVAL_EXEMPTION_CAP_GBP = 8_000.0   # HMRC: first £8,000 of qualifying removal costs is exempt


def _pence(amount: float) -> float:
    return round(amount + 0.0, 2)  # "+ 0.0" turns -0.0 into 0.0


def _split_removal_costs(moving: float, temp_housing: float) -> dict:
    """Apply the £8,000 qualifying-removal cap across moving costs and temporary housing.

    Both are qualifying categories (transporting belongings / travel; temporary
    living accommodation), but they share one cap per relocation. We fill the
    cap with moving costs first, then temporary housing. Which item is treated
    as the excess makes no difference to the tax, only to the label.
    """
    moving_exempt = min(moving, REMOVAL_EXEMPTION_CAP_GBP)
    left = REMOVAL_EXEMPTION_CAP_GBP - moving_exempt
    temp_exempt = min(temp_housing, left)
    return {
        "moving_exempt": moving_exempt,
        "moving_taxable": moving - moving_exempt,
        "temp_exempt": temp_exempt,
        "temp_taxable": temp_housing - temp_exempt,
    }


def build_estimate(inp) -> dict:
    fx = inp.fx_chf_per_gbp
    years = inp.assignment_years
    to_gbp = lambda chf: chf / fx

    home_pay_chf = inp.base_salary_chf + inp.bonus_chf
    swiss_calc = swiss.hypothetical_tax_and_social_security(
        home_pay_chf, inp.hypothetical_swiss_tax_override_chf
    )
    hypo_tax_gbp = to_gbp(swiss_calc["income_tax"])
    hypo_ss_gbp = to_gbp(swiss_calc["social_security"]["total"])
    net_home_pay_gbp = to_gbp(home_pay_chf) - hypo_tax_gbp - hypo_ss_gbp

    # --- Work out every year's numbers -------------------------------------
    per_year = []
    for index in range(years):
        first = index == 0
        start_year = inp.assignment_start.year + index
        label = f"{start_year}/{str(start_year + 1)[-2:]}"

        removal = _split_removal_costs(
            inp.moving_costs_gbp if first else 0.0,
            inp.temporary_housing_gbp if first else 0.0,
        )
        amounts = {
            "salary": to_gbp(inp.base_salary_chf),
            "bonus": to_gbp(inp.bonus_chf),
            "housing": inp.housing_monthly_gbp * 12,
            "relocation_cash": to_gbp(inp.relocation_allowance_chf) if first else 0.0,
            **removal,
        }

        # "I" in the brief: UK taxable pay before any tax. Net home pay after the
        # hypothetical deductions, plus everything that is taxable in the UK.
        taxable_benefits = (
            amounts["housing"] + amounts["relocation_cash"]
            + amounts["moving_taxable"] + amounts["temp_taxable"]
        )
        pay_before_tax = net_home_pay_gbp + taxable_benefits
        uk_tax, trace = uk.gross_up(pay_before_tax)
        amounts["uk_income_tax"] = uk_tax
        amounts["uk_employer_ni"] = 0.0
        amounts["hypo_tax"] = -hypo_tax_gbp
        amounts["hypo_ss"] = -hypo_ss_gbp

        per_year.append({
            "label": label,
            "amounts": amounts,
            "gross_up": {
                "pay_before_tax": _pence(pay_before_tax),
                "uk_tax_paid_by_employer": _pence(uk_tax),
                "total_taxable_pay": _pence(pay_before_tax + uk_tax),
                "effective_rate": round(uk_tax / (pay_before_tax + uk_tax), 4),
                "iterations": trace,
                "uk_tax_working": {k: _pence(v) for k, v in uk.income_tax_working(pay_before_tax + uk_tax).items()},
            },
        })

    # --- Lay the rows out -------------------------------------------------
    def row(key, label, tag, note, source_ids):
        values = [_pence(y["amounts"][key]) for y in per_year]
        return {
            "key": key, "label": label, "tag": tag, "note": note,
            "amounts_gbp": values, "total_gbp": _pence(sum(values)),
            "sources": link(*source_ids),
        }

    home_rows = [
        row("salary", "Base salary", None, "Paid as if the employee had stayed in Switzerland.", []),
        row("bonus", "Bonus", None, "Paid as if the employee had stayed in Switzerland.", []),
    ]
    benefit_rows = [
        row("housing", "Housing in London (rent paid by employer)", BIK,
            "Rent the employer pays directly to the landlord is a taxable benefit for the employee.",
            ["uk_new_employee_abroad"]),
        row("relocation_cash", "Relocation allowance (cash)", CASH,
            "A fixed cash sum is taxed as pay. It is not reimbursed against receipts, so the removal exemption does not cover it.",
            ["uk_removal_cap", "uk_removal_categories"]),
        row("moving_exempt", "Moving costs: flights and shipping (within the £8,000 limit)", EXEMPT,
            "Transporting belongings and travel qualify for the removal exemption, up to £8,000 per relocation in total.",
            ["uk_removal_cap", "uk_removal_categories"]),
        row("moving_taxable", "Moving costs: part above the £8,000 limit", BIK,
            "Anything above the £8,000 limit is taxable.", ["uk_removal_cap"]),
        row("temp_exempt", "Temporary housing, 4-week serviced apartment (within the limit)", EXEMPT,
            "Temporary living accommodation qualifies while the employee intends to move into permanent housing. It shares the same £8,000 limit as moving costs.",
            ["uk_removal_temp_housing", "uk_removal_cap"]),
        row("temp_taxable", "Temporary housing: part above the £8,000 limit", BIK,
            "Moving costs and temporary housing together exceed £8,000, so the excess is taxable.",
            ["uk_removal_temp_housing", "uk_removal_cap"]),
    ]
    # Drop rows that are zero in every year (for example when no removal cap is exceeded).
    benefit_rows = [r for r in benefit_rows if any(r["amounts_gbp"])]

    host_rows = [
        row("uk_income_tax", "UK income tax on assignment pay, including tax on tax", None,
            "Solved by iteration so that tax T = UK tax on (taxable pay + T). Bands and the personal allowance taper are applied each pass.",
            ["uk_income_tax", "uk_income_tax_past"]),
        row("uk_employer_ni", "UK employer National Insurance", None,
            "Nil: the employee stays in the Swiss social security system under a Swiss certificate of coverage (PDA1), so no UK National Insurance is due.",
            ["uk_swiss_social_security", "uk_employer_rates"]),
    ]
    deduction_rows = [
        row("hypo_tax", "Hypothetical Swiss income tax", None,
            "Federal, canton and city of Zürich income tax on the same salary and bonus for a single person, no church tax."
            + (" Figure supplied by the user." if swiss_calc["used_override"] else ""),
            ["ch_federal_tariff", "ch_zurich_tariff", "ch_zurich_canton_multiple", "ch_zurich_city_multiple"]),
        row("hypo_ss", "Hypothetical Swiss social security (AHV/IV/EO and unemployment insurance)", None,
            "Employee share only: 5.3% AHV/IV/EO on all pay plus 1.1% ALV on pay up to CHF 148,200. Occupational pension (BVG) left out.",
            ["ch_social_rates", "ch_alv_info"]),
    ]

    sections = [
        {"key": "home_pay", "title": "1. Home pay", "rows": home_rows},
        {"key": "benefits", "title": "2. Assignment benefits", "rows": benefit_rows},
        {"key": "host_tax", "title": "3. Host tax and charges paid by the employer", "rows": host_rows},
        {"key": "deductions", "title": "4. Deductions (hypothetical Swiss tax and social security)", "rows": deduction_rows},
    ]
    for section in sections:
        section["subtotal_gbp"] = [
            _pence(sum(r["amounts_gbp"][i] for r in section["rows"])) for i in range(years)
        ]
        section["subtotal_total_gbp"] = _pence(sum(section["subtotal_gbp"]))

    totals_by_year = [_pence(sum(s["subtotal_gbp"][i] for s in sections)) for i in range(years)]
    home_pay_by_year = sections[0]["subtotal_gbp"]
    grand_total = _pence(sum(totals_by_year))
    home_pay_total = _pence(sum(home_pay_by_year))

    return {
        "years": [y["label"] for y in per_year],
        "sections": sections,
        "totals": {
            "employer_cost_by_year_gbp": totals_by_year,
            "employer_cost_total_gbp": grand_total,
            "home_pay_by_year_gbp": home_pay_by_year,
            "home_pay_total_gbp": home_pay_total,
            "multiple_by_year": [round(t / h, 2) for t, h in zip(totals_by_year, home_pay_by_year)],
            "multiple_total": round(grand_total / home_pay_total, 2),
            "fx_chf_per_gbp": fx,
        },
        "working": {
            "gross_up": [{"year": y["label"], **y["gross_up"]} for y in per_year],
            "swiss": {k: (_pence(v) if isinstance(v, float) else v) for k, v in swiss_calc.items() if k != "social_security"}
                     | {"social_security": {k: _pence(v) for k, v in swiss_calc["social_security"].items()}},
            "net_home_pay_gbp": _pence(net_home_pay_gbp),
        },
        "social_security": social_security_decision(inp),
        "assumptions": assumptions(inp),
    }


def social_security_decision(inp) -> dict:
    """Which country's social security applies, and why."""
    return {
        "country": "Switzerland",
        "headline": "Swiss social security (AHV/IV/EO and ALV) continues. No UK National Insurance is charged.",
        "rule": (
            "HMRC's guidance for workers coming to the UK from Switzerland says you only pay into the Swiss "
            "scheme if you hold a certificate of coverage (PDA1) from the Swiss authorities. The guidance "
            "says to apply for one if you are employed in Switzerland by an employer that normally operates "
            "there, and are sent to work in the UK temporarily for up to 2 years. This employee has worked "
            "for the Swiss employer for 3 years, the employer is a Swiss company, and the assignment is "
            f"{inp.assignment_years} year(s), so the condition is met. The employee is therefore not liable to "
            "UK National Insurance, and the UK subsidiary pays no employer National Insurance either: "
            "the guidance says the employer's liability follows the employee's."
        ),
        "watch_out": (
            "A 2-year assignment sits exactly on the 2-year limit. If it is extended past 2 years, the "
            "certificate would need to be extended by agreement between the authorities, which HMRC says "
            "it only does in exceptional circumstances; otherwise UK National Insurance would start."
        ),
        "sources": link("uk_swiss_social_security", "uk_employer_rates"),
    }


def assumptions(inp) -> list:
    return [
        "The employee is UK tax resident in every assignment year and leaves Swiss tax residence for the assignment.",
        "2026/27 UK income tax rates and thresholds are used for every year, as the brief instructs "
        "(personal allowance £12,570, tapered away between £100,000 and £125,140; 20%/40%/45% bands).",
        "UK tax is paid in full by the employer (tax equalisation), including tax on the tax it pays.",
        "Housing rent is paid directly by the employer and treated as a taxable benefit in kind at its full cost.",
        "The relocation allowance is a fixed cash payment, so it is taxable cash.",
        "Moving costs and temporary housing are qualifying removal costs sharing one £8,000 exemption, "
        "paid within the HMRC time limit, and the temporary housing leads to permanent housing.",
        f"Exchange rate fixed at £1 = CHF {inp.fx_chf_per_gbp:.2f} for all years.",
        "Hypothetical Swiss tax: single person, city of Zürich, no church tax. Deductions: employee AHV/IV/EO and ALV, "
        "the flat professional-expenses allowance (3%, CHF 2,000 to 4,000), and the insurance-premium allowance for "
        "people without pillar 2 or 3a contributions. No commuting costs. 2026 tariffs and tax multiples "
        "(canton 95%, city 119%) are used for every year.",
        "Hypothetical Swiss social security covers the employee's AHV/IV/EO and ALV only. Occupational pension (BVG) is left out.",
        "Swiss employer contributions on home pay are the same with or without the assignment, so they are not an extra cost of it and are not in the total.",
        "Employer-paid costs for visas, sponsorship and immigration charges are shown on the Immigration tab and are not in this table.",
        "This is an exercise, not tax advice.",
    ]
