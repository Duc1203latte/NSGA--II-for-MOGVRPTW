"""Ví dụ làm tay: đi một tuyến của case29 theo vận tốc phụ thuộc giờ, in từng chặng (giờ rời, giờ đến, các đoạn
vận tốc, km, kg CO2) và đối chiếu tổng với decoder.

    python -m scripts.tv4_time_speed_example [--seed 0] [--route 0]
"""
from __future__ import annotations
import argparse
import copy
import numpy as np
from src.decoder import evaluate_routes_detail, split
from src.instance import load_config, load_instance
from src.speed import travel

def hhmm(t: float) -> str:
    h, m = divmod(t % 1440.0, 60.0)
    return f"{int(h):02d}:{m:05.2f}"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--route", type=int, default=0)
    args = ap.parse_args()
    cfg = copy.deepcopy(load_config())
    cfg["speed_model"]["type"] = "time_dependent"
    inst = load_instance("case29", 29, cfg)
    perm = np.random.default_rng(args.seed).permutation(np.arange(1, 30)).tolist()
    routes = split(perm, inst)
    d = evaluate_routes_detail(routes, inst)
    r = routes[args.route]
    print(f"case29, hoán vị seed {args.seed}, {len(routes)} tuyến; in tuyến {args.route}: 0 -> {' -> '.join(map(str, r))} -> 0")
    print(f"xe rời kho lúc {hhmm(inst.depart_time)} ({inst.depart_time:.0f} phút)\n")
    t, prev, tot_kg, tot_km = inst.depart_time, 0, 0.0, 0.0
    stops = list(r) + [0]
    for c in stops:
        arrive, kg, segs = travel(prev, c, t, inst)
        km = inst.dist[prev, c]
        label = f"{prev:>2} -> {c:<2}" + ("(kho)" if c == 0 else "     ")
        print(f"chặng {label} rời {hhmm(t)}  đến {hhmm(arrive)}  {km:6.2f} km  {kg:7.3f} kg CO2")
        for a, b, v, k in segs:
            print(f"      đoạn {hhmm(a)} -> {hhmm(b)}  v = {v:6.3f} km/h  {k:6.3f} km")
        tot_kg, tot_km = tot_kg + kg, tot_km + km
        if c:
            et, lt = inst.tw_expected[c]
            start = max(arrive, et)
            print(f"      khung giờ [{hhmm(et)}, {hhmm(lt)}]: " + (f"đến sớm {et - arrive:.2f} phút, chờ" if arrive < et
                  else "đúng khung" if arrive <= lt else f"muộn {arrive - lt:.2f} phút")
                  + f"; dỡ hàng {inst.service_time[c]:.0f} phút, rời {hhmm(start + inst.service_time[c])}")
            t = start + inst.service_time[c]
        prev = c
    print(f"\ntuyến: {tot_km:.2f} km, {tot_kg:.3f} kg CO2 "
          f"(trung bình {1000 * tot_kg / tot_km:.0f} g/km; vận tốc hằng 40 km/h sẽ là 679 g/km)")
    print(f"decoder cả lời giải: f2 = {d['f2']:.3f} kg, {d['total_km']:.2f} km, {len(routes)} tuyến")
    # đối chiếu: cộng khí thải của mọi tuyến bằng travel() phải ra đúng f2 của decoder
    total = 0.0
    for rt in routes:
        t, prev = inst.depart_time, 0
        for c in list(rt) + [0]:
            arrive, kg, _ = travel(prev, c, t, inst)
            total += kg
            if c:
                t = max(arrive, inst.tw_expected[c, 0]) + inst.service_time[c]
            prev = c
    print(f"cộng lại bằng travel() qua mọi tuyến: {total:.6f} kg; khớp decoder: {abs(total - d['f2']) < 1e-9}")

if __name__ == "__main__":
    main()
