"""SelfGraph turns every corpus passage into graph entities, relations and a cited passage in HydraDB."""
import asyncio, json, os, sys, time
from selfgraph import SelfGraph
from prove.common import load, make_store, passage_text

async def main():
    corpus, _, _ = load()
    g = SelfGraph(store=make_store(), namespace=os.environ.get("NAMESPACE", "twowiki"))
    t0 = time.time(); n_ent = 0
    sem = asyncio.Semaphore(int(os.environ.get("INGEST_CONCURRENCY", "1")))
    async def one(p):
        nonlocal n_ent
        async with sem:
            r = await g.insert.text(passage_text(p), source_id=p["id"])
            n_ent += len(r.entities)
    for i in range(0, len(corpus), 200):
        await asyncio.gather(*(one(p) for p in corpus[i:i+200]))
        print(f"  ingested {min(i+200, len(corpus))}/{len(corpus)} passages ({time.time()-t0:.0f}s)", flush=True)
    stats = {"passages": len(corpus), "entity_mentions": n_ent, "seconds": round(time.time() - t0, 1)}
    os.makedirs("results", exist_ok=True)
    json.dump(stats, open("results/ingest.json", "w"), indent=2)
    print(stats)
    await g.close()

asyncio.run(main())
