"""Demo NSGA-II cho MOGVRPTW: chọn instance, cấu hình, cải tiến; xem front Pareto, tuyến xe và tiến trình.

Hai chế độ:
    - Xem kết quả đã chạy: đọc demo/data/saved.json.gz (xuất từ results/ bằng demo/export_results.py),
      mỗi tổ hợp lấy run có HV trung vị trong thí nghiệm gốc.
    - Chạy trực tiếp: gọi src.nsga2.run với cấu hình vừa chọn, hiện tiến độ từng thế hệ.

Chạy từ thư mục gốc của repo:
    streamlit run demo/app.py
"""
from __future__ import annotations
import gzip
import json
import os
import sys
import threading
import time
from pathlib import Path
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(os.environ.get("MOGVRPTW_ROOT", Path(__file__).resolve().parents[1]))
DATA = Path(os.environ.get("DEMO_DATA", Path(__file__).resolve().parent / "data")) / "saved.json.gz"
sys.path.insert(0, str(ROOT))
from src import nsga2  # noqa: E402
from src.decoder import evaluate_detail, evaluate_routes_detail, satisfaction  # noqa: E402
from src.instance import load_config, load_instance  # noqa: E402
from src.metrics import hv, non_dominated  # noqa: E402
from src.runner import apply_overrides  # noqa: E402
from scripts.ablation import GROUPS  # noqa: E402

# ---------------------------------------------------------------- hằng số giao diện
INSTANCES = [("C102", 25), ("R201", 25), ("RC202", 25), ("C102", 50), ("R201", 50), ("RC202", 50),
             ("C102", 100), ("R201", 100), ("RC201", 100), ("case29", 29)]
ORDER = "ILDPAB"
IMPROVEMENTS = {
    "I": ("Khởi tạo thông minh", "20% láng giềng gần nhất, 20% sắp theo khung giờ, 60% ngẫu nhiên"),
    "L": ("Local search trong tuyến", "2-opt và Or-opt trên từng tuyến sau đột biến; tốn thêm nhiều lần đánh giá"),
    "D": ("Đa dạng SDE", "mật độ SDE (k = 1) thay khoảng cách chen chúc khi chọn lọc"),
    "P": ("Polish bằng quy hoạch động", "sau thế hệ cuối, cắt tuyến lại bằng DP với 10 vector trọng số"),
    "A": ("Pc/Pm thích nghi", "xác suất lai ghép, đột biến đổi theo hạng cha mẹ; ablation cho thấy có hại"),
    "B": ("Lai ghép BCRC", "50% số lần lai ghép giữ nguyên tuyến tốt của cha mẹ"),
}
OVERRIDES = {**GROUPS, "B": ["improvements.route_crossover=true", "improvements.route_crossover_params.p_route=0.5"]}
PRESETS = {
    "NSGA-II gốc": "",
    "I+D+P": "IDP",
    "I+D+P+B (cấu hình cuối)": "IDPB",
    "I+L+D+P": "ILDP",
    "Tự chọn": None,
}
# lời giải vẽ trên bản đồ: tiêu chí -> cột của F (cột 2 là 1 - f3 nên cũng lấy nhỏ nhất)
CRITS = {"Chi phí nhỏ nhất": 0, "Khí thải nhỏ nhất": 1, "Hài lòng lớn nhất": 2}
COLORS = {"A": "#257de0", "B": "#c2185b"}          # màu của cấu hình A và B trên mọi biểu đồ
STATUS_COLORS = {"đúng khung": "#2e7d32", "đến sớm": "#e49b0a", "đến muộn": "#c62828"}

st.set_page_config(page_title="Demo NSGA-II cho MOGVRPTW", layout="wide")


# ---------------------------------------------------------------- dữ liệu dùng chung
@st.cache_resource
def base_config() -> dict:
    return load_config()


@st.cache_resource
def get_instance(name: str, n: int):
    return load_instance(name, n, base_config())


@st.cache_resource
def saved_runs() -> dict:
    if not DATA.exists():
        return {}
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        return json.load(f)["runs"]


@st.cache_resource
def live_store() -> dict:
    """Kết quả chạy trực tiếp, dùng chung giữa các phiên: cùng tham số thì không chạy lại."""
    return {}


def combo_label(combo: str) -> str:
    return "NSGA-II gốc" if combo == "" else "+".join(combo)


def inst_label(name: str, n: int) -> str:
    return f"{name} · {n} khách" + (" (case thực tế)" if name == "case29" else "")


def inst_dir(name: str, n: int) -> str:
    return f"{name}-{n}"


