"""Test TV2 (làm thêm): local search trên bộ tuyến, src/improvements/route_ls.py và RouteLSHook."""
import copy
import dataclasses

import numpy as np
import pytest

from src.decoder import evaluate_detail, evaluate_routes_detail
from src.instance import load_config, load_instance
from src.improvements import route_ls as rlm
from src.improvements.local_search import LSCounters, dominates, to_min_vector, weighted_score
from src.improvements.route_ls import (
    OPERATORS, flatten, improve_routes, parse_route_ls_params, relocate, sample_move, swap_between,
    two_opt_star,
)
from src.improvements.tv2_hooks import RouteLSHook, reference_scales

CFG = load_config()
RP = CFG["improvements"]["route_ls_params"]
INSTANCES = [("C102", 25), ("R201", 50), ("RC201", 100), ("case29", 29)]


class CountingRng:
    def __init__(self, seed):
        self.rng, self.calls = np.random.default_rng(seed), []

    def __getattr__(self, name):
        fn = getattr(self.rng, name)

        def w(*a, **k):
            self.calls.append(name)
            return fn(*a, **k)
        return w


def P(**kw):
    return {**RP, **kw}


def routes_of(inst, seed):
    perm = np.random.default_rng(seed).permutation(np.arange(1, inst.n + 1)).tolist()
    return evaluate_detail(perm, inst)["routes"]


def scales_of(inst):
    return reference_scales(inst, lambda p: evaluate_detail(p, inst))


def is_partition(routes, n):
    return sorted(c for r in routes for c in r) == list(range(1, n + 1)) and all(routes)


# ------------------------------------------------------------------ toán tử
def test_relocate_swap_two_opt_star_examples():
    a, b = [1, 2, 3], [4, 5]
    assert relocate(a, b, 1, 0) == ([1, 3], [2, 4, 5])
    assert relocate(a, b, 0, 2) == ([2, 3], [4, 5, 1])
    assert swap_between(a, b, 2, 0) == ([1, 2, 4], [3, 5])
    assert two_opt_star(a, b, 1, 1) == ([1, 5], [4, 2, 3])
    assert two_opt_star(a, b, 3, 0) == ([1, 2, 3, 4, 5], [])          # gộp hai tuyến
    assert two_opt_star(a, b, 0, 2) == ([], [4, 5, 1, 2, 3])
    assert a == [1, 2, 3] and b == [4, 5]                              # không sửa đầu vào


@pytest.mark.parametrize("fn,args", [(relocate, (3, 0)), (relocate, (0, 3)), (swap_between, (0, 2)),
                                     (swap_between, (-1, 0)), (two_opt_star, (4, 0)),
                                     (two_opt_star, (0, -1))])
def test_operator_bounds(fn, args):
    with pytest.raises(IndexError):
        fn([1, 2, 3], [4, 5], *args)


@pytest.mark.parametrize("op", OPERATORS)
def test_sampled_moves_keep_customers(op):
    rng = np.random.default_rng(0)
    routes = [[1, 2, 3], [4], [5, 6, 7, 8]]
    for _ in range(300):
        mv = sample_move(op, routes, rng, (1, 2, 3))
        assert mv is not None
        idx, new = mv
        old = sorted(c for k in idx for c in routes[k])
        assert sorted(c for r in new for c in r) == old               # chỉ chia lại khách giữa các tuyến đó
        assert len(idx) == (2 if op in rlm.INTER else 1) and len(set(idx)) == len(idx)


def test_no_move_possible_cases():
    rng = np.random.default_rng(0)
    for op in rlm.INTER:
        assert sample_move(op, [[1, 2, 3]], rng, (1,)) is None        # một tuyến: không có bước giữa xe
    for op in rlm.INTRA:
        assert sample_move(op, [[1], [2]], rng, (1,)) is None         # mọi tuyến 1 khách


