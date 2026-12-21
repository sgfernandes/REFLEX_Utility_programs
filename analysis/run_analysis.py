"""Describe the 632-entry Rates & Programs Database and EIA-861 context.

Inputs: data/rates_programs.csv and data/eia861_dr_panel.csv
Outputs: analysis/results.json, figures, and tables.

Run from the repository root: python3 analysis/run_analysis.py
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml
from scipy import stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "analysis" / "figures"
TAB = ROOT / "analysis" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": TEXT, "axes.titlelocation": "left",
    "figure.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False, "lines.linewidth": 2,
})
R: dict = {}


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220, facecolor="white")
    plt.close(fig)


def pct(n, d):
    return round(100 * n / d, 1) if d else 0


def split_values(value):
    if pd.isna(value) or not str(value).strip():
        return []
    return [part.strip() for part in str(value).split(";") if part.strip()]


# Remove plots and tables from the previous industrial-only analysis so a rebuild
# does not leave stale results beside the current 632-entry analysis.
for name in [
    "fig1_type_by_region.png", "fig2_notice_tiers.png", "fig3_characteristics.png",
    "fig4_price_of_speed.png", "fig5_classifier_importance.png", "fig6_cluster_heatmap.png",
]:
    (FIG / name).unlink(missing_ok=True)
for name in ["type_by_region.csv", "price_of_speed.csv", "classifier_importance.csv",
             "cluster_profiles.csv", "cluster_membership.csv"]:
    (TAB / name).unlink(missing_ok=True)


# ================================================================= 1. Merged Rates & Programs Database
entries = pd.read_csv(ROOT / "data" / "rates_programs.csv")
entry_order = ["Rate", "Rider - Rate", "Program", "Rider - Program"]
source_order = ["Base", "LBNL", "FEMP"]
entry_counts = entries.entry_type.value_counts().reindex(entry_order, fill_value=0)
source_counts = entries.source.value_counts().reindex(source_order, fill_value=0)
source_entry = pd.crosstab(entries.source, entries.entry_type).reindex(
    index=source_order, columns=entry_order, fill_value=0)

state_rows = entries.assign(state_list=entries.states.map(split_values)).explode("state_list")
state_rows = state_rows.rename(columns={"state_list": "state"}).dropna(subset=["state"])
us_states = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
represented_states = set(state_rows.state) & us_states
region_rows = entries.assign(region_list=entries.regions.map(split_values)).explode("region_list")
region_rows = region_rows.rename(columns={"region_list": "region"}).dropna(subset=["region"])
region_order = ["West", "Northeast/Mid-Atlantic", "Southeast", "Texas", "Midwest/Central"]
region_counts = region_rows.region.value_counts().reindex(region_order, fill_value=0)
state_counts = state_rows.state.value_counts().sort_values(ascending=False)

category_rows = entries.assign(category_list=entries.categories.map(split_values)).explode("category_list")
category_rows = category_rows.rename(columns={"category_list": "category"}).dropna(subset=["category"])
category_counts = category_rows.category.value_counts().sort_values(ascending=False)

dispatch_order = ["Dispatchable", "Both", "Non-Dispatchable", "Other"]
dispatch_counts = entries.dispatchable.value_counts().reindex(dispatch_order, fill_value=0)
dispatch_by_entry = pd.crosstab(entries.entry_type, entries.dispatchable).reindex(
    index=entry_order, columns=dispatch_order, fill_value=0)
dispatch_share = dispatch_by_entry.div(dispatch_by_entry.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 100

field_labels = {
    "Minimum demand": "min_demand", "Maximum demand": "max_demand", "Availability": "availability",
    "Incentive type": "incentive_type", "Incentive amount": "incentive", "Event period": "event_period",
    "Curtailment notice": "notice", "Maximum event hours": "max_hours", "Penalty": "penalty",
    "Time-of-use periods": "tou_periods", "Eligibility screen": "eligibility_screen", "Source link": "link",
}
field_n = {label: int(entries[col].notna().sum()) for label, col in field_labels.items()}
field_pct = {label: pct(n, len(entries)) for label, n in field_n.items()}
review_mask = entries.eligibility_screen.fillna("").str.contains("review", case=False)
program_related = int(entries.entry_type.isin(["Program", "Rider - Program"]).sum())
rate_related = int(entries.entry_type.isin(["Rate", "Rider - Rate"]).sum())
multi_state_n = int(entries.states.map(lambda value: len(split_values(value)) > 1).sum())

R["dataset"] = {
    "entries_total": int(len(entries)),
    "program_related_entries": program_related,
    "rate_related_entries": rate_related,
    "unique_utilities_and_administrators": int(entries.utility.nunique()),
    "states_total": int(len(represented_states)),
    "jurisdictions_total": int(state_rows.state.nunique()),
    "unrepresented_states": sorted(us_states - represented_states),
    "state_entry_mentions": int(len(state_rows)),
    "multi_state_entries": multi_state_n,
    "entries_by_source": {k: int(v) for k, v in source_counts.items()},
    "entries_by_entry_type": {k: int(v) for k, v in entry_counts.items()},
    "source_by_entry_type": {source: {kind: int(source_entry.loc[source, kind]) for kind in entry_order}
                             for source in source_order},
    "entries_by_region": {k: int(v) for k, v in region_counts.items()},
    "entries_by_state": {k: int(v) for k, v in state_counts.items()},
    "category_incidence": {k: int(v) for k, v in category_counts.items()},
    "dispatchability": {k: int(v) for k, v in dispatch_counts.items()},
    "dispatchability_by_entry_type": {kind: {disp: int(dispatch_by_entry.loc[kind, disp]) for disp in dispatch_order}
                                      for kind in entry_order},
    "field_record_counts": field_n,
    "field_record_percentages": field_pct,
    "eligibility_review_entries": int(review_mask.sum()),
    "eligibility_screened_entries": int(entries.eligibility_screen.notna().sum()),
    "source_composition_note": ("The 632 rows are rates and program entries, not 632 distinct demand-response programs. "
                                "Multi-state entries count once in the total and once in every listed state."),
}

source_entry.to_csv(TAB / "entry_counts_by_source.csv")
state_counts.rename_axis("state").rename("entries").to_csv(TAB / "entries_by_state.csv")
region_counts.rename_axis("region").rename("state-entry mentions").to_csv(TAB / "entries_by_region.csv")
category_counts.rename_axis("category").rename("entries").to_csv(TAB / "category_incidence.csv")
dispatch_by_entry.to_csv(TAB / "dispatchability_by_entry_type.csv")
pd.DataFrame({"records": field_n, "share_percent": field_pct}).to_csv(TAB / "field_completeness.csv")

# Figure 1: source and entry-type composition
fig, ax = plt.subplots(figsize=(7.0, 3.0))
left = np.zeros(len(source_order))
for i, kind in enumerate(entry_order):
    values = source_entry[kind].values
    ax.barh(source_order, values, left=left, color=SERIES[i], height=0.58,
            label=kind.replace("Rider - ", "Rider: "), edgecolor="white", linewidth=1.2)
    left += values
for y, total in enumerate(source_counts.values):
    ax.text(total + 4, y, f"n={total}", va="center", color=TEXT, fontsize=8)
ax.invert_yaxis(); ax.set_xlim(0, max(source_counts.values) * 1.2)
ax.set_xlabel("Entries"); ax.set_title("Entries by source and type (N=632)")
ax.legend(ncol=2, fontsize=7.5, loc="lower right", bbox_to_anchor=(1.0, 1.02))
ax.grid(axis="y", visible=False)
save(fig, "fig1_source_entry_type")

# Figure 2: state-entry coverage (multi-state entries appear in every listed state)
top_states = state_counts.head(18).sort_values()
fig, ax = plt.subplots(figsize=(6.7, 4.0))
ax.barh(top_states.index, top_states.values, color=SERIES[0], height=0.62)
for y, value in enumerate(top_states.values):
    ax.text(value + 0.8, y, str(int(value)), va="center", fontsize=7.5, color=TEXT)
ax.set_xlim(0, top_states.max() * 1.18); ax.set_xlabel("Entries available in state")
ax.set_title("States with the most listed entries")
ax.grid(axis="y", visible=False)
save(fig, "fig2_state_coverage")

# Figure 3: category incidence (multi-category records count in each category)
top_categories = category_counts.sort_values()
fig, ax = plt.subplots(figsize=(7.2, 3.8))
ax.barh(top_categories.index, top_categories.values, color=SERIES[2], height=0.62)
for y, value in enumerate(top_categories.values):
    ax.text(value + 2, y, f"{int(value)} ({pct(value, len(entries)):.1f}%)", va="center", fontsize=7.5, color=TEXT)
ax.set_xlim(0, top_categories.max() * 1.34); ax.set_xlabel("Entries; categories can overlap")
ax.set_title("Rate and program categories")
ax.grid(axis="y", visible=False)
save(fig, "fig3_category_incidence")

# Figure 4: dispatchability by entry type
fig, ax = plt.subplots(figsize=(7.0, 3.2))
left = np.zeros(len(entry_order))
for i, disp in enumerate(dispatch_order):
    vals = dispatch_share[disp].values
    ax.barh(entry_order, vals, left=left, color=SERIES[i], height=0.62,
            label=disp, edgecolor="white", linewidth=1.0)
    left += vals
ax.set_xlim(0, 100); ax.set_xlabel("Share of entry type")
ax.set_title("Dispatchability by entry type")
ax.legend(ncol=2, fontsize=7.5, loc="lower right", bbox_to_anchor=(1.0, 1.02))
ax.grid(axis="y", visible=False)
save(fig, "fig4_dispatchability")

# Figure 5: field coverage; blank can mean not applicable or not reported.
completeness = pd.Series(field_n).sort_values()
fig, ax = plt.subplots(figsize=(7.0, 4.1))
ax.barh(completeness.index, completeness.values, color=SERIES[1], height=0.62)
for y, label in enumerate(completeness.index):
    value = int(completeness[label])
    ax.text(value + 5, y, f"{value} ({pct(value, len(entries)):.1f}%)", va="center", fontsize=7.5, color=TEXT)
ax.set_xlim(0, len(entries) * 1.2); ax.set_xlabel("Entries with a recorded value")
ax.set_title("Field coverage across all 632 entries")
ax.grid(axis="y", visible=False)
save(fig, "fig5_field_coverage")


# ================================================================= 2. Independent EIA-861 industrial DR context
eia = pd.read_csv(ROOT / "data" / "eia861_dr_panel.csv")
config = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
regions = config["regions"]
region_order = ["West", "Northeast/Mid-Atlantic", "Southeast", "Texas", "Midwest/Central"]
state_to_region = {state: region for region, states in regions.items() for state in states}
eia["region"] = eia.state.map(state_to_region)
nat = eia.groupby("data_year")[["enrolled_ind", "potential_mw_ind", "actual_mw_ind", "incentives_k_ind",
                                 "potential_mw_total", "actual_mw_total", "incentives_k_total"]].sum()
nat["ind_share_potential"] = nat.potential_mw_ind / nat.potential_mw_total
nat["usd_per_kw_potential_ind"] = nat.incentives_k_ind / nat.potential_mw_ind
nat["kw_per_customer_ind"] = 1000 * nat.potential_mw_ind / nat.enrolled_ind
nat["n_utilities_ind"] = eia[eia.potential_mw_ind > 0].groupby("data_year").utility_number.nunique()
key = eia.utility_number.astype(str) + "-" + eia.state
reporting = eia[eia.potential_mw_ind > 0].assign(k=key).groupby("k").data_year.nunique()
balanced_keys = set(reporting[reporting == eia.data_year.nunique()].index)
balanced = eia[key.isin(balanced_keys)].groupby("data_year")[
    ["potential_mw_ind", "actual_mw_ind"]].sum()
nat["potential_mw_ind_balanced"] = balanced.potential_mw_ind
nat.round(3).to_csv(TAB / "eia_national_industrial.csv")
years = nat.index.values


def forecast(series: pd.Series, horizon=6, holdout=3):
    """Compare linear trend, damped Holt and naive on a holdout; refit the winner."""
    values = series.astype(float)
    train, test = values.iloc[:-holdout], values.iloc[-holdout:]
    errors = {}
    linear = sm.OLS(train.values, sm.add_constant(train.index.values)).fit()
    errors["linear"] = float(np.mean(np.abs(linear.predict(sm.add_constant(test.index.values)) - test.values)))
    holt = ExponentialSmoothing(train.values, trend="add", damped_trend=True).fit()
    errors["holt_damped"] = float(np.mean(np.abs(holt.forecast(holdout) - test.values)))
    errors["naive"] = float(np.mean(np.abs(train.values[-1] - test.values)))
    best = min(errors, key=errors.get)
    future = np.arange(values.index.max() + 1, values.index.max() + 1 + horizon)
    if best == "linear":
        model = sm.OLS(values.values, sm.add_constant(values.index.values)).fit()
        predicted = model.get_prediction(sm.add_constant(future)).summary_frame(alpha=0.2)
        mean, lo, hi = predicted["mean"].values, predicted["obs_ci_lower"].values, predicted["obs_ci_upper"].values
    else:
        if best == "holt_damped":
            model = ExponentialSmoothing(values.values, trend="add", damped_trend=True).fit()
            mean = model.forecast(horizon)
        else:
            mean = np.repeat(values.values[-1], horizon)
        residual_sd = np.std(np.diff(values.values), ddof=1)
        band = 1.2816 * residual_sd * np.sqrt(np.arange(1, horizon + 1))
        lo, hi = mean - band, mean + band
    return {"mae": {k: round(v, 3) for k, v in errors.items()}, "best": best, "years": future.tolist(),
            "mean": np.round(mean, 3).tolist(), "lo80": np.round(lo, 3).tolist(), "hi80": np.round(hi, 3).tolist()}


future = {name: forecast(nat[name].loc[2014:]) for name in [
    "potential_mw_ind", "actual_mw_ind", "usd_per_kw_potential_ind", "kw_per_customer_ind", "potential_mw_ind_balanced"]}
trends = {}
for column in ["potential_mw_ind", "actual_mw_ind", "usd_per_kw_potential_ind", "kw_per_customer_ind",
               "ind_share_potential", "potential_mw_ind_balanced"]:
    values = nat[column].loc[2014:]
    tau, pvalue = stats.kendalltau(values.index, values.values)
    slope = stats.theilslopes(values.values, values.index)[0]
    trends[column] = {"kendall_tau": round(float(tau), 2), "p": round(float(pvalue), 3),
                      "theil_sen_slope_per_year": round(float(slope), 3),
                      "first": round(float(values.iloc[0]), 2), "last": round(float(values.iloc[-1]), 2)}

R["eia"] = {
    "years": [int(years.min()), int(years.max())], "trend_tests_2014_2024": trends, "forecasts": future,
    "ind_share_potential_2024": round(float(nat.ind_share_potential.loc[2024]), 3),
    "potential_mw_ind_2024": round(float(nat.potential_mw_ind.loc[2024]), 0),
    "actual_mw_ind_2024": round(float(nat.actual_mw_ind.loc[2024]), 0),
    "incentives_musd_ind_2014": round(float(nat.incentives_k_ind.loc[2014] / 1000), 0),
    "incentives_musd_ind_2024": round(float(nat.incentives_k_ind.loc[2024] / 1000), 0),
    "enrolled_ind_2014": int(nat.enrolled_ind.loc[2014]), "enrolled_ind_2024": int(nat.enrolled_ind.loc[2024]),
    "balanced_panel_utility_states": len(balanced_keys),
    "note_reporting": ("EIA-861 is a separate utility reporting panel and is not linked record-by-record to the "
                       "632-entry Rates & Programs Database. Reported industrial DR excludes much RTO/ISO-direct activity."),
    "sce_potential_mw_ind": {int(y): round(float(v), 0) for y, v in eia[
        eia.utility_name.str.contains("Southern California Edison")].groupby("data_year").potential_mw_ind.sum().items()},
    "note_2013": "2013 industrial enrollment is an outlier; trend tests and forecasts use 2014-2024.",
}

# Figure 6: EIA-861 national potential, actual savings, and contextual forecasts.
fig, ax = plt.subplots(figsize=(7.0, 3.2))
for i, (column, label) in enumerate([("potential_mw_ind", "Potential peak savings"), ("actual_mw_ind", "Actual peak savings")]):
    observed = nat[column] / 1000
    ax.plot(observed.index, observed.values, color=SERIES[i], marker="o", ms=4, label=label)
    fc = future[column]
    forecast_years = [observed.index.max()] + fc["years"]
    ax.plot(forecast_years, [observed.iloc[-1]] + [v / 1000 for v in fc["mean"]], color=SERIES[i], ls="--", lw=1.5)
    ax.fill_between(fc["years"], np.array(fc["lo80"]) / 1000, np.array(fc["hi80"]) / 1000,
                    color=SERIES[i], alpha=0.12, lw=0)
balanced_series = nat.potential_mw_ind_balanced / 1000
ax.plot(balanced_series.index, balanced_series.values, color=SERIES[2], marker="o", ms=4, label="Potential, balanced reporters")
fc = future["potential_mw_ind_balanced"]
ax.plot([balanced_series.index.max()] + fc["years"], [balanced_series.iloc[-1]] + [v / 1000 for v in fc["mean"]],
        color=SERIES[2], ls="--", lw=1.5)
ax.fill_between(fc["years"], np.array(fc["lo80"]) / 1000, np.array(fc["hi80"]) / 1000,
                color=SERIES[2], alpha=0.12, lw=0)
ax.axvline(2024.5, color="#bdbdbd", lw=0.8)
ax.set_ylim(0, 20); ax.set_xlim(2012.5, 2031.5); ax.set_ylabel("GW")
ax.set_xticks([2013, 2016, 2019, 2022, 2024, 2027, 2030])
ax.set_title("EIA-861 industrial demand response, 2013-2024, with separate statistical context to 2030")
ax.legend(fontsize=7.5, ncol=3, loc="lower right", bbox_to_anchor=(1.0, 1.02))
save(fig, "fig7_eia_industrial_mw_forecast")

# Figure 7: historical spending and potential per enrolled industrial customer.
fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.8))
for ax, column, label, formatter in [
    (axes[0], "usd_per_kw_potential_ind", "Incentive spend per kW of potential ($/kW-yr)", "${:.0f}"),
    (axes[1], "kw_per_customer_ind", "Potential kW per enrolled industrial customer", "{:.0f} kW"),
]:
    observed = nat[column].loc[2014:]
    fc = future[column]
    ax.plot(observed.index, observed.values, color=SERIES[0], marker="o", ms=4)
    ax.plot([observed.index.max()] + fc["years"], [observed.iloc[-1]] + fc["mean"], color=SERIES[0], ls="--", lw=1.5)
    ax.fill_between(fc["years"], fc["lo80"], fc["hi80"], color=SERIES[0], alpha=0.12, lw=0)
    ax.annotate(formatter.format(observed.iloc[0]), (observed.index[0], observed.iloc[0]),
                textcoords="offset points", xytext=(0, 7), fontsize=7.5, ha="center", color=TEXT)
    ax.annotate(formatter.format(observed.iloc[-1]), (observed.index[-1], observed.iloc[-1]),
                textcoords="offset points", xytext=(0, 7), fontsize=7.5, ha="center", color=TEXT)
    ax.set_title(label, fontsize=8.5); ax.set_ylim(0, None); ax.axvline(2024.5, color="#bdbdbd", lw=0.8)
    ax.set_xticks([2014, 2018, 2022, 2026, 2030])
save(fig, "fig8_eia_cost_and_size")

# Figure 8: regional EIA-861 industrial potential.
regional = eia.groupby(["data_year", "region"]).potential_mw_ind.sum().unstack().reindex(
    columns=region_order).loc[2014:] / 1000
regional.round(3).to_csv(TAB / "eia_regional_industrial_potential_gw.csv")
fig, ax = plt.subplots(figsize=(7.0, 3.0))
for i, region in enumerate(region_order):
    ax.plot(regional.index, regional[region], color=SERIES[i], marker="o", ms=3, label=region)
ax.set_xlim(2013.6, 2024.8); ax.set_ylim(0, None); ax.set_ylabel("GW")
ax.set_xticks([2014, 2016, 2018, 2020, 2022, 2024])
ax.set_title("EIA-861 industrial demand response potential by region")
ax.legend(fontsize=7.5, ncol=3, loc="lower right", bbox_to_anchor=(1.0, 1.02))
save(fig, "fig9_eia_regional")
R["eia"]["regional_2014_2024_gw"] = {
    region: [round(float(regional[region].iloc[0]), 2), round(float(regional[region].iloc[-1]), 2)]
    for region in region_order
}

(ROOT / "analysis" / "results.json").write_text(json.dumps(R, indent=2, default=lambda value: value.item() if hasattr(value, "item") else str(value)))
print(json.dumps({"dataset": R["dataset"], "eia_years": R["eia"]["years"]}, indent=2))
