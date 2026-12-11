"""Thử nghiệm độ bền (TV1 làm thêm, báo cáo chương 11): giữ nguyên bộ tuyến của mỗi lời giải trên front cuối,
mô phỏng lại nhiều lần với thời gian chạy và thời gian dỡ hàng lệch ngẫu nhiên, đo chi phí, hài lòng và tỉ lệ
đến muộn. Chỉ đánh giá lại front đã có, không tối ưu lại.

Mô hình chính (vận tốc hằng, xe rời kho lúc depart_time, chờ tới ETa, hài lòng tính tại giờ đến). Hệ số lệch
nhân vào thời gian chạy của chặng đi VÀO khách c và thời gian dỡ hàng tại c, phân phối đều [1 - sigma, 1 + sigma]
(trung bình không đổi). Hệ số gắn theo khách nên mọi lời giải trên cùng instance dùng chung một bộ số ngẫu nhiên
(common random numbers): khác biệt giữa các lời giải không do bốc số khác nhau.

Bộ tuyến giữ nguyên nên quãng đường, nhiên liệu, số xe, f2 không đổi; chỉ F4 (phạt lệch giờ) và f3 thay đổi.
Mỗi lời giải được kiểm tra: hệ số nhiễu bằng 1 phải cho lại đúng F4, f3 của decoder.

Cần có kết quả thô của thí nghiệm final_g1000 (scripts/final_runs.py) với ba cấu hình baseline, IDP, IDPB.

    python -m scripts.robustness run       # mô phỏng, ghi results/robust/robust_solutions.csv (vài phút)
    python -m scripts.robustness report    # bảng tổng hợp, ghi robust_extremes.csv, robust_front_means.csv,
                                           # robust_config_compare.csv
    python -m scripts.robustness plot      # hình docs/bao_cao/hinh/robust_df3.png (cần chạy report trước)
"""
from __future__ import annotations
import argparse
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import ranksums, spearmanr

from scripts.final_runs import INSTANCES
from src.decoder import evaluate_detail, evaluate_routes_detail
from src.instance import ROOT, load_config, load_instance

OUT = ROOT / "results" / "robust"
FIG = ROOT / "docs" / "bao_cao" / "hinh" / "robust_df3.png"
EXP = "final_g1000"
CONFIGS = ["baseline", "IDP", "IDPB"]
SIGMAS = [0.1, 0.2, 0.3]     # độ lệch tối đa của hệ số nhân thời gian
N_SIM = 200                  # số lần mô phỏng mỗi bộ tuyến và mỗi sigma
SEED = 20261210              # hạt giống của bộ số ngẫu nhiên dùng chung


def routes_of(res: dict, i: int, inst, cfg: dict) -> list[list[int]]:
    """Bộ tuyến của cá thể i, như scripts/plot_final.solution_detail: cá thể do polish sinh ra cắt bằng DP."""
    perm = [int(x) for x in res["pop"][i]]
    W = res.get("W")
    if W is None or np.isnan(W[i]).all():
        return evaluate_detail(perm, inst)["routes"]
    from src.improvements.dp_split import evaluate_dp, objective_scales
    scales = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    return evaluate_dp(perm, inst, W[i], scales)["routes"]


