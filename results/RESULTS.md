# Results

2WikiMultihopQA dev (HippoRAG 1000-question sample), store: HydraDB, first 100 questions, 2000 passages in the shared corpus. LLM reader: not configured.

| method | recall@2 | recall@5 | answer_in_top5 | retrieval_ms_p50 | retrieval_cost_usd_per_q |
|---|---|---|---|---|---|
| bm25 | 0.5425 | 0.645 | 0.55 | 2.7 | 0.0 |
| vector-wordllama256 | 0.45 | 0.565 | 0.46 | 0.1 | 0.0 |
| selfgraph-hydradb | 0.6025 | 0.6825 | 0.54 | 49056.0 | 0.0 |
