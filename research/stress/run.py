"""Run the simulated unseen-shop bench: for each mutation -> build the split -> run_all -> score, and print a table against the original.

    python -m research.stress.run <train set> <out folder> --train-out <train DB folder> --shops biz_101 biz_120 [--llm] [--tag rules]
The original ('goc') is run the same way (same shops, same column-name dictionary) for a fair comparison.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
from collections import Counter

import pandas as pd

from datamate.loader import llm
from research.stress.mutate import MUTATIONS, make_split
from research.stress.score import score_split


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("train_root")
    ap.add_argument("out_root")
    ap.add_argument("--train-out", default="../solve data/train")
    ap.add_argument("--shops", nargs="+", required=True)
    ap.add_argument("--muts", nargs="*", default=list(MUTATIONS))
    ap.add_argument("--tag", default="rules", help="name of the run (folder out_<tag>)")
    ap.add_argument("--llm", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="reuse splits that were already built")
    a = ap.parse_args()
    rows = []
    for mut in a.muts:
        t0 = time.time()
        dst = os.path.join(a.out_root, mut)
        # mutation.json is written last: only when it exists is the split surely complete
        if not (a.reuse and os.path.exists(os.path.join(dst, "mutation.json"))):
            make_split(a.train_root, a.train_out, a.out_root, mut, a.shops)
        out = os.path.join(dst, f"out_{a.tag}")
        if a.llm:          # if the LLM dies midway the pipeline silently runs as rules only: stop rather than record false numbers
            llm._post("/v1/models", None, 30)
        cmd = [sys.executable, "-m", "datamate.run_all", os.path.join(dst, "data"), "--out", out, "--skip-tables"]
        if a.llm:
            cmd.append("--llm")
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            print(f"{mut}: run_all lỗi\n{r.stderr[-1500:]}", flush=True)
            continue
        if a.llm:
            n_err = sum(str(x).startswith("LLM lỗi") for f in glob.glob(os.path.join(out, mut, "*", "_mapping.csv"))
                        for x in pd.read_csv(f)["note"].dropna())
            if n_err:
                sys.exit(f"{mut}: {n_err} lời gọi LLM lỗi, kết quả không hợp lệ -> dừng")
        res = score_split(dst, os.path.join(out, mut))
        tot = sum(res.values(), Counter())
        rows.append({"mut": mut, **{k: tot[k] for k in ("dung", "sai", "trong")},
                     "per_shop": {s: dict(c) for s, c in res.items()}})
        print(f"{mut:<22} đúng {tot['dung']:>5}  sai {tot['sai']:>4}  trống {tot['trong']:>4}  "
              f"({time.time() - t0:.0f}s)", flush=True)
    with open(os.path.join(a.out_root, f"result_{a.tag}.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
