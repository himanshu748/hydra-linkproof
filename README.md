# hydra-linkproof

**Who is connected to whom, with the path to prove it.** An entry for *Prove It: the HydraDB Hackathon*.

SelfGraph turns every passage into entities, relations and a cited source in a **HydraDB** graph. A question is answered by walking that graph from the entities it names, so every answer comes back with its **path** (seed entities and the relations walked) and its **sources** (the passages, by id and title). We compare it with **BM25** and **vector RAG** on exactly the same passages.

Industry: **news and intel / compliance due diligence.** The questions are relationship chains ("When did Lothair II's mother die?", "Who is the father of the director of film X?"): the same shape as checking a person's relatives and close associates in KYC/PEP screening or tracing links in an investigation. A vector index finds passages that *look like* the question; it cannot follow "mother of" to a second document that never mentions the person you started from. A graph can.

## Results

__RESULTS__

What the columns mean:
- **recall@2 / recall@5**: share of the gold supporting passages (from the benchmark's `supporting_facts`) found in the top 2 / top 5 passages. Multi-hop questions need 2 to 4 passages each, so this is the number that decides whether any reader can answer.
- **answer_in_top5**: share of questions whose gold answer string appears in the top 5 passages (a reader-free accuracy ceiling).
- **retrieval_ms_p50**: median retrieval latency per question on one laptop-class container (HydraDB node on the same machine).
- **cost per question**: retrieval is $0 for all three methods (no API calls: SelfGraph extraction is its deterministic regex tier, vector RAG uses a local embedding model).

__HONEST__

## How it works

```
passages ──SelfGraph insert.text──▶ HydraDB (entities, relations, cited passages)
question ──BM25 seed match on entities──▶ graph walk (depth 2) ──▶ passages + path
```

- `prove/ingest.py`: `SelfGraph(store=HydraDBStore(...)).insert.text(passage, source_id=...)` for all 6,119 passages.
- `prove/retrievers.py`: `BM25`, `Vector` (WordLlama `l2_supercat` 256-d dense embeddings, weights shipped inside its pip wheel, or any OpenAI-compatible embedding model via `EMBED_BASE_URL`, `EMBED_API_KEY`, `EMBED_MODEL`), and `SelfGraphRetriever` (`graph.retrieve(question, depth=2)`).
- `prove/eval.py`: runs all three on the same questions and passages, writes `results/summary.json` and one `results/answers_<method>.jsonl` per method, where every line holds the question, the gold answer, the ranked sources and (for the graph) the path.
- `prove/reader.py`: the same LLM reads the top 5 passages of every method when `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` are set (plus `LLM_USD_PER_MTOK_IN/OUT` for cost); `make eval` then adds EM, F1, LLM cost per question and end-to-end latency columns.
- `docs/index.html`: the hosted explorer. Every question, each method's ranked sources (gold passages in green) and the graph path.

## Rerun every number

```bash
make setup      # venv + selfgraph (from github.com/hydra-db/selfgraph) + baselines
make data       # 2WikiMultihopQA files from the HippoRAG release, sha256 printed
make eval       # starts a local HydraDB node, ingests if needed, runs all methods, writes results/
```

`make hydradb` starts the node with `graph-node` on your PATH (or `GRAPH_NODE_BIN`), else the published `ghcr.io/hydra-db/hydradb` image. Set `N_QUESTIONS` to change the slice (default 200). Optional LLM reader:

```bash
LLM_BASE_URL=https://api.example.com/v1 LLM_API_KEY=... LLM_MODEL=... \
LLM_USD_PER_MTOK_IN=0.1 LLM_USD_PER_MTOK_OUT=0.4 make eval
```

## Benchmark

[2WikiMultihopQA](https://github.com/Alab-NII/2wikimultihop) (Ho et al., COLING 2020): real Wikipedia passages, gold answers and gold supporting facts. The official test split's labels are not public, so we use the official **dev** split through the fixed 1,000-question sample and 6,119-passage corpus that HippoRAG (Gutiérrez et al., NeurIPS 2024) published, and evaluate the **first 200 questions** against the **whole 6,119-passage corpus** (all methods share it). The slice is first-N, not cherry-picked; `N_QUESTIONS=1000 make eval` runs all of them.

## Go to market

**Who needs it.** Compliance analysts doing KYC, enhanced due diligence and PEP (politically exposed person) screening at banks, fintechs, crypto exchanges and payment companies; investigative journalists and OSINT teams. Their core question is a chain: who are this person's relatives and close associates, what do they control, and where does each link come from. Today that is manual searching plus a spreadsheet, and a wrong or unsourced link is an audit finding.

**Why a graph and not RAG.** Regulators and editors ask *how do you know*. Every answer here is a path through named relations with the source passage for each hop, and SelfGraph versions facts, so a relation that stopped being true (a resigned director, a divorced spouse) is retired, not silently mixed in. Vector RAG returns similar-looking text with no path.

**Would they pay.** Yes, the budget already exists: screening and due-diligence tooling is bought per seat and per check. Plan: per-seat analyst workspace plus a per-entity-check API priced below the cost of an analyst hour, sold first to mid-size fintechs and payment companies that run EDD but cannot afford enterprise data vendors; self-hosted HydraDB for teams whose data cannot leave their cloud.

## Credits

Built on [HydraDB](https://github.com/hydra-db/hydradb) and [SelfGraph](https://github.com/hydra-db/selfgraph). Data: 2WikiMultihopQA via the [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) release. MIT licensed.
