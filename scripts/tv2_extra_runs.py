"""TV2 làm thêm sau giai đoạn 4: local search giữa các xe (route_ls) và local search một lần ở cuối
(final_ls), so với cấu hình cuối I+D+P (README, mục "Làm thêm sau giai đoạn 4").

Cấu hình (I, L, D, P định nghĩa trong scripts/ablation.py):
    IDP        cấu hình cuối, mốc so sánh
    IDP_R      IDP + route_ls: relocate / swap / 2-opt* trên bộ tuyến của mỗi con, xác suất p_ls = 0.2
    IDP_Rp005  như IDP_R với p_ls = 0.05 (rẻ hơn khoảng 3 lần, chọn từ tuning)
    IDP_F2     IDP + final_ls với toán tử của L (2-opt, Or-opt): "L một lần ở cuối"
    IDP_F5     IDP + final_ls với cả 5 toán tử (giữa xe và trong tuyến)
    ILDP       IDP + L cũ (local search trong tuyến mỗi thế hệ), để đặt cạnh
    IDP_eqR    IDP chạy thêm thế hệ cho cùng số lần đánh giá với IDP_R (so cùng chi phí)
    IDP_eqTR   IDP chạy thêm thế hệ cho cùng thời gian chạy với IDP_R (đặt cạnh, thời gian có nhiễu)
Tuning (seed 100-104) thêm các biến thể tham số, tiền tố t_.

    python -m scripts.tv2_extra_runs run --exp tv2x_tune --seeds 100-104 --configs tune
    python -m scripts.tv2_extra_runs run --exp tv2x_g200 --seeds 0-19 --configs IDP,IDP_R,IDP_F2,IDP_F5,ILDP
    python -m scripts.tv2_extra_runs eqcost --exp tv2x_g200 --seeds 0-19 --like IDP_R
    python -m scripts.tv2_extra_runs eqtime --exp tv2x_g200 --seeds 0-19 --like IDP_R
    python -m scripts.tv2_extra_runs summarize tv2x_g200 --ref IDP

Tổng hợp: results/<exp>/tv2x_summary.csv (một dòng mỗi instance x cấu hình): HV, IGD trung bình ± độ lệch
chuẩn, ΔHV so với mốc, p-value Wilcoxon rank-sum (như runner của nhóm) và signed-rank (seed ghép cặp),
số seed thắng, số lần đánh giá và thời gian chạy trung bình.
"""
from __future__ import annotations

import argparse
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import ranksums, wilcoxon

from scripts.ablation import GROUPS, parse_seeds
from src.instance import load_config
from src.runner import analyze, apply_overrides, results_root, run_config

INSTANCES = [("C102", 25), ("R201", 50), ("RC201", 100), ("case29", 29)]
IMP = "improvements."
IDP = GROUPS["I"] + GROUPS["D"] + GROUPS["P"]
R_ON = [IMP + "route_ls=true"]
F_ON = [IMP + "final_ls=true"]
F2 = F_ON + [IMP + "final_ls_params.operators=[two_opt, or_opt]"]
CONFIGS = {
    "IDP": IDP,
    "IDP_R": IDP + R_ON,
    "IDP_Rp005": IDP + R_ON + [IMP + "route_ls_params.p_ls=0.05"],
    "IDP_F2": IDP + F2,
    "IDP_F5": IDP + F_ON,
    "ILDP": GROUPS["I"] + GROUPS["L"] + GROUPS["D"] + GROUPS["P"],
}
TUNE = {
    "IDP": IDP,
    "t_R_p02_b40": IDP + R_ON,
    "t_R_p005_b40": IDP + R_ON + [IMP + "route_ls_params.p_ls=0.05"],
    "t_R_p02_b20": IDP + R_ON + [IMP + "route_ls_params.max_candidate_evals=20"],
    "t_R_all5": IDP + R_ON + [IMP + "route_ls_params.operators=[relocate, swap, two_opt_star, two_opt, or_opt]"],
    "t_F5_b40": IDP + F_ON,
    "t_F5_b10": IDP + F_ON + [IMP + "final_ls_params.max_candidate_evals=10"],
    "t_F2_b40": IDP + F2,
}
HEAVY = ("R", "L", "eq")


def _job(args):
    exp, name, n, config_name, cfg, seed = args
    run_config(exp, config_name, name, n, cfg, [seed])
    return f"{name}-{n} / {config_name} / seed {seed}"


def _pool(jobs, workers):
    jobs.sort(key=lambda j: (not any(h in j[3] for h in HEAVY), -j[2]))   # việc nặng chạy trước
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, done in enumerate(pool.map(_job, jobs), 1):
            if i % 20 == 0 or i == len(jobs):
                print(f"[{i}/{len(jobs)}] xong {done}", flush=True)


def run(exp: str, configs: dict, seeds: list[int], workers: int) -> None:
    base = load_config()
    jobs = [(exp, name, n, c, apply_overrides(base, sets), s)
            for name, n in INSTANCES for c, sets in configs.items() for s in seeds]
    _pool(jobs, workers)