def simulate(routes, inst, tf: np.ndarray, sf: np.ndarray) -> dict:
    """Mô phỏng vector hoá theo số lần mô phỏng S. tf, sf: (S, n+1) hệ số nhân thời gian chạy vào khách c và
    thời gian dỡ hàng tại c. Cùng quy tắc với decoder.evaluate_routes_detail (vận tốc hằng)."""
    S = tf.shape[0]
    v = inst.params["speed_kmh"]
    early = np.zeros(S); late = np.zeros(S); sat = np.zeros(S)
    n_late_ltb = np.zeros(S); n_late_lt = np.zeros(S); n_early_et = np.zeros(S)
    for route in routes:
        t = np.full(S, float(inst.depart_time))
        prev = 0
        for c in route:
            arrive = t + inst.dist[prev, c] / v * 60.0 * tf[:, c]
            et, lt = inst.tw_specified[c]
            eta, ltb = inst.tw_expected[c]
            early += np.maximum(eta - arrive, 0.0)
            late += np.maximum(arrive - ltb, 0.0)
            # W hình thang tại giờ đến (satisfaction_time = arrival); chặn chia cho 0 khi khung suy biến
            w = np.where((arrive < et) | (arrive > lt), 0.0, 100.0)
            if eta > et:
                w = np.where((arrive >= et) & (arrive < eta), 100.0 * (arrive - et) / (eta - et), w)
            if lt > ltb:
                w = np.where((arrive > ltb) & (arrive <= lt), 100.0 * (lt - arrive) / (lt - ltb), w)
            sat += w
            n_late_ltb += arrive > ltb
            n_late_lt += arrive > lt
            n_early_et += arrive < et
            t = np.maximum(arrive, eta) + inst.service_time[c] * sf[:, c]
            prev = c
    cost = inst.params["cost"]
    F4 = (cost["alpha"] * early + cost["beta"] * late) / 60.0
    return {"F4": F4, "f3": sat / 100.0 / inst.n, "late_ltb": n_late_ltb / inst.n,
            "late_lt": n_late_lt / inst.n, "early_et": n_early_et / inst.n}


def run_instance(name_n):
    name, n = name_n
    cfg = load_config()
    inst = load_instance(name, n)
    assert inst.params["satisfaction_time"] == "arrival"
    rows = []
    for k, sigma in enumerate(SIGMAS):
        rng = np.random.default_rng([SEED, INSTANCES.index(name_n), k])
        tf = rng.uniform(1 - sigma, 1 + sigma, size=(N_SIM, inst.n + 1))
        sf = rng.uniform(1 - sigma, 1 + sigma, size=(N_SIM, inst.n + 1))
        for c in CONFIGS:
            paths = sorted((ROOT / "results" / EXP / f"{name}-{n}" / c).glob("seed_*.pkl"))
            if not paths:
                raise FileNotFoundError(f"không có kết quả {EXP}/{name}-{n}/{c}; chạy scripts/final_runs.py trước")
            for path in paths:
                with open(path, "rb") as f:
                    res = pickle.load(f)
                seed = int(path.stem.split("_")[1])
                seen = set()
                for i in res["front"]:
                    routes = routes_of(res, int(i), inst, cfg)
                    key = tuple(tuple(r) for r in routes)
                    if key in seen:              # nhiều cá thể cùng bộ tuyến: chỉ tính một lần
                        continue
                    seen.add(key)
                    d = evaluate_routes_detail(routes, inst)
                    # kiểm tra: hệ số 1 phải ra đúng giá trị danh nghĩa của decoder
                    one = simulate(routes, inst, np.ones((1, inst.n + 1)), np.ones((1, inst.n + 1)))
                    assert abs(one["F4"][0] - d["F4"]) < 1e-6 and abs(one["f3"][0] - d["f3"]) < 1e-9
                    sim = simulate(routes, inst, tf, sf)
                    f1_sim = d["f1"] - d["F4"] + sim["F4"]
                    rows.append({
                        "instance": f"{name}-{n}", "config": c, "seed": seed, "sigma": sigma,
                        "n_vehicles": d["n_vehicles"], "km": d["total_km"],
                        "f1": d["f1"], "f2": d["f2"], "f3": d["f3"], "F4": d["F4"],
                        "f1_mean": f1_sim.mean(), "f1_p90": np.quantile(f1_sim, 0.9),
                        "f3_mean": sim["f3"].mean(), "f3_p10": np.quantile(sim["f3"], 0.1),
                        "late_ltb": sim["late_ltb"].mean(), "late_lt": sim["late_lt"].mean(),
                        "early_et": sim["early_et"].mean(), "p_any_late_lt": (sim["late_lt"] > 0).mean(),
                    })
    print(f"xong {name}-{n}: {len(rows)} dòng", flush=True)
    return rows


