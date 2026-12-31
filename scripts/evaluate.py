"""Evaluate on transparent, fictional labelled examples. Not a general benchmark."""
import argparse, json, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from docuquery.service import DocumentService
from docuquery.store import Store

def run(semantic=False):
    root=Path(__file__).resolve().parents[1]
    cases=json.loads((root/"samples"/"evaluation.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        service=DocumentService(Store(Path(tmp)/"test.db"),"semantic" if semantic else "lite","hf" if semantic else "extractive")
        ws=service.create()["workspace"]
        service.upload(ws,"Research_Handbook.pdf",(root/"samples"/"Research_Handbook.pdf").read_bytes())
        rows=[]
        for case in cases:
            result=service.ask(ws,case["question"],None,3)
            ranks=[i+1 for i,s in enumerate(result["sources"]) if s["page"]==case["page"]]
            rows.append({"question":case["question"],"expected_page":case["page"],
                         "rank":min(ranks) if ranks else None,
                         "answer":result["answer"],"answer_contains_expected":case["answer"].lower() in result["answer"].lower(),
                         "engine":result["retrieval"], "answer_mode":result["answer_mode"],"latency_ms":result["latency_ms"]})
        n=len(rows)
        metrics={"cases":n,"recall@3":sum(r["rank"] is not None for r in rows)/n,
                 "mrr@3":sum(1/r["rank"] if r["rank"] else 0 for r in rows)/n,
                 "answer_contains_expected":sum(r["answer_contains_expected"] for r in rows)/n,
                 "mean_latency_ms":round(sum(r["latency_ms"] for r in rows)/n),
                 "note":"Small synthetic demonstration only; answer containment is not Exact Match or token F1.",
                 "results":rows}
        print(json.dumps(metrics,indent=2))
        return metrics
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--semantic",action="store_true")
    parser.add_argument("--output",help="Optional JSON report file")
    args=parser.parse_args()
    report=run(args.semantic)
    if args.output:
        Path(args.output).write_text(json.dumps(report,indent=2),encoding="utf-8")
