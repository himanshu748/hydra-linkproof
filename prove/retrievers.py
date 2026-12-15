"""Retrievers compared on the same passages: BM25, vector RAG, and SelfGraph over HydraDB."""
import os, re, time
import numpy as np

TOK = re.compile(r"[a-z0-9]+")
def toks(s):
    return TOK.findall(s.lower())


class BM25:
    name = "bm25"
    def __init__(self, corpus, text):
        from rank_bm25 import BM25Okapi
        self.ids = [p["id"] for p in corpus]
        self.bm = BM25Okapi([toks(text(p)) for p in corpus])
    def search(self, q, k):
        s = self.bm.get_scores(toks(q))
        idx = np.argsort(-s)[:k]
        return [self.ids[i] for i in idx], {}


class Vector:
    """Vector RAG. With EMBED_BASE_URL + EMBED_API_KEY + EMBED_MODEL set it uses that
    OpenAI-compatible embedding model; otherwise WordLlama (l2_supercat, 256-d), a dense
    embedding model whose weights ship inside its pip wheel, so the baseline runs offline."""
    def __init__(self, corpus, text):
        self.ids = [p["id"] for p in corpus]
        docs = [text(p) for p in corpus]
        if os.environ.get("EMBED_API_KEY"):
            self.name = "vector-" + os.environ["EMBED_MODEL"]
            self.M = self._api(docs)
            self.embed_q = lambda q: self._api([q])[0]
        else:
            from wordllama import WordLlama
            self.name = "vector-wordllama256"
            self.wl = WordLlama.load(disable_download=True)
            self.M = self._norm(self.wl.embed(docs))
            self.embed_q = lambda q: self._norm(self.wl.embed([q]))[0]
    @staticmethod
    def _norm(M):
        return M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)
    def _api(self, texts):
        from openai import OpenAI
        cli = OpenAI(base_url=os.environ["EMBED_BASE_URL"], api_key=os.environ["EMBED_API_KEY"])
        out = []
        for i in range(0, len(texts), 64):
            r = cli.embeddings.create(model=os.environ["EMBED_MODEL"], input=texts[i:i+64])
            out += [d.embedding for d in r.data]
        return self._norm(np.array(out))
    def search(self, q, k):
        s = self.M @ self.embed_q(q)
        idx = np.argsort(-s)[:k]
        return [self.ids[i] for i in idx], {}


class SelfGraphRetriever:
    """Seeds entities from the question, walks HydraDB relations, returns the cited passages."""
    name = "selfgraph-hydradb"
    def __init__(self, graph, corpus, depth=2):
        self.g, self.depth = graph, depth
        self.allowed = {p["id"] for p in corpus}
    async def search(self, q, k):
        r = await self.g.retrieve(q, depth=self.depth, budget_tokens=6000)
        ids = []
        for rec in r.context_records:
            if rec.kind == "passage" and rec.source_id not in ids and rec.source_id in self.allowed:
                ids.append(rec.source_id)
        path = {
            "seeds": [s.entity.name for s in r.seeds[:5] if s.entity],
            "relations": [rec.text for rec in r.context_records if rec.kind == "relation"][:8],
        }
        return ids[:k], path
