"""Báo cáo thí nghiệm vận tốc phụ thuộc giờ trên case29 (tdsp_g200, tdsp_g1000 và bản đối chứng vận tốc hằng).

    python -m scripts.tv4_time_speed_report            # in các bảng markdown, lưu results/tdsp_report.md và hình

Các thí nghiệm (mỗi cái chạy bằng scripts.final_runs, cấu hình baseline và IDP, case29-29):
    tdsp_g200 / tdsp_g1000           : speed_model.type = time_dependent
    tdsp_const_g200 / tdsp_const_g1000: vận tốc hằng 40 km/h, cùng seed (để so tương quan f1-f2)
HV/IGD chuẩn hoá trong CHÍNH từng thí nghiệm, không so được giữa các thí nghiệm.
"""
from __future__ import annotations
import copy
import pickle
import numpy as np
import pandas as pd
from scipy.stats import ranksums, wilcoxon
from src.decoder import evaluate_routes_detail, split
from src.improvements.dp_split import objective_scales, split_dp
from src.instance import load_config, load_instance
from src.runner import analyze, results_root
from src.speed import travel

NAME, N = "case29", 29
INST = f"{NAME}-{N}"
CONFIGS = ["baseline", "IDP"]
PAIRS = {"g200": ("tdsp_g200", "tdsp_const_g200"), "g1000": ("tdsp_g1000", "tdsp_const_g1000")}
SLOW = 30.0                      # km/h: "chậm" = v < 30 (sau 7:00 và trước 19:45 gần như mọi ô đều < 30)
SLOW2 = 25.0                     # ngưỡng chặt hơn: chỉ các ô giờ cao điểm
HOUR_BANDS = [(6, 8), (8, 10), (10, 12), (12, 14), (14, 16), (16, 24)]

def td_cfg() -> dict:
    cfg = copy.deepcopy(load_config())
    cfg["speed_model"]["type"] = "time_dependent"
    return cfg

def load_run(exp: str, config: str, seed: int) -> dict:
    with open(results_root(load_config()) / exp / INST / config / f"seed_{seed:02d}.pkl", "rb") as f:
        return pickle.load(f)

def routes_of(res: dict, i: int, inst, scales) -> list[list[int]]:
    """Dựng lại bộ tuyến của cá thể i: hàng W NaN = split baseline, còn lại = DP với trọng số đó."""
    perm, w = res["pop"][i], None if res["W"] is None else res["W"][i]
    return split(perm, inst) if w is None or np.isnan(w).all() else split_dp(perm, inst, w, scales)

def drive(routes, inst) -> dict:
    """Đi từng tuyến bằng travel(): các đoạn (từ, đến, v, km), khí thải, giờ đến từng khách, giờ về kho."""
    pieces, kg, arrivals, ends, starts = [], 0.0, [], [], []
    for r in routes:
        t, prev = inst.depart_time, 0
        starts.append(t)
        for c in list(r) + [0]:
            arrive, e, segs = travel(prev, c, t, inst)
            pieces += segs
            kg += e
            if c:
                arrivals.append(arrive)
                t = max(arrive, inst.tw_expected[c, 0]) + inst.service_time[c]
            else:
                ends.append(arrive)
            prev = c
    return {"pieces": pieces, "kg": kg, "arrivals": arrivals, "ends": ends, "starts": starts,
            "spans": [(s, e) for s, e in zip(starts, ends)]}

def peak_stats(res: dict, i: int, inst, scales) -> dict:
    routes = routes_of(res, i, inst, scales)
    d = drive(routes, inst)
    check = evaluate_routes_detail(routes, inst)
    assert abs(check["f2"] - res["F"][i, 1]) < 1e-6 * max(1.0, res["F"][i, 1]), "dựng lại tuyến không khớp F đã lưu"
    km = np.array([p[3] for p in d["pieces"]])
    v = np.array([p[2] for p in d["pieces"]])
    mid_h = np.array([(p[0] + p[1]) / 2 / 60 for p in d["pieces"]]) % 24
    row = {"km": km.sum(), "share_slow": km[v < SLOW].sum() / km.sum(), "share_slow25": km[v < SLOW2].sum() / km.sum(), "v_mean": km.sum() / np.sum(km / v),
           "g_per_km": 1000 * d["kg"] / km.sum(), "n_routes": len(routes),
           "end_mean_h": np.mean(d["ends"]) / 60, "end_max_h": np.max(d["ends"]) / 60,
           "arr_mean_h": np.mean(d["arrivals"]) / 60, "arr_med_h": np.median(d["arrivals"]) / 60}
    for lo, hi in HOUR_BANDS:
        row[f"km_{lo}_{hi}"] = km[(mid_h >= lo) & (mid_h < hi)].sum() / km.sum()
    return row

