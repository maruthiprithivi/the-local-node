"""Draft the paraphrase set with the local model (localhost:18001). Output is a DRAFT; a reviewer reviews and edits before it is committed as workload."""
import json, sys, urllib.request, time
URL = "http://localhost:18001/v1/chat/completions"
MODEL = "qwen3.8-27b-nvfp4"
THEMES = [
 ("jml-access", 12, "questions an employee or admin asks an assistant about who can access which internal system (ticket queue, support KB, ledger read, expense review, deploy console, build logs) in a made-up company called Example Co, when people join, move teams or leave. Use only generic names; mention no specific person, so the same question applies to anyone."),
 ("jml-agents", 12, "questions about non-human identities at Example Co: AI agents, MCP servers and skills, who owns them, what tools they may call, and what happens to them when their owner leaves."),
 ("jml-process", 12, "questions about the joiner/mover/leaver process at Example Co: how long revocation takes, how to check that access was removed, who approves access, how to read back what an assistant remembers."),
 ("course-faq", 12, "frequently asked questions from learners of a hands-on course about running AI memory and context-layer tools locally: hardware needed, how to reproduce a run, how to pin versions, why synthetic data is used, how results are scored."),
 ("course-ops", 12, "frequently asked questions about running the course's test harness: what a trap probe is, what a read-back check is, how the cache or database is reset between runs, how to see raw results."),
]
def call(theme, n, desc, seed):
    p = (f"Write {n} distinct intents. For each intent write exactly 5 differently worded versions of the SAME question "
         f"(different vocabulary and sentence shape, same meaning, same answer). Topic: {desc} "
         "Each version is one sentence ending in a question mark. Do not invent real people or real companies. "
         "Return ONLY JSON: a list of objects {\"intent\": short-slug, \"questions\": [5 strings]}. No prose, no markdown fences.")
    body = {"model": MODEL, "messages": [{"role": "user", "content": p}], "temperature": 0.7, "seed": seed, "max_tokens": 6000,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    return r["choices"][0]["message"]["content"], r["usage"]
out = []
for theme, n, desc in THEMES:
    txt, u = call(theme, n, desc, 7)
    txt = txt.strip()
    if txt.startswith("```"): txt = txt.strip("`").split("\n", 1)[1].rsplit("```", 1)[0]
    try: items = json.loads(txt)
    except Exception as e:
        print("PARSE FAIL", theme, e, txt[:200], file=sys.stderr); continue
    for it in items: out.append({"theme": theme, **it})
    print(theme, len(items), u, file=sys.stderr)
json.dump(out, open("paraphrases_draft.json", "w"), indent=1)
print(len(out), "intents", sum(len(i["questions"]) for i in out), "questions")