def cmd_run(workers: int):
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers) as ex:
        rows = [r for part in ex.map(run_instance, INSTANCES) for r in part]
    df = pd.DataFrame(rows)
    df["d_f1"] = df.f1_mean - df.f1          # chi phí tăng thêm trung bình (chỉ do F4)
    df["d_f3"] = df.f3 - df.f3_mean          # hài lòng mất đi trung bình
    df.to_csv(OUT / "robust_solutions.csv", index=False)
    print("đã ghi", OUT / "robust_solutions.csv", len(df))


def cmd_report():
    df = pd.read_csv(OUT / "robust_solutions.csv")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print("== số lời giải (bộ tuyến khác nhau) trên front, trung bình mỗi run")
    print(df[df.sigma == 0.2].groupby(["instance", "config"]).size().unstack()
          / df.groupby(["instance", "config"]).seed.nunique().unstack())

    # Câu hỏi 1: trong một front, lời giải rẻ hơn có mất nhiều hơn không? Spearman f1 danh nghĩa với d_f3, d_f1
    print("\n== Câu 1: tương quan Spearman trong từng front (trung vị qua run), f1 danh nghĩa với mức mất")
    out = []
    for (inst, c, s, sig), g in df.groupby(["instance", "config", "seed", "sigma"]):
        if len(g) < 4:
            continue
        out.append({"instance": inst, "config": c, "sigma": sig,
                    "rho_f1_df3": spearmanr(g.f1, g.d_f3)[0], "rho_f1_df1": spearmanr(g.f1, g.d_f1)[0],
                    "rho_veh_df3": spearmanr(g.n_vehicles, g.d_f3)[0], "rho_f3_df3": spearmanr(g.f3, g.d_f3)[0]})
    co = pd.DataFrame(out)
    print(co.groupby(["sigma", "config"])[["rho_f1_df3", "rho_f1_df1", "rho_veh_df3", "rho_f3_df3"]].median().round(2))
    print(co[co.sigma == 0.2].groupby(["instance"])[["rho_f1_df3", "rho_f1_df1", "rho_f3_df3"]].median().round(2))

    # Ba lời giải đầu mút của mỗi run
    print("\n== Lời giải đầu mút (trung bình qua run), sigma 0.2")
    ext = []
    for (inst, c, s, sig), g in df.groupby(["instance", "config", "seed", "sigma"]):
        for key, idx in (("min_f1", g.f1.idxmin()), ("min_f2", g.f2.idxmin()), ("max_f3", g.f3.idxmax())):
            r = df.loc[idx]
            ext.append({"instance": inst, "config": c, "seed": s, "sigma": sig, "which": key,
                        "f1": r.f1, "f1_mean": r.f1_mean, "d_f1": r.d_f1, "f3": r.f3, "f3_mean": r.f3_mean,
                        "d_f3": r.d_f3, "late_lt": r.late_lt, "n_veh": r.n_vehicles})
    ex = pd.DataFrame(ext)
    ex.to_csv(OUT / "robust_extremes.csv", index=False)
    print(ex[ex.sigma == 0.2].groupby(["which", "config"])[["d_f1", "d_f3", "late_lt", "n_veh"]].mean().round(3))
    print(ex[(ex.sigma == 0.2) & (ex.config == "IDPB")].groupby(["instance", "which"])
          [["f1", "f1_mean", "d_f1", "f3", "f3_mean", "d_f3", "late_lt", "n_veh"]].mean().round(3))

    # Câu hỏi 2: front của cấu hình cải tiến có kém bền hơn baseline không? Trung bình front mỗi run, rank-sum
    print("\n== Câu 2: mức mất trung bình trên front (mỗi run một số), so với baseline, rank-sum qua các seed")
    fr = df.groupby(["instance", "config", "seed", "sigma"])[["d_f1", "d_f3", "late_lt", "f1", "f3"]].mean().reset_index()
    fr.to_csv(OUT / "robust_front_means.csv", index=False)
    res = []
    for (inst, sig), g in fr.groupby(["instance", "sigma"]):
        b = g[g.config == "baseline"]
        row = {"instance": inst, "sigma": sig}
        for c in CONFIGS:
            x = g[g.config == c]
            row[f"df3_{c}"] = x.d_f3.mean()
            row[f"df1_{c}"] = x.d_f1.mean()
            if c != "baseline":
                row[f"p_df3_{c}"] = ranksums(x.d_f3, b.d_f3).pvalue
                row[f"p_df1_{c}"] = ranksums(x.d_f1, b.d_f1).pvalue
        res.append(row)
    r2 = pd.DataFrame(res)
    r2.to_csv(OUT / "robust_config_compare.csv", index=False)
    print(r2.round(4).to_string())

    # Câu hỏi 2b: sau khi có nhiễu, thứ hạng giữa các cấu hình ở các đầu mút có đổi không?
    print("\n== Câu 2b: f1 kỳ vọng của lời giải rẻ nhất và f3 kỳ vọng của lời giải hài lòng nhất, sigma 0.2")
    e2 = ex[ex.sigma == 0.2]
    t = []
    for inst, g in e2.groupby("instance"):
        row = {"instance": inst}
        for c in CONFIGS:
            a = g[(g.config == c) & (g.which == "min_f1")]
            m = g[(g.config == c) & (g.which == "max_f3")]
            row[f"f1nom_{c}"] = a.f1.mean(); row[f"f1exp_{c}"] = a.f1_mean.mean()
            row[f"f3nom_{c}"] = m.f3.mean(); row[f"f3exp_{c}"] = m.f3_mean.mean()
        t.append(row)
    print(pd.DataFrame(t).round(3).to_string())