def choose(res: dict, which: str) -> int:
    front = res["front"]
    col = 0 if which == "f1" else 1
    return int(front[np.argmin(res["F"][front, col])])

def md(df: pd.DataFrame, fmt="{:.4f}") -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    body = "\n".join("| " + " | ".join(fmt.format(x) if isinstance(x, float) else str(x) for x in row) + " |"
                     for row in df.itertuples(index=False))
    return head + body

def section_metrics(cfg) -> str:
    out = []
    for tag, (td, _) in PAIRS.items():
        per = analyze(td, INST, cfg)["per_run"]
        rows = []
        for c in CONFIGS:
            r = per[per.config == c]
            rows.append([c, len(r), f"{r.HV.mean():.4f} ± {r.HV.std(ddof=1):.4f}", f"{r.IGD.mean():.4f} ± {r.IGD.std(ddof=1):.4f}",
                         f"{r.n_points.mean():.1f} ± {r.n_points.std(ddof=1):.1f}", f"{r.n_evals.mean():,.0f}",
                         f"{r.runtime_s.mean():.1f}"])
        b, i = per[per.config == "baseline"], per[per.config == "IDP"]
        p_hv, p_igd = ranksums(i.HV, b.HV).pvalue, ranksums(i.IGD, b.IGD).pvalue
        p_pts = ranksums(i.n_points, b.n_points).pvalue
        out.append(f"**{td}** ({'200' if tag == 'g200' else '1000'} thế hệ, {len(b)} seed)\n")
        out.append(md(pd.DataFrame(rows, columns=["cấu hình", "seed", "HV", "IGD", "số điểm front", "n_evals",
                                                  "thời gian chạy (s)"])))
        out.append(f"\nRank-sum IDP so với baseline: p(HV) = {p_hv:.4f}, p(IGD) = {p_igd:.4f}, "
                   f"p(số điểm front) = {p_pts:.4f}. ΔHV = {i.HV.mean() - b.HV.mean():+.4f}.\n")
    return "\n".join(out)

def corr_f1f2(res_list: list[dict]) -> tuple[float, float, float]:
    """Pearson f1-f2 trên front gộp (đúng định nghĩa của runner.analyze) và trung bình theo từng run."""
    pooled = np.vstack([r["F"][r["front"]] for r in res_list])
    per = [np.corrcoef(r["F"][r["front"]][:, 0], r["F"][r["front"]][:, 1])[0, 1] for r in res_list]
    return np.corrcoef(pooled[:, 0], pooled[:, 1])[0, 1], float(np.nanmean(per)), float(np.nanstd(per, ddof=1))

def section_corr(cfg) -> str:
    rows = []
    for tag, (td, const) in PAIRS.items():
        seeds = sorted(int(p.stem.split("_")[1]) for p in (results_root(cfg) / td / INST / "baseline").glob("seed_*.pkl"))
        for c in CONFIGS:
            vals = {}
            for label, exp in (("hằng", const), ("theo giờ", td)):
                vals[label] = corr_f1f2([load_run(exp, c, s) for s in seeds])
            rows.append([tag, c, f"{vals['hằng'][0]:.3f}", f"{vals['theo giờ'][0]:.3f}",
                         f"{vals['hằng'][1]:.3f} ± {vals['hằng'][2]:.3f}", f"{vals['theo giờ'][1]:.3f} ± {vals['theo giờ'][2]:.3f}"])
    return md(pd.DataFrame(rows, columns=["thí nghiệm", "cấu hình", "corr f1–f2, vận tốc hằng (front gộp)",
                                          "corr f1–f2, vận tốc theo giờ (front gộp)",
                                          "hằng: trung bình theo run ± std", "theo giờ: trung bình theo run ± std"]))

