"""Thử nghiệm thêm của TV4: chạy DP định kỳ trong quá trình tiến hoá (thí nghiệm dp_periodic).

Mọi cấu hình đều là I+D (init_smart + diversity SDE k = 1, tắt archive) + dp_split, chỉ khác mode:
    P     : polish           (DP một lần ở cuối)
    EE    : every_eval       (DP ở mọi lần chấm)
    N10   : periodic, mỗi 10 thế hệ, dp_scope = front1
    N25   : periodic, mỗi 25 thế hệ
    N50   : periodic, mỗi 50 thế hệ

    python -m scripts.tv4_periodic_dp run --seeds 0-19 --workers 16
    python -m scripts.tv4_periodic_dp run --seeds 0 --configs P,N25 --instances RC201-100   # ước lượng thời gian
    python -m scripts.tv4_periodic_dp report            # in bảng markdown, lưu results/dp_periodic/report.md

Kết quả thô: results/dp_periodic/<instance>/<cấu hình>/seed_XX.pkl. HV/IGD chuẩn hoá trong CHÍNH thí nghiệm này
(reference set và cận min-max gộp từ năm cấu hình), nên không so được với HV của thí nghiệm khác.
Chạy với OMP_NUM_THREADS=1.
"""
from __future__ import annotations
import argparse
import os
import pickle
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.stats import ranksums
from scripts.ablation import GROUPS, parse_seeds
from src.instance import load_config
from src.runner import analyze, apply_overrides, results_root, run_config

EXP = "dp_periodic"
INSTANCES = [("RC201", 100), ("R201", 50)]
IMP = "improvements."
DP = IMP + "dp_split_params."
BASE = GROUPS["I"] + GROUPS["D"] + [IMP + "dp_split=true"]
CONFIGS = {
    "P": BASE + [DP + "mode=polish", DP + "polish_k=10"],
    "EE": BASE + [DP + "mode=every_eval"],
    **{f"N{n}": BASE + [DP + "mode=periodic", DP + "polish_k=10", DP + f"dp_period={n}", DP + "dp_scope=front1"]
       for n in (10, 25, 50)},
}

def _job(args):
    name, n, config_name, cfg, seed = args
    run_config(EXP, config_name, name, n, cfg, [seed])
    return f"{name}-{n} / {config_name} / seed {seed}"

def run(configs: list[str], seeds: list[int], instances: list[tuple[str, int]], workers: int) -> None:
    base_cfg = load_config()
    jobs = [(name, n, c, apply_overrides(base_cfg, CONFIGS[c]), s)
            for name, n in instances for c in configs for s in seeds]
    # việc nặng chạy trước để các tiến trình kết thúc gần nhau
    weight = {"EE": 0, "N10": 1, "N25": 2, "N50": 3, "P": 4}
    jobs.sort(key=lambda j: (-j[1], weight[j[2]]))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, done in enumerate(pool.map(_job, jobs), 1):
            print(f"[{i}/{len(jobs)}] xong {done}", flush=True)

def load_extra(inst: str, cfg: dict) -> pd.DataFrame:
    """n_dp_calls và số cá thể dp còn lại trên front cuối của từng run (analyze không giữ các cột này)."""
    rows = []
    for d in sorted((results_root(cfg) / EXP / inst).iterdir()):
        for path in sorted(d.glob("seed_*.pkl")):
            with open(path, "rb") as f:
                r = pickle.load(f)
            W = r["W"]
            front_dp = np.nan if W is None else float((~np.isnan(W[r["front"], 0])).mean())
            rows.append({"config": d.name, "seed": r["seed"], "n_dp_calls": r["n_dp_calls"],
                         "front_dp_frac": front_dp, "n_front": len(r["front"])})
    return pd.DataFrame(rows)

