"""Pass/fail check of one logged segment against the limits in protocols/limits.md.

    python3 software/check_run.py K01-B017-20261217T080000Z.jsonl
    python3 software/check_run.py LOG.jsonl --head "$WITNESSED_HASH"

Exit code 0 = every limit met, 1 = at least one failed. The chain is verified first; a broken
or edited log fails outright. Coverage and faults are judged over the whole segment, so run it
on the bench hour or on a witnessed operating window.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logger import verified  # noqa: E402

MIN_VALID_SHARE = 0.99   # rows with both temperatures and the scale read
MAX_GAPS = 0             # rows flagged gap (more than 1.5 cadences since the last row)
MAX_CLOCK_STEPS = 0      # rows flagged clock_step (wall clock jumped by more than 1 s)


def check(path, head=None):
    try:
        rows = list(verified(Path(path), head))
    except (ValueError, KeyError, OSError) as error:
        return [("FAIL", "hash chain", str(error), "verifies end to end")]
    flags = [set(r["flags"]) for r in rows]
    valid = sum(not f & {"core_fault", "afterburner_fault", "scale_fault"} for f in flags)
    gaps = sum("gap" in f for f in flags)
    steps = sum("clock_step" in f for f in flags)
    share = valid / len(rows)
    return [
        ("PASS", "hash chain", f"{len(rows)} rows", "verifies end to end"),
        ("PASS" if share >= MIN_VALID_SHARE else "FAIL", "rows with all three readings",
         f"{share:.1%}", f">= {MIN_VALID_SHARE:.0%}"),
        ("PASS" if gaps <= MAX_GAPS else "FAIL", "gaps", str(gaps), f"<= {MAX_GAPS}"),
        ("PASS" if steps <= MAX_CLOCK_STEPS else "FAIL", "clock steps", str(steps), f"<= {MAX_CLOCK_STEPS}"),
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file")
    parser.add_argument("--head", help="independently retained final SHA-256")
    args = parser.parse_args(argv)
    results = check(args.file, args.head)
    for status, name, value, limit in results:
        print(f"{status}  {name}: {value}  (limit {limit})")
    failed = sum(r[0] == "FAIL" for r in results)
    print("RESULT: " + ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