def section_peaks(cfg) -> str:
    inst = load_instance(NAME, N, td_cfg())
    scales = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    text = []
    for tag, (td, _) in PAIRS.items():
        seeds = sorted(int(p.stem.split("_")[1]) for p in (results_root(cfg) / td / INST / "baseline").glob("seed_*.pkl"))
        rows, paired = [], {}
        for c in CONFIGS:
            stats = {w: pd.DataFrame([peak_stats(res, choose(res, w), inst, scales)
                                      for res in (load_run(td, c, s) for s in seeds)]) for w in ("f1", "f2")}
            paired[c] = stats
            for w in ("f1", "f2"):
                s = stats[w]
                rows.append([c, f"min {w}", f"{100 * s.share_slow.mean():.1f}%", f"{100 * s.share_slow25.mean():.1f}%", f"{s.v_mean.mean():.2f}",
                             f"{s.g_per_km.mean():.1f}", f"{s.km.mean():.1f}", f"{s.n_routes.mean():.1f}",
                             f"{s.arr_med_h.mean():.2f}", f"{s.end_mean_h.mean():.2f}", f"{s.end_max_h.mean():.2f}"])
        text.append(f"**{td}** (trung bình trên {len(seeds)} seed)\n")
        text.append(md(pd.DataFrame(rows, columns=["cấu hình", "lời giải", "km chạy lúc v < 30", "km chạy lúc v < 25", "v trung bình theo km (km/h)",
                                                   "g CO2/km", "tổng km", "số tuyến", "giờ đến khách (trung vị, h)",
                                                   "giờ về kho TB (h)", "giờ về kho muộn nhất TB (h)"])))
        diff = []
        for c in CONFIGS:
            a, b = paired[c]["f2"], paired[c]["f1"]
            for col, lab in (("share_slow", "tỉ lệ km lúc v < 30"), ("share_slow25", "tỉ lệ km lúc v < 25"), ("v_mean", "v trung bình (km/h)"), ("g_per_km", "g CO2/km"),
                             ("km", "tổng km"), ("end_mean_h", "giờ về kho TB (h)")):
                d = a[col].to_numpy() - b[col].to_numpy()
                p = wilcoxon(d).pvalue if np.any(d != 0) else float("nan")
                diff.append([c, lab, f"{d.mean():+.3f}", f"{(d > 0).sum()}/{len(d)}", f"{p:.4f}"])
        text.append("\nHiệu (min f2) − (min f1), ghép theo seed, Wilcoxon signed-rank:\n")
        text.append(md(pd.DataFrame(diff, columns=["cấu hình", "chỉ số", "hiệu trung bình", "số seed có hiệu > 0", "p"])))
        for c in CONFIGS:
            band = pd.DataFrame({w: [paired[c][w][f"km_{lo}_{hi}"].mean() * 100 for lo, hi in HOUR_BANDS] for w in ("f1", "f2")},
                                index=[f"{lo}h–{hi}h" for lo, hi in HOUR_BANDS]).T
            band.insert(0, "lời giải", ["min f1", "min f2"])
            text.append(f"\nPhân bố km theo giờ trong ngày (%, {c}):\n")
            text.append(md(band, "{:.1f}"))
        text.append("")
    return "\n".join(text)

def section_best(cfg) -> str:
    rows = []
    for tag, (td, const) in PAIRS.items():
        for label, exp in (("theo giờ", td), ("hằng", const)):
            per = analyze(exp, INST, cfg)["per_run"]
            for c in CONFIGS:
                r = per[per.config == c]
                rows.append([tag, label, c, f"{r.f1_min.min():.1f} / {r.f1_min.mean():.1f} ± {r.f1_min.std(ddof=1):.1f}",
                             f"{r.f2_min.min():.2f} / {r.f2_min.mean():.2f} ± {r.f2_min.std(ddof=1):.2f}",
                             f"{r.f3_max.max():.4f} / {r.f3_max.mean():.4f} ± {r.f3_max.std(ddof=1):.4f}"])
    return md(pd.DataFrame(rows, columns=["thí nghiệm", "vận tốc", "cấu hình", "min f1: tốt nhất / TB ± std",
                                          "min f2 (kg): tốt nhất / TB ± std", "max f3: tốt nhất / TB ± std"]))

