"""speed_model.depart_rule = latest_feasible: mỗi tuyến rời kho muộn nhất mà đến khách đầu không sau ETa,
nhưng không sớm hơn depart_time. Ba nơi (decoder, split_capacity_time, dp_split) phải dùng cùng giờ rời."""
import copy

import numpy as np
import pytest

from src import decoder
from src.decoder import evaluate_routes_detail, split, split_capacity_time
from src.improvements import dp_split as dps
from src.improvements.dp_split import objective_scales, route_cost_terms, split_dp
from src.instance import load_config, load_instance
from src.speed import latest_departure, route_start, travel

CFG0 = load_config()


def cfg_rule(rule, **kw):
    cfg = copy.deepcopy(CFG0)
    cfg["speed_model"].update(type="time_dependent", depart_rule=rule, **kw)
    return cfg


def case29(rule="latest_feasible", n=29):
    return load_instance("case29", n, cfg_rule(rule))


def rand_perm(rng, n):
    return rng.permutation(np.arange(1, n + 1)).tolist()


# ------------------------------------------------------------ giờ rời
def test_default_rule_is_fixed_and_constant_rejects_latest():
    assert CFG0["speed_model"]["depart_rule"] == "fixed"
    cfg = copy.deepcopy(CFG0)
    cfg["speed_model"]["depart_rule"] = "latest_feasible"           # type vẫn là constant
    with pytest.raises(ValueError, match="time_dependent"):
        load_instance("case29", 29, cfg)
    with pytest.raises(ValueError, match="depart_rule"):
        load_instance("case29", 29, cfg_rule("whenever"))


def test_fixed_rule_always_depart_time():
    inst = case29("fixed")
    assert all(route_start(c, inst) == inst.depart_time for c in range(1, 30))


def test_inverse_travel_hits_target_across_bins():
    """latest_departure là nghịch đảo của travel: rời lúc đó thì đến đúng giờ mục tiêu, kể cả chặng vắt qua ô."""
    inst = case29()
    rng = np.random.default_rng(0)
    n_cross = 0
    for _ in range(300):
        i, j = rng.choice(30, 2, replace=False)
        target = rng.uniform(420, 900)
        t0 = latest_departure(i, j, target, inst)
        arrive, _, segs = travel(i, j, t0, inst)
        assert arrive == pytest.approx(target, abs=1e-9)
        n_cross += len(segs) > 1
    assert n_cross > 50, "test vô nghĩa nếu hiếm chặng vắt qua ô"


def test_latest_departure_hand_computed():
    """Chặng 5 km phải đến 8:00 đúng (phút 480). Ô 7:45-8:00 có v = 23.125 km/h (xem test_time_speed).
    15 phút trước 480 đi được 23.125 * 15 / 60 = 5.78125 km >= 5 km, nên nằm gọn trong ô:
    rời lúc 480 - 5 / 23.125 * 60 = 480 - 12.972972... = 467.027027... phút."""
    from tests.test_time_speed import toy_two_nodes
    inst = toy_two_nodes(5.0)
    inst.params["speed_profile"] = __import__("src.speed", fromlist=["build_profile"]).build_profile(
        cfg_rule("latest_feasible"), "case29")
    assert latest_departure(0, 1, 480.0, inst) == pytest.approx(480 - 5 / 23.125 * 60, abs=1e-9)
    assert latest_departure(0, 1, 480.0, inst) == pytest.approx(467.027027027, abs=1e-8)
    # 8:05 (485): 5 phút ở ô 8:00-8:15 (22.25 km/h) = 1.8541666 km, còn 3.1458333 km ở ô 7:45-8:00 (23.125)
    t = 485 - 5.0 - 3.1458333333333335 / 23.125 * 60
    assert latest_departure(0, 1, 485.0, inst) == pytest.approx(t, abs=1e-9)


def test_latest_departure_monotone_in_target_fifo():
    inst = case29()
    rng = np.random.default_rng(1)
    for _ in range(200):
        i, j = rng.choice(30, 2, replace=False)
        targets = np.sort(rng.uniform(400, 1000, 6))
        dep = [latest_departure(i, j, a, inst) for a in targets]
        assert all(b >= a - 1e-9 for a, b in zip(dep, dep[1:]))


def test_never_earlier_than_depart_time_and_never_early_arrival():
    inst = case29()
    assert inst.depart_time == 360.0
    n_late_start = 0
    for c in range(1, 30):
        t0 = route_start(c, inst)
        assert t0 >= inst.depart_time
        arrive = travel(0, c, t0, inst)[0]
        eta = inst.tw_expected[c, 0]
        if arrive > eta + 1e-9:                       # không kịp đến ETa dù rời đúng depart_time
            assert t0 == inst.depart_time
        else:                                         # khả thi: đến đúng ETa, không sớm
            assert arrive == pytest.approx(eta, abs=1e-9)
        n_late_start += t0 > inst.depart_time
    assert n_late_start > 0, "test vô nghĩa nếu không khách nào làm xe rời muộn"


