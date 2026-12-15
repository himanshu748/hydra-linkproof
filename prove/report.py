"""Render results/summary.json into results/RESULTS.md and the static explorer in docs/."""
import json, html, os

S = json.load(open("results/summary.json"))
names = list(S["methods"])
cols = [c for c in ["recall@2", "recall@5", "answer_in_top5", "em", "f1", "retrieval_ms_p50",
                    "retrieval_cost_usd_per_q", "llm_cost_usd_per_q", "end_to_end_s_p50"]
        if any(c in S["methods"][n] for n in names)]
lines = [f"# Results\n\n{S['benchmark']}, first {S['n_questions']} questions, "
         f"{S['corpus_passages']} passages in the shared corpus. LLM reader: {S['llm'] or 'not configured'}.\n",
         "| method | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
for n in names:
    m = S["methods"][n]
    lines.append(f"| {n} | " + " | ".join(str(m.get(c, "")) for c in cols) + " |")
open("results/RESULTS.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

rows = {}
for n in names:
    for line in open(f"results/answers_{n}.jsonl"):
        r = json.loads(line)
        rows.setdefault(r["id"], {"q": r["question"], "gold": r["gold"], "gold_titles": r["gold_titles"]})[n] = {
            "sources": [s["title"] for s in r["sources"]], "r5": r["recall@5"], "path": r.get("path", {})}
os.makedirs("docs", exist_ok=True)
data = json.dumps({"summary": S, "rows": list(rows.values()), "cols": cols})
page = open("prove/explorer.html").read().replace("__DATA__", data.replace("</", "<\\/"))
open("docs/index.html", "w").write(page)
