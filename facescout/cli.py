"""FaceScout CLI.

  python -m facescout.cli run --case FS-2026-001 --seeds seeds.txt --allow localhost:8765 \
      --reference fixtures/reference/ref.jpg --out output
  python -m facescout.cli decide --db output/facescout.db --face 3 --decision review --note "plausible"
  python -m facescout.cli report --case FS-2026-001 --out output
"""
import argparse
import json
import os

from . import db as D
from . import pipeline, report, collect as C


def _read_seeds(path):
    with open(path) as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def _case_meta(out):
    try:
        with open(os.path.join(out, "case.json")) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def main(argv=None):
    p = argparse.ArgumentParser(prog="facescout")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="collect -> hash/dedupe -> detect -> score -> report")
    r.add_argument("--case", required=True)
    r.add_argument("--seeds", required=True, help="text file: one approved URL per line")
    r.add_argument("--allow", nargs="+", required=True, help="approved hosts, e.g. localhost:8765")
    r.add_argument("--reference", required=True, help="staged/consented reference photo")
    r.add_argument("--out", default="output")
    r.add_argument("--threshold", type=float, default=0.35)
    r.add_argument("--hypothesis", default="")

    d = sub.add_parser("decide", help="record an analyst decision on a face")
    d.add_argument("--db", required=True)
    d.add_argument("--face", type=int, required=True)
    d.add_argument("--decision", required=True, choices=D.DECISIONS)
    d.add_argument("--note", default="")

    g = sub.add_parser("report", help="regenerate the HTML report from the database")
    g.add_argument("--case", required=True)
    g.add_argument("--out", default="output")
    g.add_argument("--threshold", type=float, default=0.35)

    a = p.parse_args(argv)
    if a.cmd == "run":
        os.makedirs(a.out, exist_ok=True)
        db = D.connect(os.path.join(a.out, "facescout.db"))
        with open(os.path.join(a.out, "case.json"), "w") as f:
            json.dump({"case_id": a.case, "hypothesis": a.hypothesis}, f)
        cs = C.collect(db, a.case, _read_seeds(a.seeds), set(a.allow), os.path.join(a.out, "assets"))
        print("collect:", cs)
        ps = pipeline.analyze(db, a.reference, a.out, a.threshold)
        print("analyze:", ps)
        path = report.build_report(db, a.case, os.path.join(a.out, "report.html"),
                                   os.path.join(a.out, "annotated"), a.threshold,
                                   {"hypothesis": a.hypothesis})
        print("report:", path)
    elif a.cmd == "decide":
        db = D.connect(a.db)
        D.set_decision(db, a.face, a.decision, a.note)
        print("recorded")
    elif a.cmd == "report":
        db = D.connect(os.path.join(a.out, "facescout.db"))
        path = report.build_report(db, a.case, os.path.join(a.out, "report.html"),
                                   os.path.join(a.out, "annotated"), a.threshold, _case_meta(a.out))
        print("report:", path)


if __name__ == "__main__":
    main()
