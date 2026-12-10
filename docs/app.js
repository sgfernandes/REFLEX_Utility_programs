/* REFLEX program explorer - static, no build step. Reads data/programs.json produced by the pipeline. */
(() => {
  "use strict";
  const TIERS = ["None / real-time", "Under 1 hour", "1-4 hours", "Day-ahead", "Not specified"];
  const $ = (s) => document.querySelector(s);
  const css = (v) => getComputedStyle($(".viz-root")).getPropertyValue(v).trim();
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const fmtNotice = (m) => m == null ? "–" : m === 0 ? "none" : m < 60 ? `${m} min` : m < 1440 ? `${m / 60} hr` : "day-ahead";

  const isCoded = (r) => r.coding_status === "coded" || r.coding_status === "verified";
  const yn = (v) => v == null ? null : v ? "yes" : "no";
  let ALL = [], stateFilter = "", sortKey = "state", sortAsc = true;

  // ---------------------------------------------------------------- theme toggle (wins both ways over OS setting)
  $("#theme").addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    render();
  });

  // ---------------------------------------------------------------- tooltip
  const tip = $("#tip");
  const showTip = (html, x, y) => { tip.innerHTML = html; tip.style.opacity = 1; tip.style.left = `${x + 14}px`; tip.style.top = `${y + 14}px`; };
  const hideTip = () => { tip.style.opacity = 0; };

  // ---------------------------------------------------------------- filters
  function filtered(ignoreState = false) {
    const q = $("#q").value.trim().toLowerCase();
    const reg = $("#f-region").value, typ = $("#f-type").value, nt = $("#f-notice").value, st = $("#f-status").value;
    const ind = $("#f-ind").checked;
    return ALL.filter((r) =>
      (!ind || r.industrial_relevant === 1) && (!reg || r.region === reg) && (!typ || r.program_type === typ) &&
      (!nt || r.notice_tier === nt) && (!st || (st === "coded" ? isCoded(r) : r.coding_status === st)) &&
      (ignoreState || !stateFilter || r.state === stateFilter) &&
      (!q || `${r.state} ${r.pa_name} ${r.prog_name} ${r.program_type} ${r.region}`.toLowerCase().includes(q)));
  }

  function fillSelect(sel, values) {
    for (const v of values) { const o = document.createElement("option"); o.value = o.textContent = v; sel.appendChild(o); }
  }

  // ---------------------------------------------------------------- map (SVG choropleth, Albers USA with AK/HI insets)
  const FIPS = {"01":"AL","02":"AK","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT","10":"DE","11":"DC","12":"FL","13":"GA",
    "15":"HI","16":"ID","17":"IL","18":"IN","19":"IA","20":"KS","21":"KY","22":"LA","23":"ME","24":"MD","25":"MA","26":"MI",
    "27":"MN","28":"MS","29":"MO","30":"MT","31":"NE","32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC","38":"ND",
    "39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD","47":"TN","48":"TX","49":"UT","50":"VT","51":"VA",
    "53":"WA","54":"WV","55":"WI","56":"WY","72":"PR"};
  const BINS = [1, 2, 4, 7, 11];               // thresholds: 1, 2-3, 4-6, 7-10, 11+
  const BIN_LABELS = ["1", "2–3", "4–6", "7–10", "11+"];
  let STATES = null;

  function initMap(topo) {
    STATES = topojson.feature(topo, topo.objects.states).features;
    const svg = d3.select("#map");
    svg.append("defs").html(`<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line x1="0" y1="0" x2="0" y2="6" stroke="currentColor" stroke-width="1.6" opacity=".55"/></pattern>`);
    const path = d3.geoPath();
    const g = svg.append("g").attr("class", "states");
    g.selectAll("path").data(STATES).join("path").attr("d", path)
      .attr("data-st", (d) => FIPS[d.id]).attr("stroke-linejoin", "round");
    svg.append("g").attr("class", "hatches").selectAll("path").data(STATES).join("path").attr("d", path)
      .attr("data-st", (d) => FIPS[d.id]).attr("fill", "url(#hatch)").attr("pointer-events", "none");
  }

  function binOf(n) { let b = -1; BINS.forEach((t, i) => { if (n >= t) b = i; }); return b; }

  function renderMap(rows) {
    if (!STATES) return;
    const by = {};
    for (const r of rows) (by[r.state] ??= []).push(r);
    const ramp = [css("--seq-5"), css("--seq-4"), css("--seq-3"), css("--seq-2"), css("--seq-1")];
    const empty = css("--empty"), surface = css("--surface-1"), ink = css("--text-primary");
    d3.select("#map").style("color", css("--text-secondary"));
    d3.select("#map .states").selectAll("path")
      .attr("fill", (d) => { const n = (by[FIPS[d.id]] || []).length; return n ? ramp[binOf(n)] : empty; })
      .attr("stroke", (d) => FIPS[d.id] === stateFilter ? ink : surface)
      .attr("stroke-width", (d) => FIPS[d.id] === stateFilter ? 2.5 : 1)
      .style("cursor", (d) => by[FIPS[d.id]] ? "pointer" : "default")
      .on("mousemove", (e, d) => {
        const st = FIPS[d.id], recs = by[st] || [];
        const queued = recs.filter((r) => r.coding_status === "to_code").length;
        const types = {};
        for (const r of recs) types[r.program_type] = (types[r.program_type] || 0) + 1;
        showTip(`<strong>${esc(d.properties.name)}</strong> · ${recs.length} record${recs.length === 1 ? "" : "s"}` +
          (queued ? ` (${queued} awaiting coding)` : "") + (recs.length ? "<br>" : "") +
          Object.entries(types).sort((a, b) => b[1] - a[1]).map(([t, n]) => `${esc(t)}: ${n}`).join("<br>"), e.clientX, e.clientY);
      })
      .on("mouseleave", hideTip)
      .on("click", (e, d) => { const st = FIPS[d.id]; if (!by[st] && st !== stateFilter) return; stateFilter = stateFilter === st ? "" : st; hideTip(); render(); });
    d3.select("#map .hatches").selectAll("path").attr("display", (d) => {
      const recs = by[FIPS[d.id]] || [];
      return recs.length && recs.every((r) => r.coding_status === "to_code") ? null : "none";
    });
    $("#map-legend").innerHTML = `<span>Records:</span>` +
      BIN_LABELS.map((l, i) => `<span><span class="sw" style="background:${ramp[i]}"></span>${l}</span>`).join("") +
      `<span><span class="sw hatch"></span>only awaiting coding</span>` +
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
    const f = (k, v) => v == null || v === "" ? "" : `<dt>${k}</dt><dd>${v}</dd>`;
    const money = (a, u) => a == null ? null : `$${a} ${esc(u || "")}`;
    const urls = (r.urls || "").split(" | ").filter(Boolean).map((u) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u)}</a>`).join("<br>");
    return `<dl>${[
      f("Region", esc(r.region)), f("Customer class", esc(r.customer_class)), f("Source", esc(r.record_source)),
      f("Notification", esc(r.event_notification)), f("Shortest notice", fmtNotice(r.notice_minutes_min)),
      f("Max event hours", r.event_hours_max), f("Max events / yr", r.event_count_max),
      f("Summer event window", esc(r.event_window_summer)), f("Grid emergencies", r.grid_emergency == null ? null : r.grid_emergency ? "yes" : "no"),
      f("Requires specific rate", r.rate_or_tariff_dependency == null ? null : r.rate_or_tariff_dependency ? "yes" : "no"),
      f("Upfront incentive", money(r.upfront_amount, r.upfront_unit)), f("Capacity incentive", money(r.capacity_amount, r.capacity_unit)),
      f("Performance incentive", money(r.perf_amount, r.perf_unit)),
      f("Normalized capacity", r.capacity_usd_per_kw_yr == null ? null : `$${Math.round(r.capacity_usd_per_kw_yr)}/kW-yr`),
      f("Program in states", r.n_states > 1 ? `${r.n_states} (counted once as a unique program)` : null),
      f("Industrial customers eligible", yn(r.industrial_eligible)), f("Minimum size", r.min_size_kw == null ? null : `${r.min_size_kw} kW`),
      f("Participation", esc(r.participation_pathway)), f("Non-performance", esc(r.penalty_type)),
      f("Baseline / M&V", esc(r.baseline_method)), f("Contract term", r.contract_term_months == null ? null : `${r.contract_term_months} months`),
      f("Program status", esc(r.program_status)), f("Wholesale market link", esc(r.wholesale_linkage)),
      f("Notes", esc(r.notes)),
      f("Links", urls),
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
      <tr class="main" data-i="${i}"><td>${esc(r.state)}</td><td>${esc(r.pa_name)}</td><td>${esc(r.prog_name)}</td>
      <td>${esc(r.program_type)}</td><td>${esc(r.notice_tier)}</td><td>${esc(r.event_season ?? "–")}</td>
      <td>${esc(r.incentive_type ?? "–")}</td><td><span class="badge ${esc(r.coding_status)}">${r.coding_status === "to_code" ? "awaiting coding" : esc(r.coding_status)}</span></td></tr>`).join("");
    $("#tbl tbody").querySelectorAll("tr.main").forEach((tr) => tr.addEventListener("click", () => {
      const nxt = tr.nextElementSibling;
      if (nxt && nxt.classList.contains("detail")) { nxt.remove(); return; }
      const d = document.createElement("tr"); d.className = "detail";
      d.innerHTML = `<td colspan="8">${detailHtml(rows[+tr.dataset.i])}</td>`; tr.after(d);
    }));
    $("#tbl-hint").textContent = `${rows.length} records · click a row for details · click a header to sort`;
    window.__rows = rows;
  }

  // ---------------------------------------------------------------- render all
  function render() {
    const rows = filtered();
    $("#t-n").textContent = rows.length;
    $("#t-u").textContent = new Set(rows.map((r) => r.program_key)).size;
    $("#t-pa").textContent = new Set(rows.map((r) => r.pa_name)).size;
    $("#t-st").textContent = new Set(rows.map((r) => r.state)).size;
    $("#t-q").textContent = rows.filter((r) => r.coding_status === "to_code").length;
    renderMap(filtered(true));
    // bars count unique coded programs (multi-state programs once)
    const seen = new Set();
    const coded = rows.filter((r) => isCoded(r) && !seen.has(r.program_key) && seen.add(r.program_key));
    renderBars($("#bars"), TIERS.map((t) => [t, coded.filter((r) => r.notice_tier === t).length]), coded.length);
    renderBars($("#bars2"), [
      ["Performance", coded.filter((r) => r.has_performance === 1).length],
      ["Capacity", coded.filter((r) => r.has_capacity === 1).length],
      ["Upfront", coded.filter((r) => r.has_upfront === 1).length],
      ["Not stated", coded.filter((r) => r.has_performance == null).length],
    ], coded.length);
    renderTable(rows);
  }

  function toCsv(rows) {
    if (!rows.length) return "";
    const keys = Object.keys(rows[0]);
    const q = (v) => v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v);
    return [keys.join(","), ...rows.map((r) => keys.map((k) => q(r[k])).join(","))].join("\n");
  }

  // ---------------------------------------------------------------- boot
  Promise.all([fetch("data/programs.json").then((r) => r.json()), fetch("vendor/states-albers-10m.json").then((r) => r.json())])
  .then(([data, topo]) => {
    ALL = data.records;
    $("#generated").textContent = `data built ${data.generated}`;
    fillSelect($("#f-region"), [...new Set(ALL.map((r) => r.region).filter(Boolean))].sort());
    fillSelect($("#f-type"), [...new Set(ALL.map((r) => r.program_type).filter(Boolean))].sort());
    fillSelect($("#f-notice"), TIERS);
    ["#q", "#f-region", "#f-type", "#f-notice", "#f-status", "#f-ind"].forEach((s) => $(s).addEventListener("input", render));
    $("#reset").addEventListener("click", () => {
      $("#q").value = ""; ["#f-region", "#f-type", "#f-notice", "#f-status"].forEach((s) => ($(s).value = ""));
      $("#f-ind").checked = true; stateFilter = ""; render();
    });
    document.querySelectorAll("th").forEach((th) => th.addEventListener("click", () => {
      sortAsc = sortKey === th.dataset.k ? !sortAsc : true; sortKey = th.dataset.k; render();
    }));
    $("#dl").addEventListener("click", () => {
      const blob = new Blob([toCsv(window.__rows || [])], { type: "text/csv" });
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "reflex_programs_filtered.csv" });
      a.click(); URL.revokeObjectURL(a.href);
    });
    initMap(topo); render();
  }).catch((e) => { $("#tbl-hint").textContent = `Could not load data: ${e}`; });
})();
