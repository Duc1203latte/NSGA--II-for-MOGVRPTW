"""Xuất kết quả đã chạy trong results/ thành một file gọn cho demo Streamlit (demo/data/saved.json.gz).

results/ không đưa lên git, nên bản demo chạy trên Streamlit Cloud chỉ đọc được file xuất này.
Với mỗi (ngân sách thế hệ, instance, tổ hợp cải tiến) chỉ lấy một run: seed có HV gần trung vị nhất
trong thí nghiệm gốc (giống cách báo cáo chọn run để vẽ front), kèm:
    - front cuối: vector mục tiêu và bộ tuyến của từng lời giải (cá thể do polish sinh ra cắt bằng DP);
    - front tốt nhất qua các thế hệ (lấy mẫu tối đa 51 thế hệ) để vẽ tiến trình;
    - thống kê qua mọi seed: f1 nhỏ nhất, f2 nhỏ nhất, f3 lớn nhất (trung bình, độ lệch chuẩn).

Chạy từ thư mục gốc của repo:
    python demo/export_results.py
"""
from __future__ import annotations
import gzip
import json
import os
import pickle
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

ROOT = Path(os.environ.get("MOGVRPTW_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))
from src.decoder import evaluate_detail, evaluate_routes_detail  # noqa: E402
from src.instance import load_instance  # noqa: E402

OUT = Path(os.environ.get("DEMO_DATA", Path(__file__).resolve().parent / "data")) / "saved.json.gz"
# thí nghiệm -> số thế hệ; final_* đứng trước để baseline lấy từ thí nghiệm cuối
EXPS = [("final_g200", 200), ("final_g1000", 1000), ("abl5_g200", 200), ("abl5_g1000", 1000)]
ORDER = "ILDPAB"                    # thứ tự chuẩn khi ghi tổ hợp cải tiến
N_FRAMES = 51                       # số thế hệ lấy mẫu cho phần tiến trình


def key_of(config_name: str) -> str | None:
    """Tên cấu hình trong results/ -> tổ hợp cải tiến theo thứ tự ORDER ('' = NSGA-II gốc)."""
    if config_name == "baseline":
        return ""
    if config_name in ("IDP", "IDPB", "ILDP"):
        return "".join(c for c in ORDER if c in config_name)
    if config_name == "all":
        return "ILDPA"
    if config_name.startswith("only_"):
        return config_name[-1]
    if config_name.startswith("all_minus_"):
        return "".join(c for c in "ILDPA" if c != config_name[-1])
    return None


def routes_of(res: dict, i: int, inst, cfg: dict) -> list[list[int]]:
    """Bộ tuyến của cá thể i, như scripts/robustness.routes_of: cá thể do polish sinh ra cắt bằng DP."""
    perm = [int(x) for x in res["pop"][i]]
    W = res.get("W")
    if W is None or np.isnan(W[i]).all():
        return evaluate_detail(perm, inst)["routes"]
    from src.improvements.dp_split import evaluate_dp, objective_scales
    scales = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    return evaluate_dp(perm, inst, W[i], scales)["routes"]


def round_front(F: np.ndarray) -> list[list[float]]:
    """Làm tròn từng cột cho file nhỏ: f1 (CNY) 2 chữ số, f2 (kg) 3 chữ số, 1 - f3 5 chữ số."""
    F = np.asarray(F, dtype=float)
    return np.column_stack([F[:, 0].round(2), F[:, 1].round(3), F[:, 2].round(5)]).tolist()


def median_seed(per_run: pd.DataFrame, config_name: str) -> int:
    d = per_run[per_run["config"] == config_name]
    gap = (d["HV"] - d["HV"].median()).abs()
    return int(d.loc[gap.idxmin(), "seed"])


def stats(per_run: pd.DataFrame, config_name: str) -> dict:
    d = per_run[per_run["config"] == config_name]
    out = {"n_seeds": int(len(d))}
    for col in ("f1_min", "f2_min", "f3_max", "n_evals", "runtime_s"):
        out[col] = [round(float(d[col].mean()), 4), round(float(d[col].std(ddof=1)), 4)]
    return out


def export_one(inst_dir: Path, config_name: str, budget: int) -> dict:
    name, n = inst_dir.name.rsplit("-", 1)
    per_run = pd.read_csv(inst_dir / "per_run.csv")
    seed = median_seed(per_run, config_name)
    cfg_dir = inst_dir / config_name
    res = pickle.load(open(cfg_dir / f"seed_{seed:02d}.pkl", "rb"))
    cfg = yaml.safe_load(open(cfg_dir / "config_used.yaml", encoding="utf-8"))
    inst = load_instance(name, int(n), cfg)

    front = []
    for i in res["front"]:
        routes = routes_of(res, int(i), inst, cfg)
        d = evaluate_routes_detail(routes, inst)
        F = np.array([d["f1"], d["f2"], 1 - d["f3"]])
        # tuyến dựng lại phải cho đúng vector mục tiêu đã lưu, nếu không là dựng sai
        assert np.allclose(F, res["F"][i], rtol=1e-9, atol=1e-6), (inst_dir, config_name, seed, i)
        front.append({"F": [round(d["f1"], 3), round(d["f2"], 4), round(1 - d["f3"], 6)],
                      "routes": [[int(c) for c in r] for r in routes]})

    hist = res["history"]
    idx = np.unique(np.linspace(0, len(hist) - 1, N_FRAMES).round().astype(int))
    history = {"gens": idx.tolist(),
               "fronts": [round_front(hist[g]) for g in idx]}
    return {"instance": name, "n": int(n), "budget": budget, "config_name": config_name,
            "seed": seed, "n_gen": len(hist) - 1, "runtime_s": round(float(res.get("runtime_s", np.nan)), 2),
            "n_evals": int(res["n_evals"]), "front": front, "history": history,
            "stats": stats(per_run, config_name), "source": inst_dir.parent.name}


def main() -> None:
    runs = {}
    for exp, budget in EXPS:
        exp_dir = ROOT / "results" / exp
        if not exp_dir.exists():
            print(f"bỏ qua {exp}: không có thư mục")
            continue
        for inst_dir in sorted(p for p in exp_dir.iterdir() if (p / "per_run.csv").exists()):
            for cfg_dir in sorted(p for p in inst_dir.iterdir() if p.is_dir()):
                key = key_of(cfg_dir.name)
                rk = f"{budget}|{inst_dir.name}|{key}"
                if key is None or rk in runs or not list(cfg_dir.glob("seed_*.pkl")):
                    continue
                runs[rk] = export_one(inst_dir, cfg_dir.name, budget)
                print(f"{rk:32s} <- {exp}/{inst_dir.name}/{cfg_dir.name} seed {runs[rk]['seed']}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        json.dump({"version": 1, "runs": runs}, f, separators=(",", ":"))
    print(f"đã ghi {OUT} ({OUT.stat().st_size / 1e6:.2f} MB, {len(runs)} run)")


if __name__ == "__main__":
    main()