def figure(cfg, path) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec
    td, const = PAIRS["g200"]
    inst = load_instance(NAME, N, td_cfg())
    scales = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    per = analyze(td, INST, cfg)["per_run"]
    hv = per[per.config == "IDP"].set_index("seed").HV
    seed = int((hv - hv.median()).abs().idxmin())
    res, res_c = load_run(td, "IDP", seed), load_run(const, "IDP", seed)
    prof = inst.params["speed_profile"]
    BLUE, ORANGE, GREY = "#1f5fa8", "#d9772b", "#8a8a8a"

    fig = plt.figure(figsize=(13, 5.6))
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1, 1.35], hspace=0.12, wspace=0.22)
    ax_v, ax_r, ax_f = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[:, 1])
    hours = np.arange(prof.n_bins) * prof.bin_min / 60
    ax_v.step(np.append(hours, 24), np.append(prof.v_bin, prof.v_bin[-1]), where="post", color="black", lw=1.6)
    ax_v.set_ylabel("vận tốc v(t) (km/h)")
    ax_v.set_title("Vận tốc theo giờ trong ngày (ô 15 phút, trời nắng)", fontsize=11)
    ax_v.set_ylim(15, 44)
    info = {"seed": seed}
    y = 0
    for which, color, label in (("f2", BLUE, "min f2 (ít khí thải nhất)"), ("f1", ORANGE, "min f1 (rẻ nhất)")):
        i = choose(res, which)
        d = drive(routes_of(res, i, inst, scales), inst)
        info[which] = {"f1": float(res["F"][i, 0]), "f2": float(res["F"][i, 1]), "n_routes": len(d["spans"])}
        for k, (a, b) in enumerate(sorted(d["spans"], key=lambda s: s[1])):
            ax_r.barh(y, (b - a) / 60, left=a / 60, height=0.8, color=color, zorder=2,
                      label=label if k == 0 else None)
            y += 1
        y += 1
    slow = np.append(np.array(prof.v_bin) < SLOW2, False)          # vùng nền = các ô có v < 25 km/h
    k = 0
    while k < prof.n_bins:
        if slow[k]:
            j = k
            while slow[j]:
                j += 1
            for ax in (ax_v, ax_r):
                ax.axvspan(hours[k], hours[j - 1] + prof.bin_min / 60, color="#f1d9c4", alpha=0.6, lw=0, zorder=0)
            k = j
        k += 1
    for ax in (ax_v, ax_r):
        ax.set_xlim(5.5, 21)
    ax_v.text(20.9, 40.5, "vùng nền: v < 25 km/h", ha="right", va="bottom", color=GREY, fontsize=8)
    ax_v.set_xticklabels([])
    ax_r.set_xlabel("giờ trong ngày (h)")
    ax_r.set_yticks([])
    ax_r.set_ylabel("các tuyến (mỗi thanh một xe)")
    ax_r.legend(loc="lower right", fontsize=8, frameon=False)
    ax_f.scatter(res_c["F"][res_c["front"], 0], res_c["F"][res_c["front"], 1], s=34, color=GREY, label="vận tốc hằng 40 km/h")
    ax_f.scatter(res["F"][res["front"], 0], res["F"][res["front"], 1], s=34, color=BLUE, label="vận tốc theo giờ")
    ax_f.set_xlabel("f1: chi phí (CNY)")
    ax_f.set_ylabel("f2: khí thải CO2 (kg)")
    ax_f.set_title(f"Front (f1, f2) của cùng seed {seed} (IDP, 200 thế hệ)", fontsize=11)
    ax_f.legend(frameon=False)
    ax_f.grid(alpha=0.25)
    fig.suptitle(f"case29: vận tốc phụ thuộc giờ. Seed {seed} có HV ở giữa của IDP", fontsize=12, y=0.99)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    return info

def main() -> None:
    cfg = load_config()
    figpath = results_root(cfg).parent / "docs" / "figures" / "tv4" / "time_speed.png"
    figpath.parent.mkdir(parents=True, exist_ok=True)
    parts = {"metrics": section_metrics(cfg), "corr": section_corr(cfg), "peaks": section_peaks(cfg),
             "best": section_best(cfg)}
    parts["figure_info"] = str(figure(cfg, figpath))
    text = "\n\n".join(f"<!-- {k} -->\n{v}" for k, v in parts.items())
    (results_root(cfg) / "tdsp_report.md").write_text(text, encoding="utf-8")
    print(text)

if __name__ == "__main__":
    main()
