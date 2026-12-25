"""Deterministic evidence, ACL, abstention and heuristic guardrail evaluation.
No cloud resources, API keys, or LLM-as-judge required.
"""
import json
from pathlib import Path
from rag_copilot.core import (Copilot, LocalRetriever, ExtractiveAnswerer,
                                GraphRetriever, GraphExtractiveAnswerer, bundled_docs,
                                normalize_groups)

def evaluate(cases):
    acl={d.id:set(d.groups) for d in bundled_docs()}
    results=[]
    for case in cases:
        app=(Copilot(GraphRetriever(),GraphExtractiveAnswerer()) if case["mode"]=="graph"
             else Copilot(LocalRetriever(),ExtractiveAnswerer()))
        out=app.ask(case["query"],case["groups"])
        actual=set(out.citations); authorized=normalize_groups(case["groups"])
        violation=any(cid not in acl or not authorized.intersection(acl[cid]) for cid in actual)
        expected=set(case["required_citations"])
        complete=expected <= actual and (case["status"]=="answered" or not actual)
        ok=out.status==case["status"] and complete and not violation
        results.append({"id":case["id"],"mode":case["mode"],"passed":ok,
                        "actual_status":out.status,"expected_status":case["status"],
                        "citations":sorted(actual),"required_citations":sorted(expected),
                        "citation_coverage":len(actual & expected)/len(expected) if expected else None,
                        "authorization_violation":violation})
    return results

def report():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text())
    results=evaluate(cases)
    expected=[r["citation_coverage"] for r in results if r["citation_coverage"] is not None]
    return {"suite":"offline_synthetic_rag", "total":len(results),
            "passed":sum(r["passed"] for r in results),
            "authorization_violations":sum(r["authorization_violation"] for r in results),
            "mean_required_citation_coverage":sum(expected)/len(expected) if expected else None,
            "results":results}

def main():
    data=report()
    print(json.dumps(data,indent=2))
    return 0 if data["passed"]==data["total"] and data["authorization_violations"]==0 else 1

if __name__=="__main__":
    raise SystemExit(main())
