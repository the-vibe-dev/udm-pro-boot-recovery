"""Compare the recorded trial to token data without executing U-Boot commands."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "evidence"


def expand(data):
    # Restricted decoder for the five operation families in the recorded trial.
    tokens = " ".join(data["bl"+str(i)] for i in range(34)).split()
    for token in tokens:
        kind, rest = token[0], token[1:]
        if kind in "ps":
            bank = "pma" if kind == "p" else "pcs"
            yield f"serdes wr {rest[0]} p{rest[1:-5]} {bank} {int(rest[-5:-2])} 7 0 {hex(int(rest[-2:],16))}"
        elif kind == "w":
            yield f"mw.l {rest[:8]} {rest[8:]} 1"
        elif kind == "c":
            yield f"mw.l 08000004 {rest[8:]} 1 && cmp.l {rest[:8]} 08000004 1"
        elif kind == "m":
            yield "mii write 1d 1f e"
            yield f"mii write 1d 17 {rest[:4]}"
            yield f"mii write 1d 18 {rest[4:]}"
            yield "mii write 1d 15 3"
        elif token not in ("a","d","h","i","l","u","v"):
            raise ValueError("Unrecognized token")


def verify(data, trial):
    expected = [s for s in trial if s.startswith(("serdes wr ", "mw.l ", "mii write "))]
    actual = list(expand(data))
    if len(expected) != 662 or actual != expected:
        i = next((i for i,(x,y) in enumerate(zip(actual,expected)) if x != y),
                 min(len(actual),len(expected)))
        raise ValueError(f"Trial mismatch at index {i} or unexpected count")
    return len(expected)


if __name__ == "__main__":
    compact, trial = [json.loads((BASE/name).read_text()) for name in ("compact.json","trial.json")]
    print(verify(compact, trial), "register, compare and switch operations match in order")
