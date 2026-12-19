"""
Turns the raw JSON from the browser into clean, typed inputs.

Every problem is collected (not just the first one) and reported by field
name, so the form can show a readable message next to the right input instead
of the server falling over on a missing key or a string where a number should be.
"""
import math
from dataclasses import dataclass
from datetime import date

SUPPORTED_HOME_COUNTRY = "Switzerland"
SUPPORTED_HOST_COUNTRY = "United Kingdom"
SUPPORTED_HOME_CITY = "Zurich"
MAX_AMOUNT = 10_000_000          # stops absurd input producing absurd output
MAX_ASSIGNMENT_YEARS = 2         # see README: the Swiss PDA1 certificate covers up to 2 years


@dataclass
class EstimateInputs:
    home_country: str
    host_country: str
    home_city: str
    assignment_start: date
    assignment_years: int
    base_salary_chf: float
    bonus_chf: float
    housing_monthly_gbp: float
    relocation_allowance_chf: float
    moving_costs_gbp: float
    temporary_housing_gbp: float
    fx_chf_per_gbp: float
    hypothetical_swiss_tax_override_chf: float | None = None


class ValidationFailed(Exception):
    """Carries a {field: message} dict back to the view."""

    def __init__(self, errors: dict):
        super().__init__(errors)
        self.errors = errors


def _number(payload, field, label, errors, *, minimum=0.0, strictly_positive=False, required=True, default=None):
    """Read one numeric field, recording a readable error if it's bad."""
    raw = payload.get(field)
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        if required:
            errors[field] = f"{label} is required."
        return default
    # bool is a subclass of int in Python, but True/False is never a sensible amount.
    if isinstance(raw, bool):
        errors[field] = f"{label} must be a number."
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        errors[field] = f"{label} must be a number, for example 150000."
        return default
    if math.isnan(value) or math.isinf(value):
        errors[field] = f"{label} must be a finite number."
        return default
    if strictly_positive and value <= 0:
        errors[field] = f"{label} must be greater than zero."
        return default
    if value < minimum:
        errors[field] = f"{label} cannot be negative."
        return default
    if value > MAX_AMOUNT:
        errors[field] = f"{label} is too large (the limit is {MAX_AMOUNT:,})."
        return default
    return value


def _whole_number(raw):
    """Return raw as an int, or None if it isn't a whole number (so 1.5 and 'abc' both fail)."""
    if isinstance(raw, bool):
        return None
    try:
        as_float = float(raw)
    except (TypeError, ValueError):
        return None
    if math.isnan(as_float) or math.isinf(as_float) or as_float != int(as_float):
        return None
    return int(as_float)


def parse_inputs(payload) -> EstimateInputs:
    if not isinstance(payload, dict):
        raise ValidationFailed({"_form": "Send a JSON object with the assignment details."})

    errors: dict = {}

    home_country = str(payload.get("home_country", "")).strip()
    if home_country != SUPPORTED_HOME_COUNTRY:
        errors["home_country"] = f"Home country must be {SUPPORTED_HOME_COUNTRY}: that is the only route this tool covers."

    host_country = str(payload.get("host_country", "")).strip()
    if host_country != SUPPORTED_HOST_COUNTRY:
        errors["host_country"] = f"Host country must be {SUPPORTED_HOST_COUNTRY}: that is the only route this tool covers."

    home_city = str(payload.get("home_city", "")).strip()
    if home_city != SUPPORTED_HOME_CITY:
        errors["home_city"] = f"Home city must be {SUPPORTED_HOME_CITY}: Swiss tax is only modelled for the city of Zürich."

    start = None
    raw_start = payload.get("assignment_start")
    if not raw_start:
        errors["assignment_start"] = "Assignment start date is required."
    else:
        try:
            start = date.fromisoformat(str(raw_start))
        except ValueError:
            errors["assignment_start"] = "Assignment start date must look like 2026-04-06 (year-month-day)."

    years = None
    raw_years = payload.get("assignment_years")
    if raw_years in (None, ""):
        errors["assignment_years"] = "Assignment length is required."
    else:
        years = _whole_number(raw_years)
        if years is None:
            errors["assignment_years"] = "Assignment length must be a whole number of years (1 or 2)."
        elif not 1 <= years <= MAX_ASSIGNMENT_YEARS:
            errors["assignment_years"] = (
                f"Assignment length must be 1 or {MAX_ASSIGNMENT_YEARS} years. "
                "Longer assignments fall outside the 2-year Swiss detached-worker rule this tool applies."
            )
            years = None

    salary = _number(payload, "base_salary_chf", "Base salary", errors, strictly_positive=True)
    bonus = _number(payload, "bonus_chf", "Bonus", errors)
    housing = _number(payload, "housing_monthly_gbp", "Monthly housing cost", errors)
    relocation = _number(payload, "relocation_allowance_chf", "Relocation allowance", errors)
    moving = _number(payload, "moving_costs_gbp", "Moving costs", errors)
    temp_housing = _number(payload, "temporary_housing_gbp", "Temporary housing", errors)
    fx = _number(payload, "fx_chf_per_gbp", "Exchange rate", errors, strictly_positive=True)
    if fx is not None and not 0.3 <= fx <= 3:
        errors["fx_chf_per_gbp"] = "Exchange rate should be CHF per £1, between 0.3 and 3 (for example 1.10)."

    override = _number(
        payload, "hypothetical_swiss_tax_override_chf", "Swiss tax override", errors,
        required=False, default=None,
    )

    if errors:
        raise ValidationFailed(errors)

    return EstimateInputs(
        home_country=home_country, host_country=host_country, home_city=home_city,
        assignment_start=start, assignment_years=years,
        base_salary_chf=salary, bonus_chf=bonus, housing_monthly_gbp=housing,
        relocation_allowance_chf=relocation, moving_costs_gbp=moving,
        temporary_housing_gbp=temp_housing, fx_chf_per_gbp=fx,
        hypothetical_swiss_tax_override_chf=override,
    )