# ------------------------------------------------------------------ tham số
@pytest.mark.parametrize("bad", [{"p_ls": 2}, {"max_candidate_evals": 0}, {"max_accepted_moves": 1.5},
                                 {"operators": []}, {"operators": ["or_opt", "or_opt"]},
                                 {"operators": ["three_opt"]}, {"or_opt_lengths": [4]},
                                 {"acceptance": "x"}, {"weight_distribution": "beta"},
                                 {"improvement_epsilon": -1}, {"foo": 1}])
def test_bad_params(bad):
    with pytest.raises(ValueError):
        parse_route_ls_params(P(**bad))


def test_config_defaults_off():
    imp = CFG["improvements"]
    assert imp["route_ls"] is False and imp["final_ls"] is False
    assert parse_route_ls_params(RP).operators == ("relocate", "swap", "two_opt_star")
    parse_route_ls_params(imp["final_ls_params"])


def test_weighted_needs_scales():
    inst = load_instance("C102", 25)
    with pytest.raises(ValueError):
        improve_routes(routes_of(inst, 0), inst, np.random.default_rng(0), P())


# ------------------------------------------------------------------ đúng đắn
@pytest.mark.parametrize("name,n", INSTANCES)
@pytest.mark.parametrize("acceptance", ["weighted", "pareto"])
@pytest.mark.parametrize("ops", [list(rlm.INTER), list(OPERATORS)])
def test_improve_routes_valid_monotone_exact(name, n, acceptance, ops):
    inst = load_instance(name, n)
    sc = scales_of(inst)
    rng = np.random.default_rng(1)
    total_acc = 0
    for seed in range(4):
        routes = routes_of(inst, seed)
        snap = copy.deepcopy(routes)
        d0 = evaluate_routes_detail(routes, inst)
        r = improve_routes(routes, inst, rng, P(acceptance=acceptance, operators=ops,
                                                max_candidate_evals=80, max_accepted_moves=20),
                           scales=sc)
        assert routes == snap                                           # không sửa đầu vào
        assert is_partition(r.routes, n)
        assert all(inst.demand[x].sum() <= inst.capacity for x in r.routes)
        assert len(r.routes) <= len(routes)                             # không mở thêm xe
        total_acc += r.accepted
        if r.accepted == 0:
            assert r.detail is None
            continue
        fresh = evaluate_routes_detail(r.routes, inst)                  # chấm lại độc lập
        assert r.detail["f1"] == fresh["f1"] and r.detail["routes"] == r.routes
        g0, g1 = to_min_vector(d0), to_min_vector(fresh)
        # tổng cộng dồn theo tuyến khớp chấm đầy đủ
        assert np.allclose(r.history[-1]["after"], g1, rtol=1e-9, atol=1e-9)
        assert np.allclose(r.history[0]["before"], g0, rtol=1e-9, atol=1e-9)
        for h in r.history:
            if acceptance == "pareto":
                assert dominates(h["after"], h["before"], 1e-10)
            else:
                assert weighted_score(h["after"], r.weights, sc) < weighted_score(h["before"], r.weights, sc)
        if acceptance == "pareto":
            assert dominates(g1, g0)
        else:
            assert weighted_score(g1, r.weights, sc) < weighted_score(g0, r.weights, sc)
    assert total_acc > 0                                                # test không rỗng


def test_route_count_can_drop_and_fleet_never_worsens():
    inst = load_instance("C102", 25)
    sc = scales_of(inst)
    rng = np.random.default_rng(3)
    dropped = False
    for seed in range(20):
        routes = routes_of(inst, seed)
        r = improve_routes(routes, inst, rng, P(max_candidate_evals=200, max_accepted_moves=50), scales=sc)
        assert len(r.routes) <= len(routes)
        dropped |= len(r.routes) < len(routes)
    assert dropped                                                      # relocate/2-opt* gộp được tuyến