# ---------------------------------------------------------------- theo dõi tiến độ khi chạy trực tiếp
# nsga2.run không có callback. Thay vì sửa src, bọc hai hàm nsga2 gọi đúng một lần mỗi thế hệ:
# rank_and_crowding (nhớ F của quần thể hiện tại) và make_offspring (báo tiến độ). Bộ bọc tra
# callback theo luồng (threading.local), nên phiên khác chạy cùng lúc không bị lẫn; không có
# callback thì đi thẳng vào hàm gốc, kết quả giống hệt.
_tls = threading.local()


def install_progress_hook() -> None:
    if getattr(nsga2, "_demo_hooked", False):
        return
    orig_rc, orig_mo = nsga2.rank_and_crowding, nsga2.make_offspring

    def rank_and_crowding(F, CV, *args, **kwargs):
        _tls.last_F = F
        return orig_rc(F, CV, *args, **kwargs)

    def make_offspring(pop, rank, *args, **kwargs):
        cb = getattr(_tls, "callback", None)
        if cb is not None:
            cb(pop, rank, getattr(_tls, "last_F", None))
        return orig_mo(pop, rank, *args, **kwargs)

    nsga2.rank_and_crowding, nsga2.make_offspring = rank_and_crowding, make_offspring
    nsga2._demo_hooked = True


def config_for(combo: str, n_gen: int) -> dict:
    overrides = [o for c in ORDER if c in combo for o in OVERRIDES[c]]
    return apply_overrides(base_config(), overrides + [f"nsga2.n_gen={n_gen}"])


def routes_of(res: dict, i: int, inst, cfg: dict) -> list[list[int]]:
    """Bộ tuyến của cá thể i; cá thể do polish sinh ra cắt bằng DP (như scripts/robustness.routes_of)."""
    perm = [int(x) for x in res["pop"][i]]
    W = res.get("W")
    if W is None or np.isnan(W[i]).all():
        return evaluate_detail(perm, inst)["routes"]
    from src.improvements.dp_split import evaluate_dp, objective_scales
    scales = objective_scales(inst, cfg["improvements"]["dp_split_params"]["g3_scale"])
    return evaluate_dp(perm, inst, W[i], scales)["routes"]


def pick_routes(pop, F, idx, col: int, inst) -> tuple[list[list[int]], list[float]]:
    """Lời giải tốt nhất theo cột col trong các cá thể idx; trong lúc tiến hoá mọi cá thể cắt bằng split thường."""
    j = idx[int(np.argmin(F[idx, col]))]
    d = evaluate_detail([int(x) for x in pop[j]], inst)
    return d["routes"], [d["f1"], d["f2"], d["f3"]]


def snapshot_caption(g, n_gen, routes, f) -> str:
    when = "kết quả cuối" if g is None else f"thế hệ {g}/{n_gen}"
    return f"{when} · {len(routes)} xe · f1 = {f[0]:,.1f} CNY · f2 = {f[1]:.2f} kg · f3 = {f[2]:.4f}"


