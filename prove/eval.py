"""Rerun every number: retrieval recall on the gold supporting passages, latency and cost per
question, and (when an LLM is configured) answer EM/F1 with the same LLM for every retriever."""
import asyncio, json, os, statistics, time
from selfgraph import SelfGraph
from prove.common import KS, load, make_store, passage_text, recall_at, em, f1, normalize
from prove.retrievers import BM25, Vector, SelfGraphRetriever
from prove import reader

K_CTX = int(os.environ.get("K_CTX", "5"))
CONCURRENCY = int(os.environ.get("GRAPH_CONCURRENCY", "4"))


async def search_all(r, qs):
    """Graph queries run CONCURRENCY at a time (HydraDB serves them in parallel); latency is
    measured per question under that load. Baselines run one at a time in process."""
    sem, out, done = asyncio.Semaphore(CONCURRENCY), [None] * len(qs), 0
    async def one(i, q):
        nonlocal done
        async with sem:
            t0 = time.perf_counter()
            res = r.search(q["question"], max(KS))
            ids, path = await res if asyncio.iscoroutine(res) else res
            out[i] = (ids, path, time.perf_counter() - t0)
            done += 1
            if done % 10 == 0:
                print(f"  {r.name}: {done}/{len(qs)}", flush=True)
    await asyncio.gather(*(one(i, q) for i, q in enumerate(qs)))
    return out

async def run():
    corpus, qs, _ = load()
    byid = {p["id"]: p for p in corpus}
    g = SelfGraph(store=make_store(), namespace=os.environ.get("NAMESPACE", "twowiki"))
    rets = [BM25(corpus, passage_text), Vector(corpus, passage_text), SelfGraphRetriever(g, corpus)]
    os.makedirs("results", exist_ok=True)
    summary = {"benchmark": "2WikiMultihopQA dev (HippoRAG 1000-question sample), store: " + ("SQLite (debug)" if os.environ.get("SQLITE_FALLBACK") == "1" else "HydraDB"),
               "n_questions": len(qs), "corpus_passages": len(corpus), "llm": reader.model_name(), "methods": {}}
    for r in rets:
        rows, lat = [], []
        hits = await search_all(r, qs)
        for q, (ids, path, secs) in zip(qs, hits):
            lat.append(secs)
            titles = [byid[i]["title"] for i in ids]
            row = {"id": q["_id"], "question": q["question"], "gold": q["answer"], "gold_titles": q["gold_titles"],
                   "sources": [{"id": i, "title": byid[i]["title"]} for i in ids], "path": path}
            for k in KS:
                row[f"recall@{k}"] = recall_at(titles, q["gold_titles"], k)
            ctx = " ".join(passage_text(byid[i]) for i in ids[:K_CTX])
            row["answer_in_context"] = float(normalize(q["answer"]) in normalize(ctx))
            if reader.enabled():
                t1 = time.perf_counter()
                ans, usage = reader.answer(q["question"], [byid[i] for i in ids[:K_CTX]])
                row.update(answer=ans, em=em(ans, q["answer"]), f1=f1(ans, q["answer"]),
                           llm_seconds=time.perf_counter() - t1, **usage)
            rows.append(row)
        with open(f"results/answers_{r.name}.jsonl", "w") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        m = {f"recall@{k}": round(statistics.mean(x[f"recall@{k}"] for x in rows), 4) for k in KS}
        m[f"answer_in_top{K_CTX}"] = round(statistics.mean(x["answer_in_context"] for x in rows), 4)
        m["retrieval_ms_p50"] = round(1000 * statistics.median(lat), 1)
        m["retrieval_cost_usd_per_q"] = 0.0
        if reader.enabled():
            m["em"] = round(statistics.mean(x["em"] for x in rows), 4)
            m["f1"] = round(statistics.mean(x["f1"] for x in rows), 4)
            m["llm_cost_usd_per_q"] = round(statistics.mean(x["cost_usd"] for x in rows), 6)
            m["end_to_end_s_p50"] = round(statistics.median(l + x["llm_seconds"] for l, x in zip(lat, rows)), 3)
        summary["methods"][r.name] = m
        print(r.name, m, flush=True)
    json.dump(summary, open("results/summary.json", "w"), indent=2)
    await g.close()

asyncio.run(run())