def test_infeasible_first_customer_departs_at_depart_time():
    """Khách có ETa quá gần: dù rời 6:00 vẫn đến sau ETa thì rời đúng 6:00 (không rời sớm hơn)."""
    inst = case29()
    inst.tw_expected[5, 0] = inst.depart_time + 1.0       # quá gần để kịp
    inst.tw_expected[5, 1] = inst.tw_expected[5, 1] + 1000
    assert travel(0, 5, inst.depart_time, inst)[0] > inst.tw_expected[5, 0]
    assert route_start(5, inst) == inst.depart_time


def test_first_customer_of_each_route_not_early_on_random_solutions():
    inst = case29()
    rng = np.random.default_rng(2)
    for _ in range(30):
        d = decoder.evaluate_detail(rand_perm(rng, 29), inst)
        for r, t0 in zip(d["routes"], d["route_departures"]):
            first = r[0]
            assert t0 >= inst.depart_time
            assert d["arrival_times"][first] >= inst.tw_expected[first, 0] - 1e-9     # không đến sớm


def test_latest_feasible_changes_departures_but_fixed_does_not():
    perm = rand_perm(np.random.default_rng(3), 29)
    fixed, late = case29("fixed"), case29()
    a, b = decoder.evaluate_detail(perm, fixed), decoder.evaluate_detail(perm, late)
    assert set(a["route_departures"]) == {360.0}
    assert max(b["route_departures"]) > 360.0
    assert b["early_min"] <= a["early_min"] + 1e-9        # bớt (hoặc hết) thời gian đến sớm


# ------------------------------------------------------------ ba nơi dùng cùng giờ rời
class Recorder:
    def __init__(self, monkeypatch, module):
        self.calls, real = [], module.travel
        monkeypatch.setattr(module, "travel", lambda i, j, t, inst: self._rec(real, i, j, t, inst))

    def _rec(self, real, i, j, t, inst):
        out = real(i, j, t, inst)
        self.calls.append((i, j, t, out[0]))
        return out


def test_split_capacity_time_uses_same_arrivals_as_evaluate(monkeypatch):
    inst = case29()
    rng = np.random.default_rng(4)
    for _ in range(25):
        perm = rand_perm(rng, 29)
        rec = Recorder(monkeypatch, decoder)
        routes = split_capacity_time(perm, inst)
        used = {j: a for _, j, _, a in rec.calls}         # lời gọi cuối cùng có đích c = lúc nhận c vào tuyến
        monkeypatch.undo()
        arr = evaluate_routes_detail(routes, inst)["arrival_times"]
        for c in perm:
            assert used[c] == arr[c], f"khách {c}"


def test_dp_state_equals_decoder_arrivals_and_terms():
    inst = case29()
    rng = np.random.default_rng(5)
    for _ in range(15):
        routes = split(rand_perm(rng, 29), inst)
        d = evaluate_routes_detail(routes, inst)
        t = np.sum([route_cost_terms(r, inst) for r in routes], axis=0)
        assert np.allclose(t, [d["f1"], d["f2"], 1 - d["f3"]], rtol=1e-9, atol=1e-9)
        for r in routes:
            st = dps._RouteState(inst)
            for c in r:
                st.append(c)
                assert st.t == max(d["arrival_times"][c], inst.tw_expected[c, 0]) + inst.service_time[c]


def test_route_departure_independent_of_other_routes():
    """Giờ rời của một tuyến chỉ phụ thuộc khách đầu: cắt khác đi ở phần còn lại không đổi nó."""
    inst = case29()
    tail = [[c] for c in range(5, 30)]
    a = evaluate_routes_detail([[1, 2], [3, 4]] + tail, inst)
    b = evaluate_routes_detail([[1, 2], [3], [4]] + tail, inst)
    assert a["route_departures"][:2] == b["route_departures"][:2] == [route_start(1, inst), route_start(3, inst)]
    assert a["route_departures"][2:] == b["route_departures"][3:]
    assert b["route_departures"][2] == route_start(4, inst)


# ------------------------------------------------------------ dp_split vẫn tối ưu
def official_scalar(routes, inst, w, sc):
    d = evaluate_routes_detail(routes, inst)
    return float(np.dot(w, np.array([d["f1"], d["f2"], 1 - d["f3"]]) / sc))


def brute_force_official(perm, inst, w, sc):
    n, best = len(perm), float("inf")
    for mask in range(1 << (n - 1)):
        routes, cur = [], [perm[0]]
        for k in range(1, n):
            if mask >> (k - 1) & 1:
                routes.append(cur)
                cur = []
            cur.append(perm[k])
        routes.append(cur)
        if any(inst.demand[r].sum() > inst.capacity for r in routes):
            continue
        best = min(best, official_scalar(routes, inst, w, sc))
    return best


@pytest.mark.parametrize("n", [6, 7, 8])
def test_dp_equals_brute_force_latest_feasible(n):
    inst = case29(n=n)
    rng = np.random.default_rng(20 + n)
    sc = objective_scales(inst)
    ws = [np.array(x, float) for x in ([1, 0, 0], [0, 1, 0], [0, 0, 1])] + [rng.dirichlet([1, 1, 1]) for _ in range(3)]
    for w in ws:
        perm = rand_perm(rng, n)
        got = official_scalar(split_dp(perm, inst, w, sc), inst, w, sc)
        assert got == pytest.approx(brute_force_official(perm, inst, w, sc), rel=1e-9, abs=1e-9)