def run_live(name: str, n: int, combo: str, seed: int, n_gen: int, tag: str,
             slots: dict | None = None, crit: str = "Chi phí nhỏ nhất") -> dict:
    """Chạy NSGA-II trực tiếp. slots (bar, map, caption) là chỗ vẽ tiến độ và bản đồ trong lúc chạy.
    Mỗi khoảng n_gen/40 thế hệ lưu một ảnh chụp: tuyến của ba lời giải đầu mút trên front hiện tại."""
    key = f"{name}-{n}|{combo}|{seed}|{n_gen}"
    store = live_store()
    if key in store:
        return store[key]
    install_progress_hook()
    inst = get_instance(name, n)
    cfg = config_for(combo, n_gen)
    slots = slots or {"bar": st.empty(), "map": st.empty(), "caption": st.empty()}
    slots["bar"].progress(0.0, text=f"{tag}: {combo_label(combo)}, bắt đầu")
    every = max(1, n_gen // 40)
    state = {"gen": 0}
    snaps = []

    def callback(pop, rank, F):
        state["gen"] += 1
        g = state["gen"]
        slots["bar"].progress(min(g / n_gen, 1.0), text=f"{tag}: {combo_label(combo)}, thế hệ {g}/{n_gen}")
        if F is None or not (g == 1 or g % every == 0 or g == n_gen):
            return
        F = np.asarray(F)
        idx = np.flatnonzero(np.asarray(rank) == 0)
        sols = {c: dict(zip(("routes", "f"), pick_routes(pop, F, idx, col, inst))) for c, col in CRITS.items()}
        snaps.append({"gen": g, "sols": sols})
        s = sols[crit]
        summ, cust, _ = solution_detail(s["routes"], inst)
        slots["map"].altair_chart(route_map(s["routes"], cust, inst, f"{tag}: {combo_label(combo)} · thế hệ {g}"),
                                  width="stretch")
        slots["caption"].caption(snapshot_caption(g, n_gen, s["routes"], s["f"]))

    _tls.callback = callback
    try:
        res = nsga2.run(inst, cfg, seed)
    finally:
        _tls.callback = None
    slots["bar"].progress(1.0, text=f"{tag}: {combo_label(combo)}, xong sau {res['wall_time_s']:.1f} giây")

    front = []
    for i in res["front"]:
        routes = routes_of(res, int(i), inst, cfg)
        F = res["F"][i]
        front.append({"F": [float(F[0]), float(F[1]), float(F[2])], "routes": routes})
    hist = res["history"]
    # lấy mẫu tối đa 101 thế hệ để mỗi lần vẽ lại không phải tính HV cho hàng trăm front
    gens = np.unique(np.linspace(0, len(hist) - 1, min(len(hist), 101)).round().astype(int)).tolist()
    out = {"instance": name, "n": n, "budget": n_gen, "seed": seed, "n_gen": n_gen,
           "runtime_s": round(res["wall_time_s"], 2), "n_evals": int(res["n_evals"]), "front": front,
           "history": {"gens": gens, "fronts": [np.asarray(hist[g]).tolist() for g in gens]},
           "stats": None, "source": "chạy trực tiếp"}
    Ff = np.array([s["F"] for s in front])
    final = {}
    for c, col in CRITS.items():
        j = int(np.argmin(Ff[:, col]))
        d = evaluate_routes_detail(front[j]["routes"], inst)
        final[c] = {"routes": front[j]["routes"], "f": [d["f1"], d["f2"], d["f3"]]}
    snaps.append({"gen": None, "sols": final})
    out["snapshots"] = snaps
    s = final[crit]
    summ, cust, _ = solution_detail(s["routes"], inst)
    slots["map"].altair_chart(route_map(s["routes"], cust, inst, f"{tag}: {combo_label(combo)} · kết quả cuối"),
                              width="stretch")
    slots["caption"].caption(snapshot_caption(None, n_gen, s["routes"], s["f"]))
    store[key] = out
    return out


# ---------------------------------------------------------------- chọn cấu hình (mục cấu hình + tab cải tiến)
def _combo_from_boxes(tag: str) -> str:
    return "".join(c for c in ORDER if st.session_state.get(f"imp_{tag}_{c}", False))


def _on_preset(tag: str) -> None:
    combo = PRESETS[st.session_state[f"preset_{tag}"]]
    if combo is None:
        return
    for c in ORDER:
        st.session_state[f"imp_{tag}_{c}"] = c in combo


def _on_box(tag: str) -> None:
    combo = _combo_from_boxes(tag)
    match = [k for k, v in PRESETS.items() if v == combo]
    st.session_state[f"preset_{tag}"] = match[0] if match else "Tự chọn"


def config_picker(tag: str, default_preset: str) -> str:
    """Mục chọn cấu hình có sẵn, kèm các ô bật/tắt từng cải tiến. Trả về tổ hợp cải tiến, ví dụ 'IDPB'."""
    if f"preset_{tag}" not in st.session_state:
        st.session_state[f"preset_{tag}"] = default_preset
        for c in ORDER:
            st.session_state[f"imp_{tag}_{c}"] = c in PRESETS[default_preset]
    st.selectbox("Cấu hình có sẵn", list(PRESETS), key=f"preset_{tag}", on_change=_on_preset, args=(tag,))
    st.caption("Cải tiến (tick để bật):")
    for c in ORDER:
        ten, mo_ta = IMPROVEMENTS[c]
        st.checkbox(f"**{c}**: {ten}", key=f"imp_{tag}_{c}", help=mo_ta, on_change=_on_box, args=(tag,))
    return _combo_from_boxes(tag)


# ---------------------------------------------------------------- vẽ
def fmt_time(t: float, inst) -> str:
    if np.isnan(t):
        return "-"
    if inst.name.startswith("case29"):
        return f"{int(t // 60):02d}:{int(round(t % 60)):02d}"
    return f"{t:.0f} ph"


def solution_detail(routes, inst) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Chi tiết lời giải: tổng hợp, bảng khách (để vẽ bản đồ) và bảng tuyến."""
    d = evaluate_routes_detail(routes, inst)
    eta, ltb = inst.tw_expected[:, 0], inst.tw_expected[:, 1]
    et, lt = inst.tw_specified[:, 0], inst.tw_specified[:, 1]
    rows = []
    for k, r in enumerate(routes, 1):
        for pos, c in enumerate(r, 1):
            t = d["arrival_times"][c]
            status = "đến sớm" if t < eta[c] else ("đến muộn" if t > ltb[c] else "đúng khung")
            rows.append({"khách": int(c), "xe": k, "thứ tự": pos, "x": inst.coords[c, 0], "y": inst.coords[c, 1],
                         "nhu cầu (kg)": float(inst.demand[c]), "giờ đến": fmt_time(t, inst),
                         "khung kỳ vọng": f"{fmt_time(eta[c], inst)} – {fmt_time(ltb[c], inst)}",
                         "khung quy định": f"{fmt_time(et[c], inst)} – {fmt_time(lt[c], inst)}",
                         "hài lòng W": round(satisfaction(t, et[c], eta[c], ltb[c], lt[c]), 1),
                         "trạng thái": status})
    cust = pd.DataFrame(rows)
    route_tab = pd.DataFrame({
        "xe": range(1, len(routes) + 1),
        "tuyến": ["kho → " + " → ".join(map(str, r)) + " → kho" for r in routes],
        "km": np.round(d["route_lengths"], 2),
        "tải (kg)": np.round(d["route_loads"], 1),
        "rời kho": [fmt_time(t, inst) for t in d["route_departures"]],
    })
    summary = {"f1": d["f1"], "f2": d["f2"], "f3": d["f3"], "số xe": d["n_vehicles"], "km": d["total_km"],
               "F1": d["F1"], "F2": d["F2"], "F3": d["F3"], "F4": d["F4"],
               "đúng khung": int((cust["trạng thái"] == "đúng khung").sum()),
               "đến sớm": int((cust["trạng thái"] == "đến sớm").sum()),
               "đến muộn": int((cust["trạng thái"] == "đến muộn").sum())}
    return summary, cust, route_tab


def map_scales(inst) -> tuple[alt.Scale, alt.Scale]:
    """Trục x, y cố định theo toạ độ của instance (thêm 5% lề), để bản đồ không nhảy khi vẽ lại."""
    lo, hi = inst.coords.min(axis=0), inst.coords.max(axis=0)
    pad = (hi - lo) * 0.05
    return (alt.Scale(domain=[lo[0] - pad[0], hi[0] + pad[0]], nice=False),
            alt.Scale(domain=[lo[1] - pad[1], hi[1] + pad[1]], nice=False))


def customer_map(inst, title: str) -> alt.Chart:
    """Bản đồ trước khi chạy: kho và vị trí khách, kích thước theo nhu cầu."""
    sx, sy = map_scales(inst)
    eta, ltb = inst.tw_expected[:, 0], inst.tw_expected[:, 1]
    et, lt = inst.tw_specified[:, 0], inst.tw_specified[:, 1]
    cust = pd.DataFrame([{"khách": c, "x": inst.coords[c, 0], "y": inst.coords[c, 1],
                          "nhu cầu (kg)": float(inst.demand[c]), "dỡ hàng (phút)": float(inst.service_time[c]),
                          "khung kỳ vọng": f"{fmt_time(eta[c], inst)} – {fmt_time(ltb[c], inst)}",
                          "khung quy định": f"{fmt_time(et[c], inst)} – {fmt_time(lt[c], inst)}"}
                         for c in range(1, inst.n + 1)])
    pts = (alt.Chart(cust).mark_circle(color="#6b7a8f", stroke="white", strokeWidth=1, opacity=0.9)
           .encode(x=alt.X("x:Q", title="x (km)", scale=sx), y=alt.Y("y:Q", title="y (km)", scale=sy),
                   size=alt.Size("nhu cầu (kg):Q", legend=None, scale=alt.Scale(range=[40, 260])),
                   tooltip=["khách", "nhu cầu (kg)", "dỡ hàng (phút)", "khung kỳ vọng", "khung quy định"]))
    labels = (alt.Chart(cust).mark_text(dx=8, dy=-8, fontSize=10, color="#555")
              .encode(x="x:Q", y="y:Q", text="khách:N"))
    depot = inst.coords[0]
    kho = (alt.Chart(pd.DataFrame({"x": [depot[0]], "y": [depot[1]], "tên": ["Kho"]}))
           .mark_square(size=220, color="black").encode(x="x:Q", y="y:Q", tooltip=["tên"]))
    layers = [pts, kho] if inst.n > 50 else [pts, labels, kho]
    return alt.layer(*layers).properties(title=title, height=460)


def route_map(routes, cust: pd.DataFrame, inst, title: str) -> alt.Chart:
    depot = inst.coords[0]
    sx, sy = map_scales(inst)
    path = []
    for k, r in enumerate(routes, 1):
        seq = [0, *r, 0]
        for o, c in enumerate(seq):
            path.append({"xe": f"xe {k}", "o": o, "x": inst.coords[c, 0], "y": inst.coords[c, 1]})
    lines = (alt.Chart(pd.DataFrame(path)).mark_line(strokeWidth=2, opacity=0.8)
             .encode(x=alt.X("x:Q", title="x (km)", scale=sx),
                     y=alt.Y("y:Q", title="y (km)", scale=sy),
                     detail="xe:N", order="o:Q",
                     color=alt.Color("xe:N", legend=None, scale=alt.Scale(scheme="category20"))))
    pts = (alt.Chart(cust).mark_circle(stroke="white", strokeWidth=1, opacity=1)
           .encode(x="x:Q", y="y:Q",
                   size=alt.Size("nhu cầu (kg):Q", legend=None, scale=alt.Scale(range=[40, 260])),
                   color=alt.Color("trạng thái:N", title="Khách",
                                   scale=alt.Scale(domain=list(STATUS_COLORS), range=list(STATUS_COLORS.values()))),
                   tooltip=["khách", "xe", "thứ tự", "nhu cầu (kg)", "giờ đến", "khung kỳ vọng", "khung quy định",
                            "hài lòng W", "trạng thái"]))
    kho = (alt.Chart(pd.DataFrame({"x": [depot[0]], "y": [depot[1]], "tên": ["Kho"]}))
           .mark_square(size=220, color="black").encode(x="x:Q", y="y:Q", tooltip=["tên"]))
    return (alt.layer(lines, pts, kho).resolve_scale(color="independent")
            .properties(title=title, height=460))


def front_frame(runs: dict) -> pd.DataFrame:
    rows = []
    for tag, r in runs.items():
        for i, s in enumerate(r["front"]):
            f1, f2, g3 = s["F"]
            rows.append({"cấu hình": r["label"], "lời giải": i + 1, "f1 chi phí (CNY)": f1,
                         "f2 khí thải (kg)": f2, "f3 hài lòng": 1 - g3, "số xe": len(s["routes"])})
    return pd.DataFrame(rows)


def scatter(df: pd.DataFrame, x: str, y: str, domain: list, colors: list) -> alt.Chart:
    return (alt.Chart(df).mark_circle(size=70, opacity=0.85)
            .encode(x=alt.X(x, scale=alt.Scale(zero=False)), y=alt.Y(y, scale=alt.Scale(zero=False)),
                    color=alt.Color("cấu hình:N", scale=alt.Scale(domain=domain, range=colors),
                                    legend=alt.Legend(orient="top", title=None)),
                    tooltip=["cấu hình", "lời giải", "số xe", alt.Tooltip("f1 chi phí (CNY)", format=".1f"),
                             alt.Tooltip("f2 khí thải (kg)", format=".2f"), alt.Tooltip("f3 hài lòng", format=".4f")])
            .properties(height=340))


def hv_curves(runs: dict, ref: list[float]) -> tuple[pd.DataFrame, tuple]:
    """HV của front tốt nhất từng thế hệ, chuẩn hoá chung theo mọi điểm của các run đang xem."""
    pts = [np.asarray(f) for r in runs.values() for f in r["history"]["fronts"] if len(f)]
    pts += [np.array([s["F"] for s in r["front"]]) for r in runs.values()]
    allF = np.vstack(pts)
    bounds = (allF.min(axis=0), allF.max(axis=0))
    rows = []
    for r in runs.values():
        for g, F in zip(r["history"]["gens"], r["history"]["fronts"]):
            rows.append({"cấu hình": r["label"], "thế hệ": g, "HV": hv(non_dominated(np.asarray(F)), bounds, ref)})
    return pd.DataFrame(rows), bounds


# ---------------------------------------------------------------- giao diện
st.title("Demo NSGA-II cho bài toán định tuyến xe xanh đa mục tiêu có khung thời gian")
st.caption("Nhóm 7 · Tính toán tiến hoá · f1 chi phí (nhỏ hơn tốt), f2 khí thải (nhỏ hơn tốt), "
           "f3 hài lòng trung bình (lớn hơn tốt)")

saved = saved_runs()
with st.sidebar:
    st.header("Thiết lập")
    mode = st.radio("Chế độ", ["Xem kết quả đã chạy", "Chạy trực tiếp"],
                    help="Kết quả đã chạy: run có HV trung vị trong các thí nghiệm của nhóm. "
                         "Chạy trực tiếp: gọi NSGA-II ngay bây giờ.")
    name, n = st.selectbox("Instance", INSTANCES, index=0, format_func=lambda t: inst_label(*t))
    if mode == "Xem kết quả đã chạy":
        budget = st.radio("Số thế hệ", [200, 1000], horizontal=True)
        seed = None
    else:
        budget = st.slider("Số thế hệ", 10, 300, 100, step=10)
        seed = int(st.number_input("Seed", 0, 10_000, 0, step=1))
        if n >= 100:
            st.warning("100 khách chạy lâu (vài phút với cải tiến). Nên dùng 25 khách hoặc case29 để demo.")
    compare = st.toggle("So sánh hai cấu hình", value=True)

    st.header("Cấu hình")
    tabs = st.tabs(["Cấu hình A", "Cấu hình B"] if compare else ["Cấu hình A"])
    with tabs[0]:
        combo_a = config_picker("A", "NSGA-II gốc")
    combo_b = None
    if compare:
        with tabs[1]:
            combo_b = config_picker("B", "I+D+P+B (cấu hình cuối)")
    if "L" in (combo_a + (combo_b or "")) and mode == "Chạy trực tiếp":
        st.info("L (local search) tốn thêm 3 đến 8 lần số lần đánh giá, chạy sẽ lâu hơn.")

chosen = {"A": combo_a} if not compare else {"A": combo_a, "B": combo_b}
runs: dict[str, dict] = {}

if mode == "Xem kết quả đã chạy":
    if not saved:
        st.error(f"Không tìm thấy {DATA}. Chạy `python demo/export_results.py` để tạo.")
        st.stop()
    have = sorted({k.split("|")[2] for k in saved if k.startswith(f"{budget}|{inst_dir(name, n)}|")},
                  key=lambda c: (len(c), c))
    for tag, combo in chosen.items():
        r = saved.get(f"{budget}|{inst_dir(name, n)}|{combo}")
        if r is None:
            st.warning(f"Cấu hình {tag} ({combo_label(combo)}) chưa có kết quả lưu cho {inst_label(name, n)}, "
                       f"{budget} thế hệ. Các tổ hợp có sẵn: {', '.join(combo_label(c) for c in have)}. "
                       "Chuyển sang **Chạy trực tiếp** để chạy tổ hợp này.")
            continue
        runs[tag] = {**r, "label": f"{tag}: {combo_label(combo)}", "combo": combo}
else:
    c1, c2 = st.columns([1, 3])
    started = c1.button("▶ Chạy", type="primary")
    crit = c2.radio("Lời giải vẽ trên bản đồ khi chạy", list(CRITS), horizontal=True, key="crit_live")
    keys = {tag: f"{name}-{n}|{combo}|{seed}|{budget}" for tag, combo in chosen.items()}
    store = live_store()
    if started or any(k not in store for k in keys.values()):
        inst_live = get_instance(name, n)
        slots = {}
        for col, (tag, combo) in zip(st.columns(len(chosen)), chosen.items()):
            with col:
                st.markdown(f"**{tag}: {combo_label(combo)}**")
                slots[tag] = {"bar": st.empty(), "map": st.empty(), "caption": st.empty()}
                slots[tag]["map"].altair_chart(customer_map(inst_live, f"{inst_label(name, n)}: kho và khách"),
                                               width="stretch")
                slots[tag]["caption"].caption("Di chuột vào khách để xem nhu cầu và khung giờ. Bấm ▶ Chạy để "
                                              "xem lời giải thay đổi qua các thế hệ.")
        if started:
            for tag, combo in chosen.items():
                run_live(name, n, combo, seed, budget, tag, slots[tag], crit)
    for tag, combo in chosen.items():
        if keys[tag] in store:
            runs[tag] = {**store[keys[tag]], "label": f"{tag}: {combo_label(combo)}", "combo": combo}
    if not runs:
        st.info("Chọn instance, cấu hình rồi bấm **▶ Chạy**. 25 khách, 100 thế hệ mất khoảng 5 đến 30 giây "
                "mỗi cấu hình.")
        st.stop()
    if len(runs) < len(chosen):
        st.info("Thiết lập đã đổi so với lần chạy trước. Bấm **▶ Chạy** để chạy cấu hình còn thiếu.")

if not runs:
    st.stop()

inst = get_instance(name, n)
labels = [r["label"] for r in runs.values()]
colors = [COLORS[t] for t in runs]
ref = base_config()["metrics"]["hv_ref_point"]
hv_df, _ = hv_curves(runs, ref)

# hàng chỉ số tổng quát
cols = st.columns(len(runs))
for col, (tag, r) in zip(cols, runs.items()):
    F = np.array([s["F"] for s in r["front"]])
    last_hv = hv_df[(hv_df["cấu hình"] == r["label"])]["HV"].iloc[-1]
    with col:
        st.subheader(r["label"])
        seed_txt = f"seed {r['seed']}" + (" (HV trung vị)" if r["source"] != "chạy trực tiếp" else "")
        st.caption(f"{inst_label(name, n)} · {r['n_gen']} thế hệ · {seed_txt} · "
                   f"{r['n_evals']:,} lần đánh giá · {r['runtime_s']:.1f} giây")
        a, b, c, d = st.columns(4)
        a.metric("Số lời giải trên front", len(F))
        b.metric("f1 nhỏ nhất (CNY)", f"{F[:, 0].min():,.1f}")
        c.metric("f2 nhỏ nhất (kg)", f"{F[:, 1].min():,.2f}")
        d.metric("f3 lớn nhất", f"{1 - F[:, 2].min():.4f}")

has_snaps = all("snapshots" in r for r in runs.values())
tab_names = ["Front Pareto", "Bản đồ tuyến xe", "Tiến trình qua thế hệ", "Thống kê"]
if has_snaps:
    tab_names.insert(2, "Tuyến qua các thế hệ")
tabs_main = dict(zip(tab_names, st.tabs(tab_names)))
tab_front, tab_map, tab_prog, tab_stat = (tabs_main[t] for t in ("Front Pareto", "Bản đồ tuyến xe",
                                                                 "Tiến trình qua thế hệ", "Thống kê"))

if has_snaps:
    with tabs_main["Tuyến qua các thế hệ"]:
        crit_r = st.radio("Lời giải", list(CRITS), horizontal=True, key="crit_replay")
        steps = sorted({(s["gen"] if s["gen"] is not None else 10**9) for r in runs.values() for s in r["snapshots"]})
        names = {g: ("cuối" if g == 10**9 else str(g)) for g in steps}
        c1, c2 = st.columns([4, 1])
        g_sel = c1.select_slider("Thế hệ", options=steps, value=steps[-1], format_func=lambda g: names[g])
        play_r = c2.button("▶ Phát", key="play_routes")
        cols = st.columns(len(runs))
        map_slots = {tag: col.empty() for tag, col in zip(runs, cols)}
        cap_slots = {tag: col.empty() for tag, col in zip(runs, cols)}

        def draw_routes(g: int) -> None:
            for tag, r in runs.items():
                snaps = r["snapshots"]
                key_g = [(s["gen"] if s["gen"] is not None else 10**9) for s in snaps]
                j = max(0, int(np.searchsorted(key_g, g, side="right")) - 1)
                s = snaps[j]["sols"][crit_r]
                summ, cust, _ = solution_detail(s["routes"], inst)
                when = "kết quả cuối" if snaps[j]["gen"] is None else f"thế hệ {snaps[j]['gen']}"
                map_slots[tag].altair_chart(route_map(s["routes"], cust, inst, f"{r['label']} · {when}"),
                                            width="stretch")
                cap_slots[tag].caption(snapshot_caption(snaps[j]["gen"], r["n_gen"], s["routes"], s["f"]))

        if play_r:
            for g in steps:
                draw_routes(g)
                time.sleep(0.25)
        else:
            draw_routes(g_sel)
        st.caption("Mỗi ảnh là lời giải tốt nhất theo tiêu chí đã chọn trên front của quần thể ở thế hệ đó. "
                   "\"Cuối\" là front sau cùng (sau polish nếu bật P), nên có thể khác thế hệ cuối.")

with tab_front:
    df = front_frame(runs)
    c1, c2 = st.columns(2)
    c1.altair_chart(scatter(df, "f1 chi phí (CNY)", "f3 hài lòng", labels, colors), width="stretch")
    c2.altair_chart(scatter(df, "f1 chi phí (CNY)", "f2 khí thải (kg)", labels, colors), width="stretch")
    st.caption("Mỗi điểm là một lời giải không bị trội. Hướng tốt: trái trên (biểu đồ trái), trái dưới (biểu đồ phải).")
    st.dataframe(df.sort_values(["cấu hình", "f1 chi phí (CNY)"]), hide_index=True, width="stretch")

with tab_map:
    cols = st.columns(len(runs))
    for col, (tag, r) in zip(cols, runs.items()):
        with col:
            F = np.array([s["F"] for s in r["front"]])
            order = np.argsort(F[:, 0])
            picks = {"Chi phí nhỏ nhất": int(np.argmin(F[:, 0])), "Khí thải nhỏ nhất": int(np.argmin(F[:, 1])),
                     "Hài lòng lớn nhất": int(np.argmin(F[:, 2]))}
            how = st.radio("Lời giải", [*picks, "Chọn trên front"], horizontal=True, key=f"how_{tag}")
            if how == "Chọn trên front":
                idx = st.selectbox("Lời giải (xếp theo f1)", order.tolist(), key=f"sol_{tag}",
                                   format_func=lambda i: f"#{i + 1}: f1 = {F[i, 0]:,.1f} · f2 = {F[i, 1]:.2f} · "
                                                         f"f3 = {1 - F[i, 2]:.4f} · {len(r['front'][i]['routes'])} xe")
            else:
                idx = picks[how]
            routes = r["front"][idx]["routes"]
            summ, cust, route_tab = solution_detail(routes, inst)
            st.altair_chart(route_map(routes, cust, inst, f"{r['label']} · lời giải #{idx + 1}"),
                            width="stretch")
            m = st.columns(4)
            m[0].metric("Số xe", summ["số xe"])
            m[1].metric("Quãng đường (km)", f"{summ['km']:.1f}")
            m[2].metric("f1 (CNY)", f"{summ['f1']:,.1f}")
            m[3].metric("f3", f"{summ['f3']:.4f}")
            st.caption(f"f2 = {summ['f2']:.2f} kg · F1 nhiên liệu {summ['F1']:.1f}, F2 cố định {summ['F2']:.0f}, "
                       f"F3 theo km {summ['F3']:.1f}, F4 phạt giờ {summ['F4']:.1f} · "
                       f"đúng khung {summ['đúng khung']}, đến sớm {summ['đến sớm']}, đến muộn {summ['đến muộn']}")
            with st.expander("Bảng tuyến"):
                st.dataframe(route_tab, hide_index=True, width="stretch")

with tab_prog:
    st.altair_chart(
        alt.Chart(hv_df).mark_line(strokeWidth=2.5)
        .encode(x="thế hệ:Q", y=alt.Y("HV:Q", scale=alt.Scale(zero=False)),
                color=alt.Color("cấu hình:N", scale=alt.Scale(domain=labels, range=colors),
                                legend=alt.Legend(orient="top", title=None)),
                tooltip=["cấu hình", "thế hệ", alt.Tooltip("HV:Q", format=".4f")])
        .properties(height=300, title="HV của front tốt nhất qua các thế hệ"),
        width="stretch")
    st.caption("HV chuẩn hoá chung theo mọi điểm của các run đang xem, điểm tham chiếu (1.1, 1.1, 1.1); "
               "không so trực tiếp với số HV trong báo cáo. Thế hệ cuối là trước polish (P).")
    gens = sorted(set(g for r in runs.values() for g in r["history"]["gens"]))
    slot = st.empty()

    def draw_gen(g: int) -> None:
        rows = []
        for r in runs.values():
            hg = r["history"]["gens"]
            j = int(np.searchsorted(hg, g, side="right") - 1)
            for f in r["history"]["fronts"][max(j, 0)]:
                rows.append({"cấu hình": r["label"], "f1 chi phí (CNY)": f[0], "f3 hài lòng": 1 - f[2]})
        dfg = pd.DataFrame(rows)
        all_f = front_frame(runs)
        x_dom = [min(all_f["f1 chi phí (CNY)"].min(), dfg["f1 chi phí (CNY)"].min()),
                 max(all_f["f1 chi phí (CNY)"].max(), dfg["f1 chi phí (CNY)"].max())]
        ch = (alt.Chart(dfg).mark_circle(size=70, opacity=0.85)
              .encode(x=alt.X("f1 chi phí (CNY)", scale=alt.Scale(domain=x_dom)),
                      y=alt.Y("f3 hài lòng", scale=alt.Scale(domain=[0, 1])),
                      color=alt.Color("cấu hình:N", scale=alt.Scale(domain=labels, range=colors),
                                      legend=alt.Legend(orient="top", title=None)))
              .properties(height=360, title=f"Front tốt nhất ở thế hệ {g}"))
        slot.altair_chart(ch, width="stretch")

    c1, c2 = st.columns([4, 1])
    g_sel = c1.select_slider("Thế hệ", options=gens, value=gens[-1])
    play = c2.button("▶ Phát tiến trình")
    if play:
        for g in gens[:: max(1, len(gens) // 50)] + [gens[-1]]:
            draw_gen(g)
            time.sleep(0.08)
    else:
        draw_gen(g_sel)

with tab_stat:
    if mode == "Xem kết quả đã chạy":
        rows = []
        for r in runs.values():
            s = r["stats"]
            rows.append({"cấu hình": r["label"], "số seed": s["n_seeds"],
                         "f1 nhỏ nhất (CNY)": f"{s['f1_min'][0]:,.1f} ± {s['f1_min'][1]:,.1f}",
                         "f2 nhỏ nhất (kg)": f"{s['f2_min'][0]:.2f} ± {s['f2_min'][1]:.2f}",
                         "f3 lớn nhất": f"{s['f3_max'][0]:.4f} ± {s['f3_max'][1]:.4f}",
                         "số lần đánh giá": f"{s['n_evals'][0]:,.0f}",
                         "thời gian (giây)": f"{s['runtime_s'][0]:.1f}", "nguồn": r["source"]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Trung bình ± độ lệch chuẩn qua mọi seed của thí nghiệm gốc. Kiểm định và HV đầy đủ: "
                   "xem báo cáo, chương 7 và 9.")
    else:
        st.info("Chạy trực tiếp chỉ có một seed. Thống kê qua nhiều seed: chọn **Xem kết quả đã chạy**.")