def report(instances: list[tuple[str, int]]) -> str:
    cfg = load_config()
    order = list(CONFIGS)
    out = []
    for name, n in instances:
        inst = f"{name}-{n}"
        res = analyze(EXP, inst, cfg)
        per = res["per_run"].merge(load_extra(inst, cfg), on=["config", "seed"])
        p_run = per[per.config == "P"]
        ee = per[per.config == "EE"]
        out.append(f"### {inst} ({per.groupby('config').size().min()} seed)\n")
        out.append("| cấu hình | HV | IGD | n_evals | n_dp_calls | runtime (s) | runtime / P | ΔHV so với P | p (HV) vs P "
                   "| p (IGD) vs P | điểm front là dp |")
        out.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for c in order:
            r = per[per.config == c]
            if r.empty:
                continue
            if c == "P":
                dhv, phv, pigd = "", "", ""
            else:
                dhv = f"{r.HV.mean() - p_run.HV.mean():+.4f}"
                phv, pigd = (f"{ranksums(r[m], p_run[m]).pvalue:.3f}" for m in ("HV", "IGD"))
            out.append(f"| {c} | {r.HV.mean():.4f} ± {r.HV.std(ddof=1):.4f} | {r.IGD.mean():.4f} ± {r.IGD.std(ddof=1):.4f} "
                       f"| {r.n_evals.mean():,.0f} | {r.n_dp_calls.mean():,.0f} | {r.runtime_s.mean():.0f} "
                       f"| {r.runtime_s.mean() / p_run.runtime_s.mean():.1f}× | {dhv} | {phv} | {pigd} "
                       f"| {100 * r.front_dp_frac.mean():.0f}% |")
        gain = ee.HV.mean() - p_run.HV.mean() if len(ee) else float("nan")
        out.append(f"\nPhần lợi của EE so với P: ΔHV = {gain:+.4f}, p = "
                   f"{ranksums(ee.HV, p_run.HV).pvalue:.3f}, thời gian {ee.runtime_s.mean() / p_run.runtime_s.mean():.1f}× P.\n")
        out.append("Tỉ lệ phần lợi EE giữ được (ΔHV của cấu hình / ΔHV của EE), và chi phí tăng thêm so với P "
                   "tính theo thời gian:\n")
        out.append("| cấu hình | giữ được | thời gian thêm so với P |")
        out.append("|---|---|---|")
        for c in order:
            r = per[per.config == c]
            if c in ("P", "EE") or r.empty:
                continue
            keep = (r.HV.mean() - p_run.HV.mean()) / gain if gain else float("nan")
            extra = (r.runtime_s.mean() - p_run.runtime_s.mean()) / (ee.runtime_s.mean() - p_run.runtime_s.mean())
            out.append(f"| {c} | {100 * keep:.0f}% | {100 * extra:.0f}% của khoảng P→EE |")
        out.append("")
    text = "\n".join(out)
    (results_root(cfg) / EXP / "report.md").write_text(text, encoding="utf-8")
    return text

def parse_instances(text: str) -> list[tuple[str, int]]:
    return [(s.rsplit("-", 1)[0], int(s.rsplit("-", 1)[1])) for s in text.split(",")]

def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Thí nghiệm DP định kỳ (dp_periodic)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run")
    p_run.add_argument("--seeds", required=True, help="ví dụ 0-19 hoặc 0,1,2")
    p_run.add_argument("--configs", default=",".join(CONFIGS), help=f"chọn trong {list(CONFIGS)}")
    p_run.add_argument("--instances", default="RC201-100,R201-50")
    p_run.add_argument("--workers", type=int, default=16)
    p_rep = sub.add_parser("report")
    p_rep.add_argument("--instances", default="RC201-100,R201-50")
    args = ap.parse_args(argv)
    if args.cmd == "run":
        configs = [c.strip() for c in args.configs.split(",")]
        if set(configs) - set(CONFIGS):
            raise ValueError(f"cấu hình không có: {sorted(set(configs) - set(CONFIGS))}")
        if os.environ.get("OMP_NUM_THREADS") != "1":
            raise SystemExit("đặt OMP_NUM_THREADS=1 trước khi chạy (nhiều tiến trình song song)")
        run(configs, parse_seeds(args.seeds), parse_instances(args.instances), args.workers)
    else:
        print(report(parse_instances(args.instances)))

if __name__ == "__main__":
    main()