def eqcost(exp: str, like: str, seeds: list[int], workers: int) -> None:
    """IDP chạy thêm thế hệ cho cùng số lần đánh giá trung bình với cấu hình `like` trên từng instance."""
    base = load_config()
    jobs = []
    for name, n in INSTANCES:
        d = results_root(base) / exp / f"{name}-{n}" / like
        ev = np.mean([pickle.load(open(f, "rb"))["n_evals"] for f in sorted(d.glob("seed_*.pkl"))])
        n_pop, k = base["nsga2"]["n_pop"], 10                               # polish_k = 10 trong GROUPS["P"]
        g = int(round((ev - n_pop * k) / n_pop)) - 1                         # n_evals(IDP) = n_pop (G + 1 + K)
        print(f"{name}-{n}: {like} trung bình {ev:.0f} lần đánh giá -> IDP_eq{like[4:]} {g} thế hệ")
        cfg = apply_overrides(base, IDP + [f"nsga2.n_gen={g}"])
        jobs += [(exp, name, n, f"IDP_eq{like[4:]}", cfg, s) for s in seeds]
    _pool(jobs, workers)


def eqtime(exp: str, like: str, seeds: list[int], workers: int) -> None:
    """IDP chạy số thế hệ ứng với cùng thời gian chạy trung bình của `like` (tỉ lệ thời gian so với IDP
    200 thế hệ trên cùng instance, cùng lượt chạy). shortcut: thời gian đo khi máy chạy song song nên có
    nhiễu; số lần đánh giá vẫn là thước đo chính, phép so này chỉ để đặt cạnh."""
    base = load_config()
    jobs = []
    for name, n in INSTANCES:
        root = results_root(base) / exp / f"{name}-{n}"
        t = {c: np.mean([pickle.load(open(f, "rb"))["runtime_s"] for f in sorted((root / c).glob("seed_*.pkl"))])
             for c in (like, "IDP")}
        g = int(round(base["nsga2"]["n_gen"] * t[like] / t["IDP"]))
        print(f"{name}-{n}: {like} {t[like]:.1f} s, IDP {t['IDP']:.1f} s -> IDP_eqT{like[4:]} {g} thế hệ",
              flush=True)
        cfg = apply_overrides(base, IDP + [f"nsga2.n_gen={g}"])
        jobs += [(exp, name, n, f"IDP_eqT{like[4:]}", cfg, s) for s in seeds]
    _pool(jobs, workers)


def summarize(exp: str, ref: str) -> pd.DataFrame:
    base = load_config()
    rows = []
    for name, n in INSTANCES:
        inst = f"{name}-{n}"
        out = analyze(exp, inst, base)
        per = out["per_run"]
        r = per[per.config == ref].sort_values("seed")
        for c in sorted(set(per.config), key=lambda x: (x != ref, x)):
            x = per[per.config == c].sort_values("seed")
            same = list(x.seed) == list(r.seed)
            d_hv = x.HV.to_numpy() - r.HV.to_numpy() if same else None
            row = {"instance": inst, "config": c, "n_seeds": len(x),
                   "HV_mean": x.HV.mean(), "HV_std": x.HV.std(), "IGD_mean": x.IGD.mean(),
                   "IGD_std": x.IGD.std(), "n_points": x.n_points.mean(),
                   "n_evals": x.n_evals.mean(), "runtime_s": x.runtime_s.mean(),
                   "evals_ratio": x.n_evals.mean() / r.n_evals.mean(),
                   "time_ratio": x.runtime_s.mean() / r.runtime_s.mean()}
            if c != ref and same:
                row.update(dHV=d_hv.mean(), wins=int((d_hv > 0).sum()),
                           p_ranksum=ranksums(x.HV, r.HV).pvalue,
                           p_signed=wilcoxon(x.HV.to_numpy(), r.HV.to_numpy()).pvalue
                           if np.any(d_hv != 0) else 1.0,
                           p_ranksum_IGD=ranksums(x.IGD, r.IGD).pvalue)
            rows.append(row)
    df = pd.DataFrame(rows)
    path = results_root(base) / exp / "tv2x_summary.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(df.round(4).to_string(index=False))
    print("Đã ghi", path)
    return df


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="TV2 làm thêm: route_ls, final_ls")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--exp", required=True)
    p.add_argument("--seeds", required=True)
    p.add_argument("--configs", required=True, help="danh sách tên, hoặc 'tune'")
    p.add_argument("--workers", type=int, default=16)
    e = sub.add_parser("eqcost")
    e.add_argument("--exp", required=True)
    e.add_argument("--seeds", required=True)
    e.add_argument("--like", required=True)
    e.add_argument("--workers", type=int, default=16)
    t = sub.add_parser("eqtime")
    t.add_argument("--exp", required=True)
    t.add_argument("--seeds", required=True)
    t.add_argument("--like", required=True)
    t.add_argument("--workers", type=int, default=16)
    s = sub.add_parser("summarize")
    s.add_argument("exp")
    s.add_argument("--ref", default="IDP")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        cfgs = TUNE if a.configs == "tune" else {c: CONFIGS[c] for c in a.configs.split(",")}
        run(a.exp, cfgs, parse_seeds(a.seeds), a.workers)
    elif a.cmd == "eqcost":
        eqcost(a.exp, a.like, parse_seeds(a.seeds), a.workers)
    elif a.cmd == "eqtime":
        eqtime(a.exp, a.like, parse_seeds(a.seeds), a.workers)
    else:
        summarize(a.exp, a.ref)


if __name__ == "__main__":
    main()
