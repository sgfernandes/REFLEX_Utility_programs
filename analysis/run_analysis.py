"""Descriptive statistics, machine learning and forecasting for the REFLEX program dataset.

Inputs : data/programs.csv, data/eia861_dr_panel.csv  (built by the pipeline)
Outputs: analysis/results.json, analysis/figures/*.png, analysis/tables/*.csv

Run from the repository root:  python3 analysis/run_analysis.py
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
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing
import statsmodels.api as sm

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "analysis" / "figures"
TAB = ROOT / "analysis" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
RNG = 42

# ---------------------------------------------------------------- palette (reference instance, light mode)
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
    return round(100 * n / d) if d else 0


# ================================================================= 1. program dataset - descriptive
progs = pd.read_csv(ROOT / "data" / "programs.csv")
coded = progs[progs.coding_status.isin(["coded", "verified"])]
ind = coded[coded.industrial_relevant == 1].copy()
# multi-state programs appear once per state: collapse to unique programs on PA + name
ind_u = ind.drop_duplicates("program_key").copy()
R["dataset"] = {
    "records_total": int(len(progs)), "records_coded": int(len(coded)),
    "records_to_code": int((progs.coding_status == "to_code").sum()),
    "industrial_records": int(len(ind)), "industrial_unique_programs": int(len(ind_u)),
    "industrial_pas": int(ind_u.pa_name.nunique()), "industrial_states": int(ind.state.nunique()),
    "industrial_queue": int(((progs.coding_status == "to_code") & (progs.industrial_relevant == 1)).sum()),
    "excluded": int((progs.coding_status == "excluded").sum()),
    "industrial_unique_by_source": {k: int(v) for k, v in ind_u.record_source.str.startswith("LBNL").map(
        {True: "LBNL", False: "REFLEX-added"}).value_counts().items()},
    "industrial_unique_by_region": {k: int(v) for k, v in ind_u.region.value_counts().items()},
    "industrial_unique_by_type": {k: int(v) for k, v in ind_u.program_type.value_counts().items()},
    "technology_not_required": int((pd.to_numeric(ind_u.technology_required, errors="coerce") == 0).sum()),
}
N = len(ind_u)

# Figure 1: program type by region (records, so multi-state programs count per region served)
order_types = ["Automated C&I", "Large C&I DR", "Interruptible/Curtailment", "Battery storage", "Agriculture",
               "Standby generator", "Thermal storage", "Aggregator"]
regions = ["West", "Northeast/Mid-Atlantic", "Southeast", "Texas", "Midwest/Central"]
ct = pd.crosstab(ind.region, ind.program_type).reindex(index=regions, columns=order_types, fill_value=0)
queue = progs[(progs.coding_status == "to_code") & (progs.industrial_relevant == 1)].region.value_counts().reindex(regions, fill_value=0)
ct.to_csv(TAB / "type_by_region.csv")
fig, ax = plt.subplots(figsize=(7.2, 3.2))
left = np.zeros(len(regions))
for i, t in enumerate(order_types):
    ax.barh(regions, ct[t], left=left, color=SERIES[i], height=0.6, label=t, edgecolor="white", linewidth=1.5)
    left += ct[t].values
if queue.sum():
    ax.barh(regions, queue, left=left, color="white", edgecolor=TEXT2, hatch="////", height=0.6, linewidth=0.8,
            label="Identified, awaiting coding")
for y, (c, q) in enumerate(zip(left, queue)):
    ax.text(c + q + 0.6, y, f"{int(c)} coded" + (f" + {int(q)} queued" if queue.sum() else ""), va="center", color=TEXT, fontsize=8)
ax.invert_yaxis(); ax.set_xlim(0, max(left + queue) * 1.45); ax.grid(axis="y", visible=False)
ax.set_xlabel("Program records (program x state)")
ax.set_title("Industrial-relevant C&I programs by region and type")
ax.legend(ncol=3, fontsize=7.5, loc="lower right", bbox_to_anchor=(1.0, 1.08))
save(fig, "fig1_type_by_region")

# Figure 2: notification tier
tiers = ["None / real-time", "Under 1 hour", "1-4 hours", "Day-ahead", "Not specified"]
nt = ind_u.notice_tier.value_counts().reindex(tiers, fill_value=0)
R["notice_tiers"] = {k: int(v) for k, v in nt.items()}
fig, ax = plt.subplots(figsize=(6.6, 2.7))
cols = [SEQ[6], SEQ[5], SEQ[4], SEQ[3], "#cfcfcf"]
ax.bar([t.replace(" / ", " /\n") for t in tiers], nt.values, color=cols, width=0.62)
for i, v in enumerate(nt.values):
    ax.text(i, v + 0.3, f"{v} ({pct(v, N)}%)", ha="center", color=TEXT, fontsize=8)
ax.set_ylabel("Unique programs"); ax.grid(axis="x", visible=False)
ax.set_title(f"Shortest advance notice allowed (N={N} unique programs)")
save(fig, "fig2_notice_tiers")

# Figure 3: incentive components + other characteristics
feat = {
    "Performance payment": ind_u.has_performance, "Capacity / reservation payment": ind_u.has_capacity,
    "Upfront / enablement payment": ind_u.has_upfront, "Dispatched in grid emergencies": ind_u.grid_emergency,
    "Requires a specific rate/tariff": ind_u.rate_or_tariff_dependency, "Customer may opt out of events": ind_u.has_opt_out,
    "Summer-only event season": (ind_u.event_season == "Summer only").astype(int),
    "Ancillary / frequency services": ind_u.grid_frequency,
}
fs = pd.Series({k: int(np.nansum(v)) for k, v in feat.items()}).sort_values()
R["characteristics"] = {k: int(v) for k, v in fs.items()}
fig, ax = plt.subplots(figsize=(6.6, 3.0))
ax.barh(fs.index, fs.values, color=SERIES[0], height=0.6)
for y, v in enumerate(fs.values):
    ax.text(v + 0.4, y, f"{pct(v, N)}%", va="center", color=TEXT, fontsize=8)
ax.set_xlim(0, N); ax.grid(axis="y", visible=False); ax.set_xlabel("Unique programs")
ax.set_title(f"Design characteristics of industrial-relevant programs (N={N})")
save(fig, "fig3_characteristics")

# REFLEX industrial fields (coded from program pages / tariffs for the industrial sample)
def _counts(col, split=False):
    v = ind_u[col].dropna().astype(str).str.strip()
    v = v[v != ""]
    if split:
        v = v.str.split("; ").explode()
    return {"n": int(ind_u[col].notna().sum()), "counts": {k: int(c) for k, c in v.value_counts().items()}}


msz = pd.to_numeric(ind_u.min_size_kw, errors="coerce")
term = pd.to_numeric(ind_u.contract_term_months, errors="coerce")
wl = ind_u.wholesale_linkage.dropna().astype(str)
R["reflex_fields"] = {
    "participation_pathway": _counts("participation_pathway"),
    "penalty_type": _counts("penalty_type", split=True),
    "program_status": _counts("program_status"),
    "min_size_kw": {"n": int(msz.notna().sum()), "median": None if msz.isna().all() else float(msz.median()),
                    "share_le_100kw": pct(int((msz <= 100).sum()), int(msz.notna().sum()))},
    "contract_term_months": {"n": int(term.notna().sum()), "median": None if term.isna().all() else float(term.median())},
    "wholesale_linkage": {"n": int(len(wl)), "linked": int((~wl.str.lower().str.startswith("none")).sum())},
    "baseline_n": int(ind_u.baseline_method.notna().sum()),
}

# Event design summary
eh = pd.to_numeric(ind_u.event_hours_max, errors="coerce")
ec = pd.to_numeric(ind_u.event_count_max, errors="coerce")
R["events"] = {
    "event_hours_n": int(eh.notna().sum()), "event_hours_median": float(eh.median()),
    "event_hours_3to4_share": pct(int(eh.between(3, 4).sum()), int(eh.notna().sum())),
    "event_count_n": int(ec.notna().sum()), "event_count_median": float(ec.median()),
    "event_count_min": float(ec.min()), "event_count_max": float(ec.max()),
}

# ================================================================= 2. price of speed (capacity $/kW-yr vs notice)
cap = ind_u[["pa_name", "prog_name", "notice_minutes_min", "capacity_usd_per_kw_yr", "perf_usd_per_kw_yr"]].copy()
cap["usd_kw_yr"] = cap.capacity_usd_per_kw_yr.fillna(cap.perf_usd_per_kw_yr)
cap = cap.dropna(subset=["notice_minutes_min", "usd_kw_yr"])
cap = cap[cap.usd_kw_yr > 0]
rho, pval = stats.spearmanr(cap.notice_minutes_min, cap.usd_kw_yr)
X = sm.add_constant(np.log1p(cap.notice_minutes_min))
ols = sm.OLS(np.log(cap.usd_kw_yr), X).fit(cov_type="HC1")
R["price_of_speed"] = {
    "n": int(len(cap)), "spearman_rho": round(float(rho), 2), "spearman_p": round(float(pval), 3),
    "log_log_slope": round(float(ols.params.iloc[1]), 3), "log_log_slope_p": round(float(ols.pvalues.iloc[1]), 3),
    "median_usd_kw_yr_under_1hr": float(cap[cap.notice_minutes_min < 60].usd_kw_yr.median()),
    "median_usd_kw_yr_1hr_plus": float(cap[cap.notice_minutes_min >= 60].usd_kw_yr.median()),
}
cap.to_csv(TAB / "price_of_speed.csv", index=False)
fig, ax = plt.subplots(figsize=(6.2, 3.0))
ax.scatter(cap.notice_minutes_min + 1, cap.usd_kw_yr, s=42, color=SERIES[0], edgecolor="white", linewidth=1.5, zorder=3)
xs = np.linspace(0, np.log1p(1440), 50)
ax.plot(np.expm1(xs) + 1, np.exp(ols.params.iloc[0] + ols.params.iloc[1] * xs), color=TEXT2, lw=1.2, ls="--", zorder=2)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks([1, 11, 61, 241, 1441]); ax.set_xticklabels(["None", "10 min", "1 hr", "4 hr", "Day-ahead"])
ax.set_ylabel("Payment ($/kW-yr, log)"); ax.set_xlabel("Shortest advance notice (log)")
ax.set_title(f"Faster response is paid more? (n={len(cap)}, Spearman ρ={rho:.2f}, p={pval:.2f})")
save(fig, "fig4_price_of_speed")

# ================================================================= 3. machine learning
FEATS = ["event_hours_max", "event_count_max", "notice_minutes_min", "grid_emergency", "grid_frequency",
         "rate_or_tariff_dependency", "has_opt_out", "pilot", "has_upfront", "has_capacity", "has_performance",
         "incentive_free_device", "season_summer_only", "season_all_year", "season_winter"]
LABELS = {
    "event_hours_max": "Max event duration", "event_count_max": "Max events per year",
    "notice_minutes_min": "Shortest notice (min)", "grid_emergency": "Grid-emergency dispatch",
    "grid_frequency": "Frequency services", "rate_or_tariff_dependency": "Requires specific rate",
    "has_opt_out": "Event opt-out allowed", "pilot": "Pilot", "has_upfront": "Upfront incentive",
    "has_capacity": "Capacity/retention incentive", "has_performance": "Performance incentive",
    "incentive_free_device": "Free device", "season_summer_only": "Summer-only season",
    "season_all_year": "All-year season", "season_winter": "Includes winter",
}


def design_matrix(df):
    X = pd.DataFrame(index=df.index)
    for c in FEATS:
        if c.startswith("season_"):
            continue
        X[c] = pd.to_numeric(df[c], errors="coerce")
    X["season_summer_only"] = (df.event_season == "Summer only").astype(float)
    X["season_all_year"] = (df.event_season == "All year").astype(float)
    X["season_winter"] = df.event_season.isin(["Winter only", "Summer and winter"]).astype(float)
    X["notice_minutes_min"] = np.log1p(X.notice_minutes_min)
    X["event_count_max"] = np.log1p(X.event_count_max)
    return X[FEATS]


# 3a. supervised: what distinguishes C&I program design from residential? (all coded LBNL records)
lb = coded[coded.record_source.str.startswith("LBNL") & coded.customer_class.notna()].copy()
Xs = design_matrix(lb)
y = (lb.customer_class == "Commercial and/or Industrial").astype(int).values
cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=RNG)
rf = make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                   RandomForestClassifier(n_estimators=500, min_samples_leaf=3, random_state=RNG, class_weight="balanced"))
lr = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                   LogisticRegression(max_iter=2000, C=0.5, class_weight="balanced"))
auc_rf = cross_val_score(rf, Xs, y, cv=cv, scoring="roc_auc")
auc_lr = cross_val_score(lr, Xs, y, cv=cv, scoring="roc_auc")
rf.fit(Xs, y)
pi = permutation_importance(rf, Xs, y, scoring="roc_auc", n_repeats=30, random_state=RNG)
imp = pd.Series(pi.importances_mean, index=FEATS).sort_values(ascending=False)
lr.fit(Xs, y)
coef = pd.Series(lr[-1].coef_[0][:len(FEATS)], index=FEATS)
R["classifier"] = {
    "n": int(len(lb)), "n_ci": int(y.sum()), "auc_rf_mean": round(float(auc_rf.mean()), 3),
    "auc_rf_sd": round(float(auc_rf.std()), 3), "auc_lr_mean": round(float(auc_lr.mean()), 3),
    "auc_lr_sd": round(float(auc_lr.std()), 3),
    "top_features": [{"feature": LABELS[k], "perm_importance": round(float(v), 3),
                      "direction_ci": "+" if coef[k] > 0 else "-"} for k, v in imp.head(6).items()],
}
pd.DataFrame({"perm_importance": imp, "logit_coef_std": coef.reindex(imp.index)}).to_csv(TAB / "classifier_importance.csv")
top = imp.head(8)[::-1]
fig, ax = plt.subplots(figsize=(6.4, 3.0))
ax.barh([LABELS[k] for k in top.index], top.values, color=SERIES[0], height=0.6)
for yv, (k, v) in enumerate(top.items()):
    cont = k in ("event_hours_max", "event_count_max", "notice_minutes_min")
    word = ("higher in" if cont else "more common in") + (" C&I" if coef[k] > 0 else " residential")
    ax.text(v + 0.002, yv, word, va="center", color=TEXT2, fontsize=7.5)
ax.set_xlim(0, top.max() * 1.9); ax.grid(axis="y", visible=False)
ax.set_xlabel("Permutation importance (drop in ROC AUC)")
ax.set_title(f"What distinguishes C&I from residential program design (RF AUC={auc_rf.mean():.2f})")
save(fig, "fig5_classifier_importance")

# 3b. unsupervised: data-driven archetypes among industrial-relevant programs
Xc = design_matrix(ind_u)
Xc_imp = SimpleImputer(strategy="median", add_indicator=True).fit_transform(Xc)
Xc_std = StandardScaler().fit_transform(Xc_imp)
sil, min_size = {}, {}
for k in range(2, 8):
    km = KMeans(n_clusters=k, n_init=50, random_state=RNG).fit(Xc_std)
    sil[k] = silhouette_score(Xc_std, km.labels_)
    min_size[k] = int(np.bincount(km.labels_).min())
# interpretable archetypes: 3-6 clusters, each with >= 3 programs; best silhouette among those
eligible = {k: v for k, v in sil.items() if 3 <= k <= 6 and min_size[k] >= 3}
k_best = max(eligible, key=eligible.get) if eligible else 3
km = KMeans(n_clusters=k_best, n_init=50, random_state=RNG).fit(Xc_std)
ind_u["cluster"] = km.labels_
# stability: ARI across bootstrap resamples refit vs full solution
aris = []
rs = np.random.RandomState(RNG)
for _ in range(100):
    idx = rs.choice(len(Xc_std), len(Xc_std), replace=True)
    kb = KMeans(n_clusters=k_best, n_init=10, random_state=rs.randint(1e6)).fit(Xc_std[idx])
    aris.append(adjusted_rand_score(km.labels_, kb.predict(Xc_std)))
prof = Xc.copy()
prof["notice_minutes_min"] = np.expm1(prof.notice_minutes_min)
prof["event_count_max"] = np.expm1(prof.event_count_max)
prof["cluster"] = km.labels_
profile = prof.groupby("cluster").mean().T
sizes = ind_u.cluster.value_counts().sort_index()
types = pd.crosstab(ind_u.cluster, ind_u.program_type)
examples = ind_u.groupby("cluster").apply(lambda g: "; ".join((g.pa_name.str.split().str[:2].str.join(" ") + ": " + g.prog_name.str[:38]).head(3)))
R["clusters"] = {
    "k": int(k_best), "silhouette": {int(k): round(float(v), 3) for k, v in sil.items()},
    "min_cluster_size": {int(k): v for k, v in min_size.items()},
    "bootstrap_ari_median": round(float(np.median(aris)), 2),
    "ari_vs_program_type": round(float(adjusted_rand_score(ind_u.program_type, km.labels_)), 2),
    "sizes": {int(k): int(v) for k, v in sizes.items()},
    "dominant_type": {int(c): types.loc[c].idxmax() for c in types.index},
    "examples": {int(k): v for k, v in examples.items()},
    "profile": {int(c): {LABELS[f]: (None if pd.isna(profile.loc[f, c]) else round(float(profile.loc[f, c]), 2)) for f in FEATS} for c in profile.columns},
}
profile.to_csv(TAB / "cluster_profiles.csv")
ind_u[["pa_name", "prog_name", "state", "program_type", "cluster"]].to_csv(TAB / "cluster_membership.csv", index=False)
# heatmap of binary-feature prevalence by cluster (sequential, one hue)
bin_feats = [f for f in FEATS if f not in ("event_hours_max", "event_count_max", "notice_minutes_min")]
hm = profile.loc[bin_feats]
fig, ax = plt.subplots(figsize=(1.2 + 0.9 * k_best, 4.0))
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("seq", ["#f7f7f7"] + SEQ)
im = ax.imshow(hm.values.astype(float), cmap=cmap, vmin=0, vmax=1, aspect="auto")
ax.set_yticks(range(len(bin_feats))); ax.set_yticklabels([LABELS[f] for f in bin_feats], fontsize=7.5)
ax.set_xticks(range(k_best)); ax.set_xticklabels([f"C{c+1}\n(n={sizes[c]})" for c in range(k_best)], fontsize=7.5)
for i in range(hm.shape[0]):
    for j in range(hm.shape[1]):
        v = hm.values[i, j]
        if pd.notna(v):
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=6.5, color="white" if v > 0.55 else TEXT)
        else:
            ax.text(j, i, "n/a", ha="center", va="center", fontsize=6, color=TEXT2)
ax.grid(False)
ax.set_title(f"k-means archetypes (k={k_best}): share of programs with feature", fontsize=9)
save(fig, "fig6_cluster_heatmap")

# ================================================================= 4. EIA-861 trends and forecasts
eia = pd.read_csv(ROOT / "data" / "eia861_dr_panel.csv")
REG = json.loads(json.dumps({r: s for r, s in __import__("yaml").safe_load((ROOT / "pipeline" / "config.yaml").read_text())["regions"].items()}))
st2reg = {s: r for r, ss in REG.items() for s in ss}
eia["region"] = eia.state.map(st2reg)
nat = eia.groupby("data_year")[["enrolled_ind", "potential_mw_ind", "actual_mw_ind", "incentives_k_ind",
                                 "potential_mw_total", "actual_mw_total", "incentives_k_total"]].sum()
nat["ind_share_potential"] = nat.potential_mw_ind / nat.potential_mw_total
nat["usd_per_kw_potential_ind"] = nat.incentives_k_ind / nat.potential_mw_ind  # $k/MW == $/kW
nat["kw_per_customer_ind"] = 1000 * nat.potential_mw_ind / nat.enrolled_ind
nat["n_utilities_ind"] = eia[eia.potential_mw_ind > 0].groupby("data_year").utility_number.nunique()
# balanced panel: utility-states reporting industrial potential MW every year
key = eia.utility_number.astype(str) + "-" + eia.state
rep = eia[eia.potential_mw_ind > 0].assign(k=key).groupby("k").data_year.nunique()
bal_keys = set(rep[rep == eia.data_year.nunique()].index)
bal = eia[key.isin(bal_keys)].groupby("data_year")[["potential_mw_ind", "actual_mw_ind"]].sum()
nat["potential_mw_ind_balanced"] = bal.potential_mw_ind
nat.round(3).to_csv(TAB / "eia_national_industrial.csv")
years = nat.index.values


def forecast(series: pd.Series, horizon=6, holdout=3):
    """Compare linear trend vs damped Holt on the last `holdout` years; refit best on all data."""
    s = series.astype(float)
    train, test = s.iloc[:-holdout], s.iloc[-holdout:]
    out = {}
    lt = sm.OLS(train.values, sm.add_constant(train.index.values)).fit()
    out["linear"] = float(np.mean(np.abs(lt.predict(sm.add_constant(test.index.values)) - test.values)))
    hw = ExponentialSmoothing(train.values, trend="add", damped_trend=True).fit()
    out["holt_damped"] = float(np.mean(np.abs(hw.forecast(holdout) - test.values)))
    out["naive"] = float(np.mean(np.abs(train.values[-1] - test.values)))
    best = min(out, key=out.get)
    fut = np.arange(s.index.max() + 1, s.index.max() + 1 + horizon)
    if best == "linear":
        m = sm.OLS(s.values, sm.add_constant(s.index.values)).fit()
        pr = m.get_prediction(sm.add_constant(fut)).summary_frame(alpha=0.2)
        mean, lo, hi = pr["mean"].values, pr["obs_ci_lower"].values, pr["obs_ci_upper"].values
    else:
        if best == "holt_damped":
            m = ExponentialSmoothing(s.values, trend="add", damped_trend=True).fit()
            mean = m.forecast(horizon)
        else:
            mean = np.repeat(s.values[-1], horizon)
        resid_sd = np.std(np.diff(s.values), ddof=1)  # random-walk style widening band (80%)
        band = 1.2816 * resid_sd * np.sqrt(np.arange(1, horizon + 1))
        lo, hi = mean - band, mean + band
    return {"mae": {k: round(v, 3) for k, v in out.items()}, "best": best, "years": fut.tolist(),
            "mean": np.round(mean, 3).tolist(), "lo80": np.round(lo, 3).tolist(), "hi80": np.round(hi, 3).tolist()}


fc = {
    "potential_mw_ind": forecast(nat.potential_mw_ind.loc[2014:]),
    "actual_mw_ind": forecast(nat.actual_mw_ind.loc[2014:]),
    "usd_per_kw_potential_ind": forecast(nat.usd_per_kw_potential_ind.loc[2014:]),
    "kw_per_customer_ind": forecast(nat.kw_per_customer_ind.loc[2014:]),
    "potential_mw_ind_balanced": forecast(nat.potential_mw_ind_balanced.loc[2014:]),
}
tr = {}
for c in ["potential_mw_ind", "actual_mw_ind", "usd_per_kw_potential_ind", "kw_per_customer_ind", "ind_share_potential", "potential_mw_ind_balanced"]:
    s = nat[c].loc[2014:]
    tau, p = stats.kendalltau(s.index, s.values)
    slope = stats.theilslopes(s.values, s.index)[0]
    tr[c] = {"kendall_tau": round(float(tau), 2), "p": round(float(p), 3), "theil_sen_slope_per_yr": round(float(slope), 3),
             "first": round(float(s.iloc[0]), 2), "last": round(float(s.iloc[-1]), 2)}
R["eia"] = {
    "years": [int(years.min()), int(years.max())], "trend_tests_2014_2024": tr, "forecasts": fc,
    "ind_share_potential_2024": round(float(nat.ind_share_potential.loc[2024]), 3),
    "potential_mw_ind_2024": round(float(nat.potential_mw_ind.loc[2024]), 0),
    "actual_mw_ind_2024": round(float(nat.actual_mw_ind.loc[2024]), 0),
    "incentives_musd_ind_2014": round(float(nat.incentives_k_ind.loc[2014] / 1000), 0),
    "incentives_musd_ind_2024": round(float(nat.incentives_k_ind.loc[2024] / 1000), 0),
    "enrolled_ind_2014": int(nat.enrolled_ind.loc[2014]), "enrolled_ind_2024": int(nat.enrolled_ind.loc[2024]),
    "n_utilities_ind_2014": int(nat.n_utilities_ind.loc[2014]), "n_utilities_ind_2024": int(nat.n_utilities_ind.loc[2024]),
    "balanced_panel_utility_states": len(bal_keys),
    "note_reporting": ("West decline is a reporting artifact: Southern California Edison reported 3,051 MW industrial "
                       "potential in 2014 vs 166 MW in 2016; PG&E does not report after 2016. Restructured-market "
                       "industrial DR enrolled via RTO/ISO curtailment service providers is largely absent from "
                       "utility EIA-861 reporting (e.g., Northeast/PJM). Balanced panel is the preferred trend signal."),
    "sce_potential_mw_ind": {int(y): round(float(v), 0) for y, v in eia[eia.utility_name.str.contains("Southern California Edison")].groupby("data_year").potential_mw_ind.sum().items()},
    "note_2013": "2013 industrial enrollment (155,893) is an outlier vs. 2014 (57,129); trend tests and forecasts use 2014-2024.",
}

# Figure 7: industrial potential & actual peak savings + forecast (same unit -> one axis)
fig, ax = plt.subplots(figsize=(7.0, 3.2))
for i, (c, lab) in enumerate([("potential_mw_ind", "Potential peak savings"), ("actual_mw_ind", "Actual peak savings")]):
    s = nat[c] / 1000
    ax.plot(s.index, s.values, color=SERIES[i], marker="o", ms=4)
    f = fc[c]
    fy = [s.index.max()] + f["years"]
    ax.plot(fy, [s.iloc[-1]] + [v / 1000 for v in f["mean"]], color=SERIES[i], ls="--", lw=1.5)
    ax.fill_between(f["years"], np.array(f["lo80"]) / 1000, np.array(f["hi80"]) / 1000, color=SERIES[i], alpha=0.12, lw=0)
    ax.text(fy[-1] + 0.2, f["mean"][-1] / 1000, f"{lab}\n({f['best'].replace('_', ' ')})", va="center", fontsize=7.5, color=TEXT)
sb = nat.potential_mw_ind_balanced / 1000
ax.plot(sb.index, sb.values, color=SERIES[2], marker="o", ms=4)
fb = fc["potential_mw_ind_balanced"]
ax.plot([sb.index.max()] + fb["years"], [sb.iloc[-1]] + [v / 1000 for v in fb["mean"]], color=SERIES[2], ls="--", lw=1.5)
ax.fill_between(fb["years"], np.array(fb["lo80"]) / 1000, np.array(fb["hi80"]) / 1000, color=SERIES[2], alpha=0.12, lw=0)
ax.text(fb["years"][-1] + 0.2, fb["mean"][-1] / 1000, f"Potential, balanced panel\n({len(bal_keys)} utility-states)", va="center", fontsize=7.5, color=TEXT)
ax.annotate("SCE reporting change", xy=(2015.5, 16.0), xytext=(2016.3, 18.6), fontsize=7, color=TEXT2,
            arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.6))
ax.axvline(2024.5, color="#bdbdbd", lw=0.8)
ax.text(2024.7, 19.6, "Forecast (80% band)", fontsize=7.5, color=TEXT2, va="top")
ax.set_ylim(0, 20); ax.set_xlim(2012.5, 2034.5); ax.set_ylabel("GW")
ax.set_xticks([2013, 2016, 2019, 2022, 2024, 2027, 2030])
ax.set_title("U.S. industrial demand response peak savings (EIA-861), 2013-2024, with forecast to 2030")
save(fig, "fig7_eia_industrial_mw_forecast")

# Figure 8: incentive $/kW of potential + kW per enrolled customer (different units -> small multiples)
fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.8))
for ax, c, lab, fmt in [(axes[0], "usd_per_kw_potential_ind", "Incentive spend per kW of potential ($/kW-yr)", "${:.0f}"),
                        (axes[1], "kw_per_customer_ind", "Potential kW per enrolled industrial customer", "{:.0f} kW")]:
    s = nat[c].loc[2014:]
    ax.plot(s.index, s.values, color=SERIES[0], marker="o", ms=4)
    f = fc[c]
    ax.plot([s.index.max()] + f["years"], [s.iloc[-1]] + f["mean"], color=SERIES[0], ls="--", lw=1.5)
    ax.fill_between(f["years"], f["lo80"], f["hi80"], color=SERIES[0], alpha=0.12, lw=0)
    ax.annotate(fmt.format(s.iloc[0]), (s.index[0], s.iloc[0]), textcoords="offset points", xytext=(0, 7), fontsize=7.5, ha="center", color=TEXT)
    ax.annotate(fmt.format(s.iloc[-1]), (s.index[-1], s.iloc[-1]), textcoords="offset points", xytext=(0, 7), fontsize=7.5, ha="center", color=TEXT)
    ax.set_title(lab, fontsize=8.5); ax.set_ylim(0, None); ax.axvline(2024.5, color="#bdbdbd", lw=0.8)
    ax.set_xticks([2014, 2018, 2022, 2026, 2030])
save(fig, "fig8_eia_cost_and_size")

# Figure 9: regional industrial potential MW (lines, direct labels at ends)
reg = eia.groupby(["data_year", "region"]).potential_mw_ind.sum().unstack().reindex(columns=regions).loc[2014:] / 1000
reg.round(3).to_csv(TAB / "eia_regional_industrial_potential_gw.csv")
fig, ax = plt.subplots(figsize=(7.0, 3.0))
ends = reg.iloc[-1].sort_values()
ypos, last = {}, -1
for r_ in ends.index:  # nudge labels apart
    yv = max(ends[r_], last + 0.45); ypos[r_] = yv; last = yv
for i, r_ in enumerate(regions):
    ax.plot(reg.index, reg[r_], color=SERIES[i], marker="o", ms=3)
    ax.text(reg.index.max() + 0.25, ypos[r_], f"{r_} ({reg[r_].iloc[-1]:.1f})", va="center", fontsize=7.5, color=TEXT)
ax.set_xlim(2013.6, 2027.8); ax.set_ylim(0, None); ax.set_ylabel("GW")
ax.set_xticks([2014, 2016, 2018, 2020, 2022, 2024])
ax.annotate("SCE / PG&E reporting change", xy=(2016, reg.loc[2016, "West"]), xytext=(2016.6, 3.3), fontsize=7, color=TEXT2,
            arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.6))
ax.set_title("Industrial DR potential peak savings by region (EIA-861)")
save(fig, "fig9_eia_regional")
R["eia"]["regional_2014_2024_gw"] = {r_: [round(float(reg[r_].iloc[0]), 2), round(float(reg[r_].iloc[-1]), 2)] for r_ in regions}

(ROOT / "analysis" / "results.json").write_text(json.dumps(R, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
print(json.dumps(R, indent=1, default=str)[:6000])