def cmd_plot():
    """Hình 11.1 của báo cáo: Δf3 trung bình trên front theo sigma, ba instance 100 khách."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    d = pd.read_csv(OUT / "robust_config_compare.csv")
    # Màu giống scripts/plot_final.py để thống nhất với các hình khác trong báo cáo
    mau = {"baseline": "#257de0", "IDP": "#f47230", "IDPB": "#c2185b"}
    nhan = {"baseline": "NSGA-II gốc", "IDP": "I+D+P", "IDPB": "I+D+P+B"}
    ink, ink2, grid = "#191919", "#666666", "#e6e6e6"
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11})

    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3))
    for ax, inst in zip(axes, ["C102-100", "R201-100", "RC201-100"]):
        s = d[d.instance == inst].sort_values("sigma")
        for c in CONFIGS:
            ax.plot(s.sigma, s[f"df3_{c}"], color=mau[c], lw=2, marker="o", ms=6,
                    markeredgecolor="white", markeredgewidth=1.2, label=nhan[c])
        ax.set_title(inst, color=ink)
        ax.set_xticks(SIGMAS)
        ax.set_xlabel("mức nhiễu σ", color=ink2)
        ax.grid(True, color=grid, lw=0.6)
        for sp in ["top", "right"]:
            ax.spines[sp].set_visible(False)
        ax.tick_params(colors=ink2)
    axes[0].set_ylabel("Δf3 trung bình trên front", color=ink2)
    axes[0].legend(frameon=False, loc="upper left")
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG, dpi=200)
    print("đã ghi", FIG)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["run", "report", "plot"])
    ap.add_argument("--workers", type=int, default=10, help="số tiến trình song song khi run")
    a = ap.parse_args()
    if a.cmd == "run":
        cmd_run(a.workers)
    elif a.cmd == "report":
        cmd_report()
    else:
        cmd_plot()
