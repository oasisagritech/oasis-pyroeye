"""Monte Carlo checks of PyroEye's temperature evidence: the field protocol's reference check at
450 degC (tests/check_reference.py) and the step-5 coverage review near the 450 degC line.

    python sim/kiln_mc.py               # 2,000 trials per setting, seconds
    python sim/kiln_mc.py --runs 10000

Kiln behaviour and part tolerances are assumptions (see sim/README.md); nothing here is measured.
"""
import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
THRESHOLD_C = 450.0                   # logger.py core_below_450; protocol step 4
CADENCE_S = 5.0                       # protocol step 5

# NIST ITS-90 type K, reference junction at 0 degC (mV). The MAX31855 converts with a fixed
# 41.276 uV/degC, so its reading at each temperature is emf / 0.041276.
K_TABLE_C = np.array([0, 100, 200, 300, 400, 450, 500, 600, 700, 750, 800])
K_TABLE_MV = np.array([0, 4.096, 8.138, 12.209, 16.397, 18.516, 20.644, 24.905, 29.129, 31.213, 33.275])


def max31855_linear(temp_c):
    """What the chip reports for a perfect probe (cold junction ignored)."""
    return np.interp(temp_c, K_TABLE_C, K_TABLE_MV) / 0.041276


def probe_class2_u(temp_c):
    """IEC 60584 class 2 tolerance for type K: +-2.5 degC or +-0.0075|t|, whichever is larger."""
    return max(2.5, 0.0075 * abs(temp_c))


def probe_class1_u(temp_c):
    """IEC 60584 class 1 tolerance for type K: +-1.5 degC or +-0.004|t|, whichever is larger."""
    return max(1.5, 0.004 * abs(temp_c))


def reference_check_pass(rng, tolerance_c, runs, ref_c=450.0, conv_u=2.0, ref_u=0.5, repeats=3,
                         extra_offset_c=0.0, probe_u=probe_class2_u):
    """Share of in-specification channels (class 2 probe, MAX31855 within +-2 degC, dry block
    within +-0.5 degC) that pass `check_reference.py ref tolerance r1 r2 r3`."""
    probe = rng.uniform(-1, 1, runs) * probe_u(ref_c)
    conv = rng.uniform(-conv_u, conv_u, runs)
    block = rng.uniform(-ref_u, ref_u, runs)
    true = ref_c + block                                  # the block is not exactly at its setting
    reading = max31855_linear(true)[:, None] + (probe + conv + extra_offset_c)[:, None] \
        + rng.normal(0, 0.15, (runs, repeats))
    reading = np.round(reading * 4) / 4
    return float(np.mean(np.abs(reading - ref_c).max(axis=1) <= tolerance_c))


def kiln_hour(rng):
    """True core temperature each second through one hour of the operating window."""
    t = np.arange(3600)
    base = rng.uniform(452, 520)
    wander = np.cumsum(rng.normal(0, 0.4, 3600))
    wander -= np.linspace(0, wander[-1], 3600)            # keep the hour centred on base
    temp = base + 0.5 * wander
    for start in rng.choice(3400, size=rng.integers(2, 6), replace=False):   # charging dips
        length, depth = rng.integers(20, 120), rng.uniform(15, 40)
        temp[start:start + length] -= depth * np.sin(np.linspace(0, np.pi, length))
    return t, temp


def spans(valid_above, cadence):
    """Step 5: elapsed time between successive valid readings at or above the threshold, broken
    at any reading below it. Returns (total covered seconds, longest span seconds)."""
    total = longest = run = 0.0
    for prev, cur in zip(valid_above[:-1], valid_above[1:]):
        if prev and cur:
            run += cadence
            total += cadence
            longest = max(longest, run)
        else:
            run = 0.0
    return total, longest


