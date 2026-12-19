"""
Thin HTTP layer. All the real logic lives in estimator/engine and
estimator/immigration, which don't import Django, so they can be tested and
explained without the web framework in the way.
"""
import json
from datetime import date

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .engine.estimate import build_estimate
from .engine.sources import SOURCES
from .immigration import SPONSOR_SIZE_LABELS, build_immigration
from .validation import ValidationFailed, parse_inputs

# The assignment from the candidate pack; the form is pre-filled with it.
TEST_CASE = {
    "home_country": "Switzerland",
    "host_country": "United Kingdom",
    "home_city": "Zurich",
    "assignment_start": "2026-04-06",
    "assignment_years": 2,
    "base_salary_chf": 150000,
    "bonus_chf": 20000,
    "housing_monthly_gbp": 3000,
    "relocation_allowance_chf": 5000,
    "moving_costs_gbp": 6000,
    "temporary_housing_gbp": 4000,
    "fx_chf_per_gbp": 1.10,
}


def index(request):
    return render(request, "estimator/index.html")


@require_GET
def defaults(request):
    """Pre-filled form values and the choices for each dropdown."""
    return JsonResponse({
        "values": TEST_CASE,
        "options": {
            "home_country": ["Switzerland"],
            "host_country": ["United Kingdom"],
            "home_city": ["Zurich"],
            "assignment_years": [1, 2],
            "sponsor_size": [{"value": k, "label": v} for k, v in SPONSOR_SIZE_LABELS.items()],
        },
    })


# The API has no login and no cookies, so there's no session for CSRF to protect.
@csrf_exempt
@require_POST
def estimate(request):
    try:
        payload = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"errors": {"_form": "The request was not valid JSON."}}, status=400)
    try:
        inputs = parse_inputs(payload)
    except ValidationFailed as failure:
        return JsonResponse({"errors": failure.errors}, status=400)
    return JsonResponse(build_estimate(inputs))


@require_GET
def immigration(request):
    """Immigration tab data. Takes ?years=2&sponsor_size=medium_large&start=2026-04-06."""
    errors = {}
    years_raw = request.GET.get("years", "2")
    sponsor_size = request.GET.get("sponsor_size", "medium_large")
    start_raw = request.GET.get("start", TEST_CASE["assignment_start"])

    years = None
    if years_raw in ("1", "2"):
        years = int(years_raw)
    else:
        errors["years"] = "Assignment length must be 1 or 2 years."
    if sponsor_size not in SPONSOR_SIZE_LABELS:
        errors["sponsor_size"] = "Sponsor size must be one of: " + ", ".join(SPONSOR_SIZE_LABELS) + "."
    start = None
    try:
        start = date.fromisoformat(start_raw)
    except ValueError:
        errors["start"] = "Start date must look like 2026-04-06 (year-month-day)."
    if errors:
        return JsonResponse({"errors": errors}, status=400)
    return JsonResponse(build_immigration(years, sponsor_size, start))
