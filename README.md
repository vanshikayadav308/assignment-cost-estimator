# Assignment cost estimate: Switzerland to UK

A small full-stack tool that tells a company what it will cost, and how long it will take, to send an employee from Switzerland to work in the UK. Built for The Cozm candidate assignment.

- **Cost estimate tab**: total employer cost per year and over the assignment when the employer pays the UK tax (tax equalisation, with the "tax on tax" gross-up solved by iteration).
- **Immigration tab**: work permit, business visit, passport, what the company must do, how long it takes and what it costs.
- Every tax rule and immigration requirement links to the official page it came from.

Loom walkthrough:(https://www.loom.com/share/411b21df291c47ccaeedc7d2877f700d)

## Run it

You need Python 3.10 or newer. Nothing else: no database, no Node, no API keys.

```bash
git clone https://github.com/vanshikayadav308/assignment-cost-estimator.git
cd assignment-cost-estimator/backend

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py runserver
```

Open http://127.0.0.1:8000/ and press **Calculate cost**. The form is pre-filled with the test case from the pack, so you get a cost table for both years straight away.

## Run the tests

From the `backend` folder, with the virtual environment active:

```bash
python manage.py test
```

## How it works

```
backend/
  estimator/
    engine/            pure Python, no Django: all the tax maths
      uk.py            UK income tax, personal allowance taper, gross-up iteration
      swiss.py         hypothetical Swiss tax and social security (Zürich, 2026)
      estimate.py      builds the four-section cost table
      sources.py       every official link, in one registry
    immigration.py     immigration requirements, fees and timeline (each with a source)
    validation.py      turns raw JSON into typed inputs, with readable errors
    views.py           thin HTTP layer
    templates/, static/  the front end (plain HTML, CSS and JavaScript, no build step)
    tests/             engine tests and API tests
```

**The gross-up.** Under tax equalisation the employer pays the UK tax, and that payment is itself taxable pay. With `I` as UK taxable pay before tax, the tax `T` satisfies `T = UKTax(I + T)`. Rates change between bands and the personal allowance is withdrawn between £100,000 and £125,140, so one multiplication is wrong. `uk.gross_up` repeats the calculation until the answer stops changing, and the UI shows the passes.

**Social security.** Switzerland's system continues (no UK National Insurance). HMRC's guidance for workers coming from Switzerland says to apply for a certificate of coverage (PDA1) when an employee of a Swiss employer is sent to the UK temporarily for up to 2 years. The test case is exactly 2 years, so it is on the limit; the tool therefore accepts assignments of 1 or 2 years only and says why.

**Relocation benefits.** Rent paid directly is a taxable benefit in kind. The CHF 5,000 allowance is taxable cash. Moving costs (£6,000) and temporary housing (£4,000) share HMRC's £8,000 qualifying-removal exemption, so £2,000 of the temporary housing is taxable.

**Swiss hypothetical tax.** Federal, canton (95%) and city of Zürich (119%) income tax for a single person with no church tax, using the 2026 tariffs, plus employee AHV/IV/EO and unemployment insurance. The deductions used are listed under "Assumptions" in the output. To match the ESTV calculator exactly, paste its figure into the optional "Swiss income tax override" field.

## Assumptions and limits

The full list is shown under every estimate. In short: UK 2026/27 rates for both years, a fixed exchange rate (an input), no occupational pension (BVG), Swiss employer contributions excluded because they are the same with or without the assignment, and only the Switzerland to UK route is supported. This is an exercise, not tax advice.

## AI tools used

I used Claude (Anthropic) to help research the UK and Swiss tax rules and the immigration requirements, to check figures against the official pages. 

## Sources

All official links are in `backend/estimator/engine/sources.py` and appear next to every figure in the app.