def coverage_error(rng, runs, offset_u):
    """Covered time and longest span from 5 s readings with a fixed channel error, versus the truth
    at 1 s resolution."""
    out = {"covered_error_pct": [], "longest_error_pct": [], "missed_dips": 0, "dips": 0}
    for _ in range(runs):
        t, temp = kiln_hour(rng)
        true_cov, true_long = spans(temp >= THRESHOLD_C, 1.0)
        offset = rng.uniform(-offset_u, offset_u)
        idx = np.arange(0, 3600, int(CADENCE_S))
        meas = np.round((max31855_linear(temp[idx]) + offset) * 4) / 4
        cov, long_ = spans(meas >= THRESHOLD_C, CADENCE_S)
        if true_cov:
            out["covered_error_pct"].append((cov / true_cov - 1) * 100)
        if true_long:
            out["longest_error_pct"].append((long_ / true_long - 1) * 100)
        # a dip below the line that no 5 s sample sees
        below = temp < THRESHOLD_C
        edges = np.flatnonzero(np.diff(below.astype(int)) == 1) + 1
        for e in edges:
            end = e + np.argmax(~below[e:]) if (~below[e:]).any() else 3600
            out["dips"] += 1
            out["missed_dips"] += not (meas[(idx >= e) & (idx < end)] < THRESHOLD_C).any()
    c, l = np.array(out["covered_error_pct"]), np.array(out["longest_error_pct"])
    return {"covered_mean_abs_error_pct": float(np.abs(c).mean()), "covered_p90_abs_error_pct": float(np.quantile(np.abs(c), 0.9)),
            "longest_span_mean_abs_error_pct": float(np.abs(l).mean()),
            "dips_below_450_not_seen": out["missed_dips"] / max(1, out["dips"])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--runs", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261208)
    parser.add_argument("--output", type=Path, default=HERE / "results" / "kiln_mc.json")
    args = parser.parse_args(argv)
    rng = np.random.default_rng(args.seed)
    report = {"note": "Predicted from assumed kiln behaviour and part tolerances; not measured.",
              "runs": args.runs, "seed": args.seed, "linearisation_error_c": {}, "reference_check": {}, "coverage": {}}
    print("MAX31855 linear conversion versus the NIST type K table (perfect probe)")
    for c in (400, 450, 500, 600, 700, 750):
        e = float(max31855_linear(c) - c)
        report["linearisation_error_c"][str(c)] = e
        print(f"  {c} degC reads {e:+.1f} degC")
    print("\nReference check at 450 degC, 3 repeats, share passing")
    for tol in (3.0, 4.0, 5.0, 6.0, 8.0):
        good = reference_check_pass(rng, tol, args.runs)
        bad = reference_check_pass(rng, tol, args.runs, extra_offset_c=8.0)
        good1 = reference_check_pass(rng, tol, args.runs, probe_u=probe_class1_u)
        report["reference_check"][f"tolerance {tol:.0f}"] = {"in_spec_pass": good, "8C_off_pass": bad,
                                                             "class1_probe_pass": good1}
        print(f"  tolerance {tol:3.0f} degC   in-specification channel {good:5.0%}   with a class 1 probe {good1:5.0%}"
              f"   channel 8 degC off {bad:5.0%}")
    print("\nStep-5 coverage from 5 s readings versus the truth (1 s), one operating hour")
    for name, u in (("perfect channel", 0.0), ("after a passed 3 degC reference check", 3.0),
                    ("in-specification, unchecked (+-5.4 degC)", 5.375)):
        r = coverage_error(rng, max(50, args.runs // 10), u)
        report["coverage"][name] = r
        print(f"  {name:42s} covered time |err| {r['covered_mean_abs_error_pct']:5.1f}% (p90 {r['covered_p90_abs_error_pct']:5.1f}%)"
              f"   longest span |err| {r['longest_span_mean_abs_error_pct']:5.1f}%   dips not seen {r['dips_below_450_not_seen']:4.0%}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nwrote {args.output}")
    return report


if __name__ == "__main__":
    main()
