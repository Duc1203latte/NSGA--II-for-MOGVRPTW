"""TV3 làm thêm: lai ghép giữ nguyên tuyến, BCRC (best cost route crossover, Ombuki và cộng sự 2006).

bcrc(p1, p2): cắt p1 thành các tuyến bằng decoder.split, chọn ngẫu nhiên một tuyến của p2, bỏ các khách của
tuyến đó khỏi các tuyến của p1, rồi chèn lại từng khách (theo thứ tự ngẫu nhiên) vào vị trí làm tăng quãng đường
ít nhất mà không vượt tải trọng; không chỗ nào chứa được thì mở tuyến mới. Các tuyến còn lại của p1 giữ nguyên
thứ tự khách. Con là hoán vị nối các tuyến lại, nên decoder cắt lại như mọi cá thể khác (với split_rule
capacity_time có thể cắt khác bộ tuyến vừa dựng, nhưng thứ tự khách trong mỗi tuyến vẫn được giữ).

Bật bằng improvements.route_crossover; route_crossover_params.p_route là xác suất một cặp ghép dùng BCRC thay cho
toán tử nsga2.crossover (OX). Tắt cờ thì không gọi module này và không bốc thêm số ngẫu nhiên.
"""
from __future__ import annotations
import numpy as np
from src.decoder import split
from src.instance import Instance


def bcrc(p1: np.ndarray, p2: np.ndarray, rng: np.random.Generator, inst: Instance) -> np.ndarray:
    donor = split(p2.tolist(), inst)
    removed = donor[rng.integers(len(donor))]
    gone = set(removed)
    routes = [r for r in ([c for c in route if c not in gone] for route in split(p1.tolist(), inst)) if r]
    loads = [float(inst.demand[r].sum()) for r in routes]
    # ponytail: chèn theo quãng đường, không xét khung giờ; decoder chấm F4/f3 sau. Thêm chi phí khung giờ
    # vào delta nếu thí nghiệm cho thấy cần.
    for c in rng.permutation(removed).tolist():
        best = None                                           # (tăng quãng đường, tuyến, vị trí)
        for k, r in enumerate(routes):
            if loads[k] + inst.demand[c] > inst.capacity:
                continue
            a, b = np.array([0] + r), np.array(r + [0])       # các cạnh (a, b) của tuyến, kể cả kho
            delta = inst.dist[a, c] + inst.dist[c, b] - inst.dist[a, b]
            j = int(np.argmin(delta))
            if best is None or delta[j] < best[0]:
                best = (delta[j], k, j)
        if best is None:
            routes.append([c])
            loads.append(float(inst.demand[c]))
        else:
            routes[best[1]].insert(best[2], c)
            loads[best[1]] += inst.demand[c]
    return np.array([c for r in routes for c in r], dtype=p1.dtype)


def check_params(params: dict) -> None:
    if not 0.0 <= params["p_route"] <= 1.0:
        raise ValueError(f"route_crossover_params.p_route = {params['p_route']!r}, phải trong [0, 1]")
