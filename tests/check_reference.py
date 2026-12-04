"""Check repeated readings against a reference and a workshop tolerance."""
import argparse
import math

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("reference", type=float)
p.add_argument("tolerance", type=float)
p.add_argument("readings", type=float, nargs="+")
a = p.parse_args()
if a.tolerance < 0 or not all(map(math.isfinite, [a.reference, a.tolerance, *a.readings])):
    p.error("finite values and nonnegative tolerance required")
errors = [abs(v-a.reference) for v in a.readings]
print("maximum absolute error", max(errors), "in reference units")
raise SystemExit(int(max(errors) > a.tolerance))
