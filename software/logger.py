"""Record one kiln and scale per process. One new evidence segment per start."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

GENESIS = "0" * 64


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(row):
    return hashlib.sha256(encode(row).encode("utf-8")).hexdigest()


def verified(path, head=None):
    previous = GENESIS
    count = 0
    with path.open(encoding="utf-8") as stream:
        for count, line in enumerate(stream, 1):
            if not line.endswith("\n"):
                raise ValueError(f"incomplete line {count}")
            row = json.loads(line)
            stored = row.pop("record_hash")
            if row["seq"] != count or row["prev_hash"] != previous or digest(row) != stored:
                raise ValueError(f"chain mismatch at row {count}")
            previous = stored
            yield dict(row, record_hash=stored)
    if not count or (head is not None and head != previous):
        raise ValueError("empty segment or final hash differs from checkpoint")


class Sensors:
    def __init__(self, raw):
        import board
        import digitalio
        import adafruit_max31855

        bus = board.SPI()
        self.core, self.burner = [
            adafruit_max31855.MAX31855(bus, digitalio.DigitalInOut(pin))
            for pin in (board.D5, board.D6)
        ]
        self.raw = raw

    def read(self):
        values = []
        for fn in (lambda: self.core.temperature, lambda: self.burner.temperature,
                   lambda: int(self.raw.read_text().strip())):
            try:
                value = fn()
                values.append(value if math.isfinite(value) else None)
            except (RuntimeError, ValueError, OSError):
                values.append(None)
        return values


def run(args):
    if not args.demo and (args.raw is None or args.zero is None or args.span is None):
        raise ValueError("device mode requires --raw, --zero and --span")
    if args.demo:
        args.zero, args.span = 0, 1000
    if not all(map(math.isfinite, (args.zero, args.span))) or args.span == 0:
        raise ValueError("invalid scale calibration")
    sensors = None if args.demo else Sensors(args.raw)
    segment = str(uuid4())
    previous = GENESIS
    seq = 0
    deadline = time.monotonic()
    start = deadline
    last_tick = last_wall = None
    with args.file.open("x", encoding="utf-8", newline="\n") as stream:
        try:
            while args.count is None or seq < args.count:
                time.sleep(max(0, deadline - time.monotonic()))
                tick = time.monotonic()
                wall = time.time()
                seq += 1
                core, burner, raw = ((440 if seq % 3 == 1 else 510, 690, 12500)
                                     if args.demo else sensors.read())
                flags = [f"{name}_fault" for name, v in
                         (("core", core), ("afterburner", burner), ("scale", raw)) if v is None]
                if core is not None and core < 450:
                    flags.append("core_below_450")
                if last_tick is None:
                    flags.append("segment_start")
                else:
                    elapsed = tick - last_tick
                    if elapsed > 1.5 * args.interval:
                        flags.append("gap")
                    if abs(wall - last_wall - elapsed) > 1:
                        flags.append("clock_step")
                row = dict(seq=seq, segment=segment, batch=args.batch, kiln=args.kiln,
                           source="synthetic" if args.demo else "device",
                           utc=datetime.fromtimestamp(wall, timezone.utc).isoformat(),
                           elapsed_s=round(tick-start, 6), interval_s=args.interval,
                           core_C=core, afterburner_C=burner, raw_counts=raw,
                           scale_kg=None if raw is None else (raw-args.zero)/args.span,
                           zero_counts=args.zero, counts_per_kg=args.span, flags=flags,
                           prev_hash=previous)
                previous = digest(row)
                stream.write(encode(dict(row, record_hash=previous)) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                last_tick, last_wall = tick, wall
                deadline += args.interval
                while deadline <= time.monotonic():
                    deadline += args.interval
        except KeyboardInterrupt:
            pass
    print(f"{seq} rows  {previous}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd", required=True)
    log = cmds.add_parser("record")
    log.add_argument("file", type=Path)
    for key in ("kiln", "batch"):
        log.add_argument("--" + key, required=True)
    log.add_argument("--demo", action="store_true")
    log.add_argument("--raw", type=Path, help="HX711 Linux IIO channel A raw attribute")
    log.add_argument("--zero", type=float)
    log.add_argument("--span", type=float, help="signed counts per kg")
    log.add_argument("--interval", type=float, default=5)
    log.add_argument("--count", type=int)
    for cmd in ("verify", "csv"):
        p = cmds.add_parser(cmd)
        p.add_argument("file", type=Path)
        p.add_argument("--head", help="independently retained final SHA-256")
    args = parser.parse_args()
    if args.cmd == "record":
        if not math.isfinite(args.interval) or args.interval < 0.05 or (args.count is not None and args.count < 1):
            parser.error("use interval >= 0.05 seconds and positive count")
        run(args)
    else:
        writer = None
        for row in verified(args.file, args.head):
            if args.cmd == "csv":
                if writer is None:
                    writer = csv.DictWriter(sys.stdout, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(dict(row, flags=encode(row["flags"])))
        if args.cmd == "verify":
            print(row["seq"], row["record_hash"])


if __name__ == "__main__":
    main()
