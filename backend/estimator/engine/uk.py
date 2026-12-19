"""
UK income tax for 2026/27 (England, Wales and Northern Ireland rates) and the
"tax on tax" gross-up.

Why a gross-up is needed
------------------------
Under tax equalisation the employer pays the UK tax. That payment is itself
extra pay to the employee, so it is taxed too, which creates more tax to pay,
and so on. If T is the tax the employer ends up paying and I is the pay before
any tax, then:

    T = uk_tax(I + T)

There's no clean one-step formula because the rates change by band and the
personal allowance disappears between £100,000 and £125,140, so we solve it by
repeating the calculation until the answer stops moving.
"""

# Source: gov.uk/income-tax-rates (see sources.py -> "uk_income_tax").
PERSONAL_ALLOWANCE = 12_570.0
ALLOWANCE_TAPER_START = 100_000.0   # allowance drops £1 for every £2 above this
BASIC_RATE_LIMIT = 37_700.0         # width of the 20% band, measured after the allowance
HIGHER_RATE_LIMIT = 125_140.0       # taxable income above this is charged at 45%
BASIC_RATE, HIGHER_RATE, ADDITIONAL_RATE = 0.20, 0.40, 0.45


def personal_allowance(income: float) -> float:
    """Allowance after the high-income taper."""
    if income <= ALLOWANCE_TAPER_START:
        return PERSONAL_ALLOWANCE
    return max(0.0, PERSONAL_ALLOWANCE - (income - ALLOWANCE_TAPER_START) / 2)


def income_tax(income: float) -> float:
    """UK income tax on `income` (all of it treated as ordinary employment pay)."""
    return income_tax_working(income)["tax"]


def income_tax_working(income: float) -> dict:
    """Same as income_tax but returns every step, so the UI can show its working."""
    allowance = personal_allowance(income)
    taxable = max(0.0, income - allowance)

    basic = min(taxable, BASIC_RATE_LIMIT)
    higher = max(0.0, min(taxable, HIGHER_RATE_LIMIT) - BASIC_RATE_LIMIT)
    additional = max(0.0, taxable - HIGHER_RATE_LIMIT)

    tax = basic * BASIC_RATE + higher * HIGHER_RATE + additional * ADDITIONAL_RATE
    return {
        "income": income,
        "personal_allowance": allowance,
        "taxable_income": taxable,
        "basic_amount": basic,
        "higher_amount": higher,
        "additional_amount": additional,
        "tax": tax,
    }


def gross_up(pay_before_tax: float, tolerance: float = 0.005, max_iterations: int = 500):
    """Solve T = income_tax(pay_before_tax + T) by fixed-point iteration.

    Returns (T, trace) where trace lists each guess, which the UI shows as
    working. Each pass the guess moves by at most (marginal rate) of the
    previous change, and the marginal rate never reaches 100%, so the steps
    shrink and the loop settles quickly.

    Note on the taper: between £100,000 and £125,140 the effective marginal
    rate is 60% (the 40% rate, plus 40% on the £0.50 of allowance lost per
    extra £1 earned), still well below 100%, so convergence is guaranteed.
    """
    guess = 0.0
    trace = []
    for step in range(1, max_iterations + 1):
        new_guess = income_tax(pay_before_tax + guess)
        trace.append({"step": step, "tax": round(new_guess, 2)})
        if abs(new_guess - guess) < tolerance:
            return new_guess, trace
        guess = new_guess
    # Practically unreachable, but a silent wrong number would be worse than a crash.
    raise RuntimeError("UK tax gross-up did not converge")
