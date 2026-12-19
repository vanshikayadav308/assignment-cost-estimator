/*
 * Front end for the assignment cost estimator. Plain JavaScript, no build step:
 * the Django server serves this file directly, so the app runs after
 * `pip install` and `runserver` with nothing else to set up.
 *
 * All text coming back from the API is inserted with textContent (never as
 * HTML), and links are only created for https URLs.
 */
(function () {
  "use strict";

  let currency = "GBP";     // what the table shows; the API always returns GBP
  let lastResult = null;    // so the currency dropdown can redraw without a new request
  let lastInputs = null;    // the values the estimate was calculated from

  // ---------- small helpers ----------------------------------------------
  function h(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === "class") node.className = value;
      else node.setAttribute(key, value === true ? "" : value);
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined) continue;
      node.append(child.nodeType ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function money(gbp, fx) {
    const value = currency === "CHF" ? gbp * fx : gbp;
    return new Intl.NumberFormat("en-GB", {
      style: "currency", currency, maximumFractionDigits: 0, minimumFractionDigits: 0,
    }).format(value);
  }

  const gbpExact = (v) => new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" }).format(v);
  const chfExact = (v) => new Intl.NumberFormat("en-CH", { style: "currency", currency: "CHF" }).format(v);

  function sourceLinks(sources) {
    if (!sources || !sources.length) return null;
    return h("span", { class: "links" }, sources
      .filter((s) => s.url.startsWith("https://"))
      .map((s) => h("a", { href: s.url, target: "_blank", rel: "noopener noreferrer", title: s.label }, s.label.split(":")[0].replace("HMRC Employment Income Manual ", "HMRC ") + " ↗")));
  }

  function tagChip(tag) {
    if (!tag) return "";
    const kind = tag.startsWith("Taxable cash") ? "cash" : tag.startsWith("Taxable benefit") ? "bik" : "exempt";
    return h("span", { class: "tag " + kind }, tag);
  }

  // ---------- tabs ---------------------------------------------------------
  const tabs = [document.getElementById("tab-cost"), document.getElementById("tab-immigration")];
  function showTab(selected) {
    tabs.forEach((tab) => {
      const on = tab === selected;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
      document.getElementById(tab.getAttribute("aria-controls")).hidden = !on;
    });
    if (selected.id === "tab-immigration") loadImmigration();
  }
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => showTab(tab));
    tab.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
        const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
        next.focus(); showTab(next);
      }
    });
  });

  // ---------- form -----------------------------------------------------------
  const form = document.getElementById("cost-form");
  const NUMBER_FIELDS = ["base_salary_chf", "bonus_chf", "housing_monthly_gbp", "relocation_allowance_chf",
    "moving_costs_gbp", "temporary_housing_gbp", "fx_chf_per_gbp", "hypothetical_swiss_tax_override_chf"];

  function fillSelect(select, values) {
    select.replaceChildren(...values.map((v) => {
      const value = typeof v === "object" ? v.value : v;
      const label = typeof v === "object" ? v.label : v;
      return h("option", { value }, label);
    }));
  }

  async function loadDefaults() {
    const data = await (await fetch("/api/defaults/")).json();
    for (const name of ["home_country", "home_city", "host_country", "assignment_years"]) {
      fillSelect(form.elements[name], data.options[name]);
    }
    fillSelect(document.getElementById("sponsor-size"), data.options.sponsor_size);
    for (const [name, value] of Object.entries(data.values)) {
      if (form.elements[name]) form.elements[name].value = value;
    }
  }

  function readForm() {
    const payload = {};
    for (const el of form.elements) {
      if (!el.name) continue;
      payload[el.name] = NUMBER_FIELDS.includes(el.name) ? el.value.trim() : el.value;
    }
    // An empty override means "calculate it", so don't send it at all.
    if (payload.hypothetical_swiss_tax_override_chf === "") delete payload.hypothetical_swiss_tax_override_chf;
    return payload;
  }

  function clearErrors() {
    document.getElementById("form-error").hidden = true;
    form.querySelectorAll(".field-error").forEach((n) => n.remove());
    form.querySelectorAll("[aria-invalid]").forEach((n) => n.removeAttribute("aria-invalid"));
  }

  function showErrors(errors) {
    const banner = document.getElementById("form-error");
    const general = errors._form;
    let firstBad = null;
    for (const [field, message] of Object.entries(errors)) {
      const input = form.elements[field];
      if (!input) continue;
      input.setAttribute("aria-invalid", "true");
      input.closest("label").append(h("div", { class: "field-error" }, message));
      firstBad = firstBad || input;
    }
    banner.textContent = general || "Some details need fixing before the cost can be calculated.";
    banner.hidden = false;
    if (firstBad) firstBad.focus();
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearErrors();
    const button = form.querySelector("button.primary");
    button.disabled = true;
    button.textContent = "Calculating…";
    try {
      const payload = readForm();
      const response = await fetch("/api/estimate/", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) { showErrors(data.errors || { _form: "Something went wrong. Please try again." }); return; }
      lastResult = data;
      lastInputs = payload;
      renderResults();
      immigrationLoadedFor = null;   // inputs may have changed, so refresh that tab next time
    } catch (err) {
      showErrors({ _form: "Could not reach the server. Check it is still running and try again." });
    } finally {
      button.disabled = false;
      button.textContent = "Calculate cost";
    }
  });

  // ---------- results --------------------------------------------------------
  function renderResults() {
    const r = lastResult;
    const fx = r.totals.fx_chf_per_gbp;
    const target = document.getElementById("results");

    const summary = h("div", { class: "summary" },
      figure(money(r.totals.employer_cost_total_gbp, fx), `Total employer cost over ${r.years.length} year${r.years.length > 1 ? "s" : ""}`),
      figure(r.totals.multiple_total.toFixed(2) + " × home pay", `Home pay over the assignment is ${money(r.totals.home_pay_total_gbp, fx)}`),
      figure(r.social_security.country, "Social security system that applies"),
    );

    const currencySelect = h("select", { id: "currency" },
      h("option", { value: "GBP", selected: currency === "GBP" }, "Pounds (£)"),
      h("option", { value: "CHF", selected: currency === "CHF" }, "Swiss francs (CHF)"));
    currencySelect.addEventListener("change", (e) => { currency = e.target.value; renderResults(); });
    const toolbar = h("div", { class: "toolbar" },
      h("h2", { style: "margin:0" }, "Employer cost by year"),
      h("label", {}, "Show amounts in", currencySelect));

    target.replaceChildren(
      summary,
      h("div", { class: "card" }, toolbar, h("div", { class: "table-wrap" }, costTable(r, fx))),
      socialSecurityCard(r.social_security),
      workingCard(r),
      assumptionsCard(r.assumptions),
    );
  }

  function figure(value, label) {
    return h("div", { class: "figure" }, h("div", { class: "value" }, value), h("div", { class: "label" }, label));
  }

  function costTable(r, fx) {
    const n = r.years.length;
    const head = h("tr", {},
      h("th", { scope: "col" }, "Item"), h("th", { scope: "col", class: "tagcol" }, "UK tax treatment"),
      r.years.map((y) => h("th", { scope: "col" }, "Year " + (r.years.indexOf(y) + 1), h("small", {}, "UK tax year " + y))),
      n > 1 ? h("th", { scope: "col" }, "Total") : null);
    const body = h("tbody", {});
    const columnCount = 2 + n + (n > 1 ? 1 : 0);   // item, tax treatment, one per year, total

    for (const section of r.sections) {
      body.append(h("tr", { class: "section" }, h("th", { colspan: columnCount }, section.title)));
      for (const row of section.rows) {
        body.append(h("tr", {},
          h("td", {}, row.label, h("span", { class: "note" }, row.note), sourceLinks(row.sources)),
          h("td", { class: "tagcol" }, tagChip(row.tag)),
          row.amounts_gbp.map((v) => h("td", { class: "num" }, money(v, fx))),
          n > 1 ? h("td", { class: "num" }, money(row.total_gbp, fx)) : null));
      }
      body.append(h("tr", { class: "subtotal" }, h("td", {}, "Subtotal"), h("td", {}),
        section.subtotal_gbp.map((v) => h("td", { class: "num" }, money(v, fx))),
        n > 1 ? h("td", { class: "num" }, money(section.subtotal_total_gbp, fx)) : null));
    }
    body.append(
      h("tr", { class: "grand" }, h("td", {}, "Total employer cost"), h("td", {}),
        r.totals.employer_cost_by_year_gbp.map((v) => h("td", { class: "num" }, money(v, fx))),
        n > 1 ? h("td", { class: "num" }, money(r.totals.employer_cost_total_gbp, fx)) : null),
      h("tr", { class: "subtotal" }, h("td", {}, "Multiple of home pay"), h("td", {}),
        r.totals.multiple_by_year.map((v) => h("td", { class: "num" }, v.toFixed(2) + " ×")),
        n > 1 ? h("td", { class: "num" }, r.totals.multiple_total.toFixed(2) + " ×") : null));

    return h("table", {}, h("thead", {}, head), body);
  }

  function socialSecurityCard(ss) {
    return h("div", { class: "card" },
      h("h2", {}, "Which social security applies"),
      h("p", {}, h("b", {}, ss.headline)),
      h("p", {}, ss.rule),
      h("div", { class: "callout" }, ss.watch_out),
      sourceLinks(ss.sources));
  }

  function workingCard(r) {
    const w = r.working;
    const swiss = w.swiss;
    const kv = (rows) => h("table", {}, h("tbody", {}, rows.map(([k, v]) =>
      h("tr", {}, h("td", {}, k), h("td", { class: "num" }, v)))));

    const grossUps = w.gross_up.map((g) => h("details", {},
      h("summary", {}, `Tax on tax, ${g.year}: employer pays ${gbpExact(g.uk_tax_paid_by_employer)}`),
      h("div", { class: "working" },
        kv([
          ["UK taxable pay before any tax (I)", gbpExact(g.pay_before_tax)],
          ["UK tax paid by the employer (T)", gbpExact(g.uk_tax_paid_by_employer)],
          ["Total taxable pay (I + T)", gbpExact(g.total_taxable_pay)],
          ["Personal allowance after taper", gbpExact(g.uk_tax_working.personal_allowance)],
          ["Taxable income after allowance", gbpExact(g.uk_tax_working.taxable_income)],
          ["Taxed at 20%", gbpExact(g.uk_tax_working.basic_amount)],
          ["Taxed at 40%", gbpExact(g.uk_tax_working.higher_amount)],
          ["Taxed at 45%", gbpExact(g.uk_tax_working.additional_amount)],
          ["Check: T = UK tax on (I + T)", gbpExact(g.uk_tax_working.tax)],
        ]),
        h("p", { class: "muted" }, `Solved by repeating T = UK tax on (I + T) until it stopped changing (${g.iterations.length} passes). Last passes: ` +
          g.iterations.slice(-3).map((i) => `${i.step}: ${gbpExact(i.tax)}`).join(", ") + "."))));

    const swissBlock = h("details", {},
      h("summary", {}, "Hypothetical Swiss tax and social security (CHF a year)"),
      h("div", { class: "working" }, kv([
        ["Employee AHV/IV/EO (5.3%)", chfExact(swiss.social_security.ahv_iv_eo)],
        ["Employee unemployment insurance (1.1% up to CHF 148,200)", chfExact(swiss.social_security.alv)],
        ["Flat professional-expenses allowance", chfExact(swiss.professional_expenses)],
        ["Taxable income, canton and city of Zürich", chfExact(swiss.zurich_taxable_income)],
        ["Taxable income, federal", chfExact(swiss.federal_taxable_income)],
        ["Simple cantonal tax (before multiples)", chfExact(swiss.zurich_simple_tax)],
        ["Canton of Zürich (95%)", chfExact(swiss.canton_tax)],
        ["City of Zürich (119%)", chfExact(swiss.city_tax)],
        ["Federal tax", chfExact(swiss.federal_tax)],
        ["Calculated income tax", chfExact(swiss.computed_income_tax)],
        ["Income tax used in the table" + (swiss.used_override ? " (your override)" : ""), chfExact(swiss.income_tax)],
      ])));

    return h("div", { class: "card" }, h("h2", {}, "Working"), grossUps, swissBlock);
  }

  function assumptionsCard(list) {
    return h("div", { class: "card" }, h("h2", {}, "Assumptions this figure depends on"),
      h("ul", { class: "plain" }, list.map((a) => h("li", {}, a))));
  }

  // ---------- immigration tab ------------------------------------------------
  let immigrationLoadedFor = null;
  const sponsorSelect = document.getElementById("sponsor-size");
  sponsorSelect.addEventListener("change", () => { immigrationLoadedFor = null; loadImmigration(); });

  async function loadImmigration() {
    const body = document.getElementById("immigration-body");
    const years = (lastInputs || {}).assignment_years || form.elements.assignment_years.value;
    const start = (lastInputs || {}).assignment_start || form.elements.assignment_start.value;
    const key = [years, start, sponsorSelect.value].join("|");
    if (immigrationLoadedFor === key) return;
    const params = new URLSearchParams({ years, start, sponsor_size: sponsorSelect.value });
    const response = await fetch("/api/immigration/?" + params);
    const data = await response.json();
    if (!response.ok) {
      body.replaceChildren(h("div", { class: "card" }, h("div", { class: "banner" }, Object.values(data.errors).join(" "))));
      return;
    }
    immigrationLoadedFor = key;
    body.replaceChildren(
      h("div", { class: "card" }, h("h2", {}, data.route), h("p", {}, data.summary)),
      requirementCard(data.work_permit),
      requirementCard(data.business_visit, data.business_visit.needs_visa ? null : "No visa needed for a visit. An ETA is required."),
      requirementCard(data.passport),
      requirementCard(data.company_must_do),
      timelineCard(data.timeline),
      costCard(data.costs));
  }

  function requirementCard(section, callout) {
    return h("div", { class: "card" }, h("h2", {}, section.title),
      callout ? h("div", { class: "callout" }, callout) : null,
      section.requirements.map((r) => h("div", { class: "req" }, r.text, sourceLinks(r.sources))));
  }

  function timelineCard(t) {
    return h("div", { class: "card" }, h("h2", {}, t.title),
      t.steps.map((s) => h("div", { class: "req" }, s.text, sourceLinks(s.sources))));
  }

  function costCard(c) {
    const rows = c.items.map((i) => h("tr", {},
      h("td", {}, i.label, h("span", { class: "note" }, "Paid by: " + i.paid_by), sourceLinks(i.sources)),
      h("td", { class: "num" }, gbpExact(i.amount_gbp))));
    rows.push(h("tr", { class: "grand" }, h("td", {}, "Total"), h("td", { class: "num" }, gbpExact(c.total_gbp))));
    return h("div", { class: "card" }, h("h2", {}, c.title),
      h("table", { class: "cost-table" }, h("tbody", {}, rows)),
      h("p", { class: "muted" }, c.note));
  }

  // ---------- go ---------------------------------------------------------------
  loadDefaults().catch(() => {
    document.getElementById("results").replaceChildren(
      h("div", { class: "card" }, h("div", { class: "banner" }, "Could not load the form. Check the server is running and refresh.")));
  });
})();
