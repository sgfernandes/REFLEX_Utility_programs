/* REFLEX 632-entry Rates & Programs Database - static, no build step. Reads
   data/rates_programs.json produced by pipeline/build_rates_programs.py. */
(() => {
  "use strict";
  const CATS = ["Time-of-Use", "Critical Peak Pricing", "Dynamic / market pricing", "Interruptible / curtailable", "Standby service", "Cogeneration / SPP", "Other"];
  const SOURCES = { Base: "Rates & Programs Database", LBNL: "LBNL demand flexibility dataset", FEMP: "FEMP Utility Program Navigator" };
  const PROGRAM_ENTRY_TYPES = new Set(["Program", "Rider - Program"]);
  const PROGRAMS_ONLY = /(?:^|\/)programs\.html$/i.test(window.location.pathname);
  const $ = (s) => document.querySelector(s);
  const css = (v) => getComputedStyle($(".viz-root")).getPropertyValue(v).trim();
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  let ALL = [], stateFilter = "", sortKey = "state_label", sortAsc = true;

  $("#theme").addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    render();
  });

  const tip = $("#tip");
  const showTip = (html, x, y) => { tip.innerHTML = html; tip.style.opacity = 1; tip.style.left = `${x + 14}px`; tip.style.top = `${y + 14}px`; };
  const hideTip = () => { tip.style.opacity = 0; };

  // ---------------------------------------------------------------- filters
  function filtered(ignoreState = false) {
    const q = $("#q").value.trim().toLowerCase();
    const reg = $("#f-region").value, cat = $("#f-cat").value, ent = $("#f-entry").value, disp = $("#f-disp").value, src = $("#f-src").value;
    return ALL.filter((r) =>
      (!reg || r.regions.includes(reg)) && (!cat || r.categories.includes(cat)) && (!ent || r.entry_type === ent) &&
      (!disp || r.dispatchable === disp) && (!src || r.source === src) &&
      (ignoreState || !stateFilter || r.states.includes(stateFilter)) &&
      (!q || `${r.state_label} ${r.utility} ${r.name} ${r.program_rate_type} ${r.description}`.toLowerCase().includes(q)));
  }
  function fillSelect(sel, values, label = (v) => v) {
    for (const v of values) { const o = document.createElement("option"); o.value = v; o.textContent = label(v); sel.appendChild(o); }
  }

  // ---------------------------------------------------------------- map
  const FIPS = {"01":"AL","02":"AK","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT","10":"DE","11":"DC","12":"FL","13":"GA",
    "15":"HI","16":"ID","17":"IL","18":"IN","19":"IA","20":"KS","21":"KY","22":"LA","23":"ME","24":"MD","25":"MA","26":"MI",
    "27":"MN","28":"MS","29":"MO","30":"MT","31":"NE","32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC","38":"ND",
    "39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD","47":"TN","48":"TX","49":"UT","50":"VT","51":"VA",
    "53":"WA","54":"WV","55":"WI","56":"WY","72":"PR"};
  const BINS = [1, 4, 10, 20, 35];
  const BIN_LABELS = ["1–3", "4–9", "10–19", "20–34", "35+"];
  let STATES = null;
  function initMap(topo) {
    STATES = topojson.feature(topo, topo.objects.states).features;
    d3.select("#map").append("g").attr("class", "states").selectAll("path").data(STATES).join("path")
      .attr("d", d3.geoPath()).attr("stroke-linejoin", "round");
  }
  const binOf = (n) => { let b = -1; BINS.forEach((t, i) => { if (n >= t) b = i; }); return b; };
  function renderMap(rows) {
    if (!STATES) return;
    const by = {};
    for (const r of rows) for (const s of r.states) (by[s] ??= []).push(r);
    const ramp = [css("--seq-5"), css("--seq-4"), css("--seq-3"), css("--seq-2"), css("--seq-1")];
    const empty = css("--empty"), surface = css("--surface-1"), ink = css("--text-primary");
    d3.select("#map .states").selectAll("path")
      .attr("fill", (d) => { const n = (by[FIPS[d.id]] || []).length; return n ? ramp[binOf(n)] : empty; })
      .attr("stroke", (d) => FIPS[d.id] === stateFilter ? ink : surface)
      .attr("stroke-width", (d) => FIPS[d.id] === stateFilter ? 2.5 : 1)
      .style("cursor", (d) => by[FIPS[d.id]] ? "pointer" : "default")
      .on("mousemove", (e, d) => {
        const recs = by[FIPS[d.id]] || [], cats = {};
        for (const r of recs) for (const c of r.categories) cats[c] = (cats[c] || 0) + 1;
        const noun = PROGRAMS_ONLY ? "program entr" : "entr";
        showTip(`<strong>${esc(d.properties.name)}</strong> · ${recs.length} ${noun}${recs.length === 1 ? "y" : "ies"}` + (recs.length ? "<br>" : "") +
          Object.entries(cats).sort((a, b) => b[1] - a[1]).map(([c, n]) => `${esc(c)}: ${n}`).join("<br>"), e.clientX, e.clientY);
      })
      .on("mouseleave", hideTip)
      .on("click", (e, d) => { const st = FIPS[d.id]; if (!by[st] && st !== stateFilter) return; stateFilter = stateFilter === st ? "" : st; hideTip(); render(); });
    $("#map-legend").innerHTML = `<span>${PROGRAMS_ONLY ? "Program entries:" : "Entries:"}</span>` +
      BIN_LABELS.map((l, i) => `<span><span class="sw" style="background:${ramp[i]}"></span>${l}</span>`).join("") +
      (stateFilter ? `<span>· filtered to <strong>${esc(stateFilter)}</strong> (click again to clear)</span>` : "");
  }

  // ---------------------------------------------------------------- bars
  function renderBars(el, items, total) {
    const max = Math.max(1, ...items.map((d) => d[1]));
    el.innerHTML = items.map(([lab, n]) =>
      `<div class="row" data-tip="${esc(lab)}: ${n} of ${total} (${total ? Math.round(100 * n / total) : 0}%)">
         <span>${esc(lab)}</span><div class="track"><div class="fill" style="width:${100 * n / max}%"></div></div>
         <span class="val">${n} · ${total ? Math.round(100 * n / total) : 0}%</span></div>`).join("");
    el.querySelectorAll(".row").forEach((row) => {
      row.addEventListener("mousemove", (e) => showTip(row.dataset.tip, e.clientX, e.clientY));
      row.addEventListener("mouseleave", hideTip);
    });
  }

  // ---------------------------------------------------------------- table
  function detailHtml(r) {
    const f = (k, v) => v == null || v === "" ? "" : `<dt>${k}</dt><dd>${esc(v).replace(/\n/g, "<br>")}</dd>`;
    const term = r.contract_term ? `${r.contract_term} ${r.contract_unit || ""}`.trim() : null;
    return `<dl>${[
      f("Description", r.description), f("States", r.state_label), f("Utility type", r.utility_type), f("EIA utility number", r.eia_id),
      f("Program/rate type", r.program_rate_type), f("Enrollment", r.enrollment), f("Availability", r.availability),
      f("Minimum demand", r.min_demand), f("Maximum demand", r.max_demand), f("Demand basis", r.demand_unit),
      f("Incentive type", r.incentive_type), f("Incentive", r.incentive), f("Dynamic pricing type", r.dynamic_pricing_type),
      f("Event period", r.event_period), f("Minimum curtailable load", r.min_curtailable), f("Curtailment notice", r.notice),
      f("Max annual curtailable hours", r.max_hours), f("Penalty", r.penalty), f("Other curtailment terms", r.curtailment_info),
      f("Time-of-use periods", r.tou_periods), f("Minimum contract term", term), f("Contract notes", r.contract_notes),
      f("Source detail", r.data_source), f("Eligibility screen", r.eligibility_screen), f("Duplicate check", r.duplicate_check),
      f("Workbook row", r.row),
      r.link ? `<dt>Link</dt><dd><a href="${esc(r.link)}" target="_blank" rel="noopener">${esc(r.link)}</a></dd>` : "",
    ].join("")}</dl>`;
  }
  function renderTable(rows) {
    rows = rows.slice().sort((a, b) => {
      const x = a[sortKey] ?? "", y = b[sortKey] ?? "";
      return (x > y ? 1 : x < y ? -1 : 0) * (sortAsc ? 1 : -1);
    });
    document.querySelectorAll("th").forEach((th) => {
      th.classList.toggle("sorted", th.dataset.k === sortKey); th.classList.toggle("asc", th.dataset.k === sortKey && sortAsc);
    });
    $("#tbl tbody").innerHTML = rows.map((r, i) => `
      <tr class="main" data-i="${i}"><td>${esc(r.state_label)}</td><td>${esc(r.utility)}</td><td>${esc(r.name)}</td>
      <td>${esc(r.entry_type ?? "–")}</td><td>${esc(r.program_rate_type ?? "–")}</td><td>${esc(r.dispatchable ?? "–")}</td>
      <td>${esc(r.min_demand ?? "–")}</td><td><span class="badge" title="${esc(SOURCES[r.source])}">${esc(r.source)}</span>${r.eligibility_screen && /review/.test(r.eligibility_screen) ? ' <span class="badge to_code" title="Customer class not stated: review">review</span>' : ""}</td></tr>`).join("");
    $("#tbl tbody").querySelectorAll("tr.main").forEach((tr) => tr.addEventListener("click", () => {
      const nxt = tr.nextElementSibling;
      if (nxt && nxt.classList.contains("detail")) { nxt.remove(); return; }
      const d = document.createElement("tr"); d.className = "detail";
      d.innerHTML = `<td colspan="8">${detailHtml(rows[+tr.dataset.i])}</td>`; tr.after(d);
    }));
    $("#tbl-hint").textContent = `${rows.length} ${PROGRAMS_ONLY ? "program entries" : "entries"} · click a row for details · click a header to sort`;
    window.__rows = rows;
  }

  function render() {
    const rows = filtered();
    $("#t-n").textContent = rows.length;
    $("#t-u").textContent = new Set(rows.map((r) => r.utility)).size;
    $("#t-st").textContent = new Set(rows.flatMap((r) => r.states)).size;
    $("#t-d").textContent = rows.filter((r) => /^Dispatchable|Both/.test(r.dispatchable || "")).length;
    renderMap(filtered(true));
    renderBars($("#bars"), CATS.map((c) => [c, rows.filter((r) => r.categories.includes(c)).length]).filter((d) => d[1] || d[0] !== "Other"), rows.length);
    renderBars($("#bars2"), Object.keys(SOURCES).map((s) => [SOURCES[s], rows.filter((r) => r.source === s).length]), rows.length);
    renderTable(rows);
  }

  function toCsv(rows) {
    if (!rows.length) return "";
    const keys = Object.keys(rows[0]);
    const q = (v) => { v = Array.isArray(v) ? v.join(";") : v; return v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v); };
    return [keys.join(","), ...rows.map((r) => keys.map((k) => q(r[k])).join(","))].join("\n");
  }

  Promise.all([fetch("data/rates_programs.json").then((r) => r.json()), fetch("vendor/states-albers-10m.json").then((r) => r.json())])
  .then(([data, topo]) => {
    ALL = PROGRAMS_ONLY ? data.records.filter((r) => PROGRAM_ENTRY_TYPES.has(r.entry_type)) : data.records;
    $("#generated").textContent = `data built ${data.generated}`;
    fillSelect($("#f-region"), [...new Set(ALL.flatMap((r) => r.regions))].sort());
    fillSelect($("#f-cat"), CATS.filter((c) => ALL.some((r) => r.categories.includes(c))));
    fillSelect($("#f-entry"), [...new Set(ALL.map((r) => r.entry_type).filter(Boolean))].sort());
    fillSelect($("#f-disp"), [...new Set(ALL.map((r) => r.dispatchable).filter(Boolean))].sort());
    fillSelect($("#f-src"), Object.keys(SOURCES), (s) => SOURCES[s]);
    ["#q", "#f-region", "#f-cat", "#f-entry", "#f-disp", "#f-src"].forEach((s) => $(s).addEventListener("input", render));
    $("#reset").addEventListener("click", () => {
      ["#q", "#f-region", "#f-cat", "#f-entry", "#f-disp", "#f-src"].forEach((s) => ($(s).value = ""));
      stateFilter = ""; render();
    });
    document.querySelectorAll("th").forEach((th) => th.addEventListener("click", () => {
      sortAsc = sortKey === th.dataset.k ? !sortAsc : true; sortKey = th.dataset.k; render();
    }));
    $("#dl").addEventListener("click", () => {
      const blob = new Blob([toCsv(window.__rows || [])], { type: "text/csv" });
      const a = Object.assign(document.createElement("a"), {
        href: URL.createObjectURL(blob),
        download: PROGRAMS_ONLY ? "reflex_program_entries_filtered.csv" : "reflex_rates_programs_filtered.csv",
      });
      a.click(); URL.revokeObjectURL(a.href);
    });
    initMap(topo); render();
  }).catch((e) => { $("#tbl-hint").textContent = `Could not load data: ${e}`; });
})();
