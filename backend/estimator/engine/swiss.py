"""
Hypothetical Swiss tax and social security for a single person living in the
city of Zürich in 2026, with no church tax.

"Hypothetical" means: what the employee would have paid at home had they not
gone abroad. The employer deducts it from their assignment pay, so the
employee bears their normal home burden and the employer's cost goes down by
the same amount.

Simplifications (also listed in the assumptions the UI shows):
  * deductions limited to employee AHV/IV/EO and ALV contributions, the flat
    professional-expenses allowance and the insurance-premium allowance;
  * no occupational pension (BVG) and no pillar 3a, per the brief;
  * no commuting costs or other personal deductions;
  * 2026 tariffs and multiples applied to both assignment years.
The ESTV calculator gives a cross-check; the API accepts an override for the
total if you would rather paste its figure in.
"""
import math

# --- Social security, employee share (BSV table at 1 Jan 2026) ---------------
AHV_IV_EO_RATE = 0.053       # 4.35% AHV + 0.7% IV + 0.25% EO, on all pay
ALV_RATE = 0.011             # unemployment insurance, employee half of 2.2%
ALV_PAY_CAP = 148_200.0      # ALV only applies to pay up to this amount

# --- Deductions, from the ESTV / canton of Zürich documents ------------------
PROF_EXPENSE_RATE = 0.03     # flat allowance for other work costs...
PROF_EXPENSE_MIN, PROF_EXPENSE_MAX = 2_000.0, 4_000.0  # ...within these limits
# Insurance premiums and savings interest. The higher amount applies to people
# with no pillar 2 or 3a contributions, which is our case because BVG is left out.
ZH_INSURANCE_DEDUCTION = 4_350.0   # 2,900 x 1.5, canton Zürich
FED_INSURANCE_DEDUCTION = 2_700.0  # federal, single without pillar 2/3a

# --- Tax multiples (percent of the "simple" cantonal tax) ---------------------
ZH_CANTON_MULTIPLE = 0.95
ZH_CITY_MULTIPLE = 1.19

# Canton of Zürich "Grundtarif" for 2026, § 35 StG: (width of band in CHF, rate).
# The last band has no upper limit.
ZH_TARIFF = [
    (7_000, 0.00), (5_000, 0.02), (4_800, 0.03), (8_000, 0.04), (9_700, 0.05),
    (11_200, 0.06), (13_100, 0.07), (17_600, 0.08), (34_000, 0.09),
    (33_700, 0.10), (53_300, 0.11), (69_300, 0.12), (None, 0.13),
]

# Federal tariff for single people, 2026, Art. 36 para. 1 DBG. Each tuple is
# (income where the step starts, tax owed at that income, CHF per extra 100).
FED_TARIFF = [
    (15_200, 0.00, 0.77),
    (33_200, 138.60, 0.88),
    (43_500, 229.20, 2.64),
    (58_000, 612.00, 2.97),
    (76_200, 1_152.50, 5.94),
    (82_100, 1_502.95, 6.60),
    (108_900, 3_271.75, 8.80),
    (141_500, 6_140.55, 11.00),
    (185_100, 10_936.55, 13.20),
]
FED_FLAT_RATE_FROM = 794_000   # from here the federal tax is a flat 11.5%
FED_FLAT_RATE = 0.115


def employee_social_security(pay_chf: float) -> dict:
    """Employee AHV/IV/EO and ALV contributions on salary plus bonus."""
    ahv = pay_chf * AHV_IV_EO_RATE
    alv = min(pay_chf, ALV_PAY_CAP) * ALV_RATE
    return {"ahv_iv_eo": ahv, "alv": alv, "total": ahv + alv}


def _round_down_100(amount: float) -> float:
    """Swiss taxable income is rounded down to the next full CHF 100."""
    return math.floor(max(amount, 0.0) / 100.0) * 100.0


def zurich_simple_tax(taxable_income: float) -> float:
    """The 'einfache Staatssteuer': tariff applied before any multiple."""
    remaining = taxable_income
    tax = 0.0
    for width, rate in ZH_TARIFF:
        if remaining <= 0:
            break
        slice_ = remaining if width is None else min(remaining, width)
        tax += slice_ * rate
        remaining -= slice_
    return tax


def federal_tax(taxable_income: float) -> float:
    """Direct federal tax for a single person."""
    if taxable_income <= FED_TARIFF[0][0]:
        return 0.0
    if taxable_income >= FED_FLAT_RATE_FROM:
        return taxable_income * FED_FLAT_RATE
    # Find the last step that starts at or below this income.
    start, base, per_100 = max((s for s in FED_TARIFF if s[0] <= taxable_income), key=lambda s: s[0])
    return base + (taxable_income - start) / 100.0 * per_100


def hypothetical_tax_and_social_security(pay_chf: float, tax_override_chf=None) -> dict:
    """Everything the employer deducts for the Swiss side, with working shown."""
    ss = employee_social_security(pay_chf)

    # The flat professional allowance is 3% of net salary (pay less the social
    # security contributions), kept between the minimum and maximum.
    net_salary = pay_chf - ss["total"]
    prof_expenses = min(max(net_salary * PROF_EXPENSE_RATE, PROF_EXPENSE_MIN), PROF_EXPENSE_MAX)

    zh_taxable = _round_down_100(pay_chf - ss["total"] - prof_expenses - ZH_INSURANCE_DEDUCTION)
    fed_taxable = _round_down_100(pay_chf - ss["total"] - prof_expenses - FED_INSURANCE_DEDUCTION)

    simple = zurich_simple_tax(zh_taxable)
    canton = simple * ZH_CANTON_MULTIPLE
    city = simple * ZH_CITY_MULTIPLE
    federal = federal_tax(fed_taxable)
    computed_total = canton + city + federal

    used_override = tax_override_chf is not None
    return {
        "social_security": ss,
        "professional_expenses": prof_expenses,
        "zurich_taxable_income": zh_taxable,
        "federal_taxable_income": fed_taxable,
        "zurich_simple_tax": simple,
        "canton_tax": canton,
        "city_tax": city,
        "federal_tax": federal,
        "computed_income_tax": computed_total,
        "income_tax": float(tax_override_chf) if used_override else computed_total,
        "used_override": used_override,
    }