def test_capacity_rejections_counted():
    base = load_instance("C102", 25)
    inst = dataclasses.replace(base, capacity=float(base.demand.max()) * 1.5)   # tải chật: nhiều bước vượt tải
    routes = evaluate_detail(list(range(1, 26)), inst)["routes"]
    c = LSCounters()
    r = improve_routes(routes, inst, np.random.default_rng(0), P(max_candidate_evals=200),
                       scales=scales_of(inst), counters=c)
    assert c.n_ls_rejected_feasibility > 0
    assert all(inst.demand[x].sum() <= inst.capacity for x in r.routes)


def test_caps_and_counters():
    inst = load_instance("RC201", 100)
    sc = scales_of(inst)
    for cap_e, cap_a in [(1, 5), (30, 1), (500, 7)]:
        c = LSCounters()
        r = improve_routes(routes_of(inst, 2), inst, np.random.default_rng(4),
                           P(max_candidate_evals=cap_e, max_accepted_moves=cap_a), scales=sc, counters=c)
        assert r.attempts <= cap_e and r.accepted <= cap_a
        assert c.n_ls_candidate_evals == r.attempts
        assert c.n_ls_accepted + c.n_ls_rejected_feasibility + c.n_ls_rejected_no_improve == r.attempts
        assert c.n_real_model_evals == (1 if r.accepted else 0)


def test_single_route_terminates():
    inst = load_instance("C102", 25)
    r = improve_routes([list(range(1, 6))], dataclasses.replace(inst, n=5), np.random.default_rng(0),
                       P(acceptance="pareto"))
    assert r.attempts == 0 and r.routes == [[1, 2, 3, 4, 5]]


def test_reproducible_and_weights_once():
    inst = load_instance("R201", 50)
    sc = scales_of(inst)
    outs = []
    for _ in range(2):
        rng = np.random.default_rng(9)
        r = improve_routes(routes_of(inst, 1), inst, rng, P(max_candidate_evals=60), scales=sc)
        outs.append((r.routes, r.history, rng.bit_generator.state))
    assert outs[0] == outs[1]
    crng = CountingRng(1)
    improve_routes(routes_of(inst, 1), inst, crng, P(max_candidate_evals=60), scales=sc)
    assert crng.calls.count("dirichlet") == 1 and crng.calls[0] == "dirichlet"


def test_no_global_rng(monkeypatch):
    inst = load_instance("C102", 25)
    routes = routes_of(inst, 0)
    monkeypatch.setattr(np.random, "default_rng", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    r = improve_routes(routes, inst, np.random.Generator(np.random.PCG64(0)), P(acceptance="pareto"))
    assert r.attempts > 0
    assert not hasattr(rlm, "random")


# ------------------------------------------------------------------ hook
def test_hook_p_zero_one_draw_no_decode():
    inst = load_instance("C102", 25)
    calls = []
    hook = RouteLSHook.from_config(P(p_ls=0.0), inst, lambda p, m: calls.append(1) or evaluate_detail(p, inst))
    calls.clear()                                                       # bỏ các lần chấm để tính scales
    crng = CountingRng(0)
    perm = list(range(25, 0, -1))
    assert hook(perm, crng) == (perm, None, None)
    assert crng.calls == ["random"] and calls == []


def test_hook_triggered_returns_routes_consistent_with_perm():
    inst = load_instance("RC201", 100)
    hook = RouteLSHook.from_config(P(p_ls=1.0), inst, lambda p, m: evaluate_detail(p, inst))
    rng = np.random.default_rng(0)
    got = 0
    for _ in range(10):
        perm = rng.permutation(np.arange(1, 101)).tolist()
        out, routes, d = hook(perm, rng)
        assert d is not None
        if routes is None:                                              # không bước nào được nhận
            assert out == perm and d["f1"] == evaluate_detail(perm, inst)["f1"]
        else:
            got += 1
            assert flatten(routes) == out and d["routes"] == routes
            assert d["f1"] == evaluate_routes_detail(routes, inst)["f1"]
    assert got > 0 and hook.counters.n_ls_triggered == 10
