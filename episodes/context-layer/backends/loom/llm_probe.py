"""One unscored probe that the local-LLM path is wired: write three facts, memory.ask a question, record answer,
abstain flag and latency. Not part of the JML scoring. Prints one JSON object."""
import json, os, sys, time, uuid
sys.path.insert(0, "/harness")
from ctxlayer.loom_adapter import Loom
os.environ["CTXLAYER_LOOM_ISOLATION"] = "shared"
a = Loom(); a.setup()
a.write("P1", ["Mira Okafor joined the support team in March.", "Mira Okafor moved to finance in June.",
               "The ticket_queue access was revoked when Mira moved to finance."])
t0 = time.time()
try:
    r = a._call("memory.ask", {"agent": "*", "query": "Which team is Mira Okafor on now, and when did she move?"})
    res = {"ok": True, "latency_s": round(time.time() - t0, 1), "keys": sorted(r.keys()),
           "answer": r.get("answer"), "abstain": r.get("abstain"), "sources": len(r.get("sources") or r.get("citations") or [])}
except Exception as e:
    res = {"ok": False, "latency_s": round(time.time() - t0, 1), "error": str(e)[:400]}
print(json.dumps(res, indent=1))
