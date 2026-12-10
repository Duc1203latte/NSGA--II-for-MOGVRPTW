"""TV3 làm thêm sau giai đoạn 4: lai ghép giữ nguyên tuyến (BCRC) và archive lớn hơn quần thể,
so với cấu hình cuối I+D+P (README, mục "Làm thêm sau giai đoạn 4").

Cấu hình (I, D, P định nghĩa trong scripts/ablation.py):
    IDP        cấu hình cuối, mốc so sánh
    IDP_B<p>   IDP + route_crossover, p_route = p/10 (B05 = 0.5, B10 = 1.0: chỉ dùng BCRC)
    IDP_A<s>   IDP nhưng bật archive của TV3 với archive_size = s (> n_pop = 80); kết quả cuối lấy từ archive
    IDP_G<n>   IDP chạy n thế hệ (so cùng thời gian chạy với BCRC)

    python -m scripts.tv3_extra_runs run --exp tv3x_tune --seeds 100-104 --configs IDP,IDP_B02,IDP_B05,IDP_B10,IDP_A160,IDP_A240
    python -m scripts.tv3_extra_runs run --exp tv3x_g200 --seeds 0-19 --configs IDP,IDP_B05,IDP_G260
    python -m scripts.tv3_extra_runs run --exp tv3x_g1000 --seeds 0-9 --configs IDP,IDP_B05,IDP_A160,IDP_A240 --set nsga2.n_gen=1000
    python -m scripts.tv3_extra_runs summarize tv3x_g200

Tổng hợp: results/<exp>/tv3x_summary.csv, một dòng mỗi instance x cấu hình: HV, IGD, số điểm, ΔHV so với IDP,
số seed thắng, p-value Wilcoxon rank-sum và signed-rank (seed ghép cặp), số lần đánh giá, thời gian chạy.
"""
from __future__ import annotations
import argparse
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


def config_sets(name: str) -> list[str]:
    if name == "IDP":
        return IDP
    if name.startswith("IDP_B"):
        return IDP + [IMP + "route_crossover=true", IMP + f"route_crossover_params.p_route={int(name[5:]) / 10}"]
    if name.startswith("IDP_A"):   # ghi đè sau D nên archive=true thắng archive=false của D
        return IDP + [IMP + "diversity_params.archive=true", IMP + f"diversity_params.archive_size={int(name[5:])}"]
    if name.startswith("IDP_G"):   # IDP chạy đúng n thế hệ, để so cùng thời gian với BCRC
        return IDP + [f"nsga2.n_gen={int(name[5:])}"]
    raise KeyError(name)


def _job(args):
    exp, name, n, config_name, cfg, seed = args
    run_config(exp, config_name, name, n, cfg, [seed])
    return f"{name}-{n} / {config_name} / seed {seed}"


def run(exp: str, configs: list[str], seeds: list[int], workers: int, overrides: list[str] = ()) -> None:
    base = apply_overrides(load_config(), list(overrides))
    jobs = [(exp, name, n, c, apply_overrides(base, config_sets(c)), s)
            for name, n in INSTANCES for c in configs for s in seeds]
    jobs.sort(key=lambda j: -j[2])            # instance lớn chạy trước để các tiến trình xong gần nhau
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, done in enumerate(pool.map(_job, jobs), 1):
            if i % 20 == 0 or i == len(jobs):
                print(f"[{i}/{len(jobs)}] xong {done}", flush=True)


def summarize(exp: str, ref: str = "IDP") -> pd.DataFrame:
    base = load_config()
    rows = []
    for name, n in INSTANCES:
        inst = f"{name}-{n}"
        per = analyze(exp, inst, base)["per_run"]
        r = per[per.config == ref].sort_values("seed")
        for c in sorted(set(per.config), key=lambda x: (x != ref, x)):
            x = per[per.config == c].sort_values("seed")
            row = {"instance": inst, "config": c, "n_seeds": len(x),
                   "HV_mean": x.HV.mean(), "HV_std": x.HV.std(), "IGD_mean": x.IGD.mean(),
                   "n_points": x.n_points.mean(), "n_evals": x.n_evals.mean(), "runtime_s": x.runtime_s.mean(),
                   "evals_ratio": x.n_evals.mean() / r.n_evals.mean(),
                   "time_ratio": x.runtime_s.mean() / r.runtime_s.mean()}
            if c != ref and list(x.seed) == list(r.seed):
                d = x.HV.to_numpy() - r.HV.to_numpy()
                row.update(dHV=d.mean(), wins=int((d > 0).sum()),
                           p_ranksum=ranksums(x.HV, r.HV).pvalue,
                           p_signed=wilcoxon(d).pvalue if np.any(d != 0) else 1.0,
                           p_ranksum_IGD=ranksums(x.IGD, r.IGD).pvalue)
            rows.append(row)
    df = pd.DataFrame(rows)
    path = results_root(base) / exp / "tv3x_summary.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(df.round(4).to_string(index=False))
    print("Đã ghi", path)
    return df


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="TV3 làm thêm: BCRC, archive lớn")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run")
    p.add_argument("--exp", required=True)
    p.add_argument("--seeds", required=True)
    p.add_argument("--configs", required=True)
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--set", action="append", default=[], metavar="KHOÁ=GIÁ_TRỊ", help="ghi đè cho mọi cấu hình")
    s = sub.add_parser("summarize")
    s.add_argument("exp")
    s.add_argument("--ref", default="IDP")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.exp, a.configs.split(","), parse_seeds(a.seeds), a.workers, a.set)
    else:
        summarize(a.exp, a.ref)


if __name__ == "__main__":
    main()
