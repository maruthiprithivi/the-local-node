"""BL-0214 stage 1: the 60 warm LLM calls (one per intent, first phrasing), concurrency <= 4, recorded to JSONL with finish_reason, tokens, seconds.
Both cache arms replay these recorded answers (stage 2, tools/rcache_live.py), so the model is called 60 times, not 120.
Env: CTXLAYER_LLM_URL (chat completions), CTXLAYER_LLM_MODEL. Optional TEMP_FILE: a file holding the latest model-host max temp in C; no new call starts at >= 75."""
import json, os, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WL = Path(__file__).resolve().parents[1] / "workload" / "paraphrases.json"
out, maxc = Path(sys.argv[1]), 4
url, model = os.environ["CTXLAYER_LLM_URL"], os.environ["CTXLAYER_LLM_MODEL"]
tf = os.environ.get("TEMP_FILE"); deadline = float(os.environ.get("DEADLINE_EPOCH", "0"))
d = json.loads(WL.read_text()); assert d["status"] == "frozen"
items = [(i["intent"], i["questions"][0]) for i in d["intents"]]
lock = threading.Lock(); st = {"inflight": 0, "peak": 0, "calls": 0, "done": 0}

def temp():
    try: return float(Path(tf).read_text().strip())
    except Exception: return 0.0

def call(it):
    intent, q = it
    while tf and temp() >= 75: time.sleep(10)
    if deadline and time.time() > deadline: return {"intent": intent, "q": q, "error": "past deadline, not called"}
    with lock:
        st["inflight"] += 1; st["peak"] = max(st["peak"], st["inflight"]); st["calls"] += 1
    body = {"model": model, "messages": [{"role": "user", "content": q}], "temperature": 0.0, "seed": 7, "max_tokens": 200,
            "chat_template_kwargs": {"enable_thinking": False}}  # call 1 (thinking on) spent all 200 tokens in reasoning: finish_reason=length, empty content
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.time(); t1 = time.perf_counter()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=600))
        ch = r["choices"][0]
        row = {"intent": intent, "q": q, "answer": ch["message"].get("content"), "finish_reason": ch.get("finish_reason"),
               "tokens": r["usage"]["completion_tokens"], "prompt_tokens": r["usage"].get("prompt_tokens"), "seconds": time.perf_counter() - t1,
               "reasoning": bool(ch["message"].get("reasoning_content") or ch["message"].get("reasoning"))}
    except Exception as e:
        row = {"intent": intent, "q": q, "error": repr(e)[:300], "seconds": time.perf_counter() - t1}
    row["t_start"] = t0
    with lock:
        st["inflight"] -= 1; st["done"] += 1
        Path(str(out) + ".progress").write_text(json.dumps({**st, "total": len(items), "ts": time.time()}))
    return row

rows = [call(items[0])]
a = rows[0].get("answer")
if "error" in rows[0] or not a or not a.strip():
    out.write_text(json.dumps(rows[0]) + "\n"); print("STOP: first call bad", {k: v for k, v in rows[0].items() if k != "answer"}); sys.exit(2)
with ThreadPoolExecutor(maxc) as ex: rows += list(ex.map(call, items[1:]))
with open(out, "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
Path(str(out) + ".summary").write_text(json.dumps({**st, "errors": sum("error" in r for r in rows), "empty": sum(1 for r in rows if "error" not in r and not (r.get("answer") or "").strip()),
    "finish": {k: sum(r.get("finish_reason") == k for r in rows) for k in {r.get("finish_reason") for r in rows}}}))
print("done", st)
