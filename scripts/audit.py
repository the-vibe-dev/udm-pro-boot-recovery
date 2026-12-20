"""Offline evidence checks for one UDM Pro. No serial, shell or network operations."""
import argparse
import json
from pathlib import Path
import re
import zlib

DATA = Path(__file__).resolve().parents[1] / "evidence"


def bootstrap(value):
    if not 0 <= value <= 0xffffffff:
        raise ValueError("Expected a 32-bit word")
    mode = value >> 12 & 3
    return {"bits_13_12": format(mode, "02b"),
            "mode": ["disabled", "I2C", "SPI slave", "I2C"][mode]}


def slot(raw):
    if len(raw) != 65536:
        raise ValueError("Expected a 64 KiB partition from this layout")
    body = raw[5:16384]
    return {"crc_valid": zlib.crc32(body) == int.from_bytes(raw[:4], "little"),
            "flag": raw[4], "used": body.index(b"\0\0") + 2 if b"\0\0" in body else None}


def compare(a, b):
    return {"first": slot(a), "second": slot(b),
            "same_record_payload": a[5:16384] == b[5:16384]}


def sequence():
    trial = json.loads((DATA / "trial.json").read_text())
    pattern = r"serdes wr (\d) (p\d+) (pma|pcs) (\w+) 7 0 (0x\w+)"
    return [m.groups() for row in trial if (m := re.fullmatch(pattern, row))]


def audit(text):
    # Compare one boot at a time. No raw log lines are printed.
    pattern = r"^SERDES (\d), (p\d+), (pma|pcs), reg\[(\w+)\]\[7:0\] <= (0x\w+)"
    got = re.findall(pattern, text, re.M)
    expected = sequence()
    def normalize(items):
        return [(g, p, bank, int(r, 16), int(v, 16)) for g,p,bank,r,v in items]
    markers = ["USB XHCI 1.00", "BOARD_READY", "Verifying Hash Integrity",
               "Starting kernel", "UDMPRO login:"]
    positions = [text.find(m) for m in markers]
    return {"preload_disabled": "I2C Preload Disabled!" in text,
            "xhci_missing": "XHCI host controller not found" in text,
            "serdes_count": len(got),
            "same_order_and_values": len(got) == 436 and normalize(got) == normalize(expected),
            "boot_markers_in_order": min(positions) >= 0 and positions == sorted(positions),
            "kernel_starts": text.count("Starting kernel"),
            "review": [s for s in ("Kernel panic", "bad CRC", "Synchronous Abort",
                       "Unknown command", "checksum failed", "Bad Data Hash") if s.lower() in text.lower()]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--log", type=Path)
    group.add_argument("--slots", type=Path, nargs=2)
    group.add_argument("--bootstrap", type=lambda s: int(s, 0))
    args = cli.parse_args()
    if args.log:
        result = audit(args.log.read_text(errors="replace"))
    elif args.slots:
        result = compare(*(p.read_bytes() for p in args.slots))
    else:
        result = bootstrap(args.bootstrap)
    print(json.dumps(result, indent=2))
