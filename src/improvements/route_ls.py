"""TV2 (làm thêm): local search trực tiếp trên bộ tuyến, kể cả giữa các xe.

Khác `local_search` (L): L đổi thứ tự trong một tuyến rồi nối lại thành hoán vị và để decoder cắt lại,
nên 71-88% bước đi bị lệch biên tuyến. Ở đây bước đi tác động thẳng lên bộ tuyến và lời giải GIỮ NGUYÊN bộ
tuyến đó (giống polish giữ trọng số DP của cá thể), nên không có lệch biên.

Toán tử (mỗi bước chỉ đổi một hoặc hai tuyến, không mở thêm xe):
    relocate     : chuyển một khách từ tuyến a sang vị trí j của tuyến b
    swap         : đổi chỗ một khách của tuyến a với một khách của tuyến b
    two_opt_star : đổi phần đuôi hai tuyến: a[:i] + b[j:] và b[:j] + a[i:]
    two_opt      : đảo một đoạn trong một tuyến (như L)
    or_opt       : chuyển khối 1-3 khách trong một tuyến (như L)

Chấm tăng dần: mục tiêu là tổng đóng góp từng tuyến (mỗi xe xuất phát độc lập từ kho), nên chỉ tính lại
các tuyến bị đổi bằng `dp_split.route_cost_terms` (đã có test khớp `evaluate_routes_detail`). Lời giải
cuối được chấm lại đầy đủ bằng `evaluate_routes_detail`, nên mục tiêu lưu lại là con số chính thức.

Tiêu chí chấp nhận, trọng số (bốc một lần mỗi lần gọi), hệ số chuẩn hoá và bộ đếm dùng lại của L.
RNG: chỉ dùng rng truyền vào; module không được gọi khi cờ tắt.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Mapping, Sequence

import numpy as np

from src.decoder import evaluate_routes_detail
from src.improvements.dp_split import route_cost_terms
from src.improvements.local_search import (
    ACCEPTANCE, WEIGHT_DISTS, LSCounters, _sample_or_opt, _sample_two_opt, dominates, or_opt,
    sample_ls_weights, two_opt, weighted_score,
)

INTER = ("relocate", "swap", "two_opt_star")
INTRA = ("two_opt", "or_opt")
OPERATORS = INTER + INTRA
HARD_MAX_CANDIDATES = 100_000


@dataclass(frozen=True)
class RouteLSParams:
    p_ls: float = 0.2
    max_candidate_evals: int = 40
    max_accepted_moves: int = 5
    operators: tuple[str, ...] = INTER
    or_opt_lengths: tuple[int, ...] = (1, 2, 3)
    acceptance: str = "weighted"
    weight_distribution: str = "dirichlet"
    improvement_epsilon: float = 1e-10


def parse_route_ls_params(raw: Mapping | RouteLSParams) -> RouteLSParams:
    """Kiểm tra tham số. Sai thì ValueError rõ ràng."""
    if isinstance(raw, RouteLSParams):
        return raw
    if not isinstance(raw, Mapping):
        raise ValueError("tham số route_ls phải là dict")
    unknown = set(raw) - set(RouteLSParams.__dataclass_fields__)
    if unknown:
        raise ValueError(f"tham số route_ls: khoá không hỗ trợ {sorted(unknown)}")
    d = {**RouteLSParams().__dict__, **raw}
    p = d["p_ls"]
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError(f"p_ls phải trong [0, 1], nhận {p!r}")
    for k in ("max_candidate_evals", "max_accepted_moves"):
        v = d[k]
        if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= HARD_MAX_CANDIDATES:
            raise ValueError(f"{k} phải là số nguyên trong [1, {HARD_MAX_CANDIDATES}], nhận {v!r}")
    ops = tuple(d["operators"])
    if not ops or any(o not in OPERATORS for o in ops) or len(set(ops)) != len(ops):
        raise ValueError(f"operators phải là tập con khác rỗng, không lặp của {OPERATORS}, nhận {ops}")
    lens = tuple(d["or_opt_lengths"])
    if not lens or len(set(lens)) != len(lens) or any(
            isinstance(L, bool) or not isinstance(L, int) or L not in (1, 2, 3) for L in lens):
        raise ValueError(f"or_opt_lengths phải là tập con khác rỗng của {{1, 2, 3}}, nhận {lens}")
    if d["acceptance"] not in ACCEPTANCE:
        raise ValueError(f"acceptance = {d['acceptance']!r}, chỉ nhận {ACCEPTANCE}")
    if d["weight_distribution"] not in WEIGHT_DISTS:
        raise ValueError(f"weight_distribution = {d['weight_distribution']!r}, chỉ nhận {WEIGHT_DISTS}")
    eps = d["improvement_epsilon"]
    if isinstance(eps, bool) or not isinstance(eps, (int, float)) or not math.isfinite(eps) or eps < 0:
        raise ValueError(f"improvement_epsilon phải là số hữu hạn >= 0, nhận {eps!r}")
    return RouteLSParams(float(p), d["max_candidate_evals"], d["max_accepted_moves"], ops, lens,
                         d["acceptance"], d["weight_distribution"], float(eps))


# --------------------------------------------------------------------------- bước đi
def relocate(a: Sequence[int], b: Sequence[int], i: int, j: int) -> tuple[list[int], list[int]]:
    """Chuyển a[i] sang vị trí j của b (0 <= j <= len(b))."""
    if not (0 <= i < len(a) and 0 <= j <= len(b)):
        raise IndexError(f"relocate: i={i}, j={j} ngoài phạm vi ({len(a)}, {len(b)})")
    return list(a[:i]) + list(a[i + 1:]), list(b[:j]) + [a[i]] + list(b[j:])


def swap_between(a: Sequence[int], b: Sequence[int], i: int, j: int) -> tuple[list[int], list[int]]:
    """Đổi a[i] với b[j]."""
    if not (0 <= i < len(a) and 0 <= j < len(b)):
        raise IndexError(f"swap: i={i}, j={j} ngoài phạm vi ({len(a)}, {len(b)})")
    a2, b2 = list(a), list(b)
    a2[i], b2[j] = b[j], a[i]
    return a2, b2


def two_opt_star(a: Sequence[int], b: Sequence[int], i: int, j: int) -> tuple[list[int], list[int]]:
    """Đổi đuôi: a[:i] + b[j:] và b[:j] + a[i:] (0 <= i <= len(a), 0 <= j <= len(b))."""
    if not (0 <= i <= len(a) and 0 <= j <= len(b)):
        raise IndexError(f"two_opt_star: i={i}, j={j} ngoài phạm vi ({len(a)}, {len(b)})")
    return list(a[:i]) + list(b[j:]), list(b[:j]) + list(a[i:])


def _two_routes(n_routes: int, rng: np.random.Generator) -> tuple[int, int]:
    a = int(rng.integers(n_routes))
    b = int(rng.integers(n_routes - 1))
    return a, b + (b >= a)


def sample_move(op: str, routes: list[list[int]], rng: np.random.Generator,
                or_lengths: Sequence[int]) -> tuple[list[int], list[list[int]]] | None:
    """Bốc một bước đi. Trả (chỉ số các tuyến bị đổi, nội dung mới của chúng), None nếu không có bước nào."""
    m = len(routes)
    if op in INTER:
        if m < 2:
            return None
        a, b = _two_routes(m, rng)
        A, B = routes[a], routes[b]
        if op == "relocate":
            new = relocate(A, B, int(rng.integers(len(A))), int(rng.integers(len(B) + 1)))
        elif op == "swap":
            new = swap_between(A, B, int(rng.integers(len(A))), int(rng.integers(len(B))))
        else:
            new = two_opt_star(A, B, int(rng.integers(len(A) + 1)), int(rng.integers(len(B) + 1)))
        return [a, b], list(new)
    eligible = [k for k, r in enumerate(routes) if len(r) >= 2]
    if not eligible:
        return None
    k = eligible[int(rng.integers(len(eligible)))]
    r = routes[k]
    if op == "two_opt":
        new_r = two_opt(r, *_sample_two_opt(len(r), rng))
    else:
        mv = _sample_or_opt(len(r), or_lengths, rng)
        if mv is None:
            return None
        new_r = or_opt(r, *mv)
    return [k], [new_r]


# --------------------------------------------------------------------------- tìm kiếm
@dataclass
class RouteLSResult:
    routes: list[list[int]]
    detail: dict | None              # evaluate_routes_detail của bộ tuyến kết quả; None nếu không đổi gì
    attempts: int = 0
    accepted: int = 0
    weights: np.ndarray | None = None
    elapsed_s: float = 0.0
    history: list[dict] = field(default_factory=list)


def improve_routes(routes: Sequence[Sequence[int]], inst, rng: np.random.Generator,
                   params: Mapping | RouteLSParams, *, scales: Sequence[float] | None = None,
                   counters: LSCounters | None = None) -> RouteLSResult:
    """Cải thiện một bộ tuyến. Không sửa đầu vào. Không mở thêm xe, không vượt tải.

    Mỗi ứng viên (kể cả bị loại do vượt tải hoặc không đổi gì) tính một lần vào `max_candidate_evals`.
    """
    p = parse_route_ls_params(params)
    t0 = time.perf_counter()
    c = counters if counters is not None else LSCounters()
    eps = p.improvement_epsilon
    w = None
    if p.acceptance == "weighted":
        if scales is None:
            raise ValueError("acceptance='weighted' cần scales cố định")
        scales = np.asarray(scales, float)
        w = sample_ls_weights(rng, p.weight_distribution)          # MỘT lần mỗi lần gọi

    R = [list(r) for r in routes if len(r)]
    terms = [np.array(route_cost_terms(r, inst)) for r in R]
    loads = [float(inst.demand[r].sum()) for r in R]
    g = np.sum(terms, axis=0)
    res = RouteLSResult(R, None, weights=w)

    def better(new: np.ndarray, old: np.ndarray) -> bool:
        if p.acceptance == "pareto":
            return dominates(new, old, eps)
        return weighted_score(new, w, scales) < weighted_score(old, w, scales) - eps

    impossible: set[str] = set()
    while res.attempts < p.max_candidate_evals and res.accepted < p.max_accepted_moves:
        op = p.operators[int(rng.integers(len(p.operators)))]
        mv = sample_move(op, R, rng, p.or_opt_lengths)
        if mv is None:                         # toán tử này không có bước nào trên bộ tuyến hiện tại
            impossible.add(op)
            if impossible >= set(p.operators):
                break
            continue
        res.attempts += 1
        c.n_ls_candidate_evals += 1
        idx, new = mv
        if all(R[k] == r for k, r in zip(idx, new)):
            c.n_ls_rejected_no_improve += 1
            continue
        new_loads = [float(inst.demand[r].sum()) if r else 0.0 for r in new]
        if any(L > inst.capacity for L in new_loads):
            c.n_ls_rejected_feasibility += 1
            continue
        new_terms = [np.array(route_cost_terms(r, inst)) if r else np.zeros(3) for r in new]
        g_new = g - sum(terms[k] for k in idx) + sum(new_terms)
        if not better(g_new, g):
            c.n_ls_rejected_no_improve += 1
            continue
        res.history.append({"op": op, "before": g.tolist(), "after": g_new.tolist()})
        for k, r, L, t in zip(idx, new, new_loads, new_terms):
            R[k], loads[k], terms[k] = r, L, t
        keep = [k for k, r in enumerate(R) if r]           # tuyến rỗng = bớt một xe
        R, loads, terms = [R[k] for k in keep], [loads[k] for k in keep], [terms[k] for k in keep]
        g = g_new
        impossible.clear()
        res.accepted += 1
        c.n_ls_accepted += 1

    res.routes = R
    if res.accepted:
        res.detail = evaluate_routes_detail(R, inst)        # chấm chính thức, không dùng tổng cộng dồn
        c.n_real_model_evals += 1
    res.elapsed_s = time.perf_counter() - t0
    c.elapsed_s += res.elapsed_s
    return res


def flatten(routes: Sequence[Sequence[int]]) -> list[int]:
    return [c for r in routes for c in r]
