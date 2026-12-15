"""Shared helpers: data loading, gold labels, store factory, metrics."""
import ast, json, os, re, string, logging, warnings
from collections import Counter

DATA = os.environ.get("DATA_DIR", "data")
N_QUESTIONS = int(os.environ.get("N_QUESTIONS", "200"))
# The HippoRAG corpus is ordered by question, so the first 2,000 passages hold every context passage
# (gold + distractors) of the first 272 questions. All methods search the same slice.
CORPUS_LIMIT = int(os.environ.get("CORPUS_LIMIT", "2000"))
KS = (2, 5)

logging.disable(logging.WARNING)
warnings.filterwarnings("ignore")


def load():
    corpus = json.load(open(f"{DATA}/2wikimultihopqa_corpus.json"))[:CORPUS_LIMIT]
    qs = json.load(open(f"{DATA}/2wikimultihopqa.json"))[:N_QUESTIONS]
    for i, p in enumerate(corpus):
        p["id"] = f"p{i}"
    title2ids = {}
    for p in corpus:
        title2ids.setdefault(p["title"], []).append(p["id"])
    for q in qs:
        sf = q["supporting_facts"]
        sf = ast.literal_eval(sf) if isinstance(sf, str) else sf
        q["gold_titles"] = sorted({t for t, _ in sf})
    return corpus, qs, title2ids


def passage_text(p):
    return f"{p['title']}. {p['text']}"


def recall_at(ranked_titles, gold, k):
    top = set(ranked_titles[:k])
    return sum(t in top for t in gold) / len(gold)


def normalize(s):
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def em(pred, gold):
    return float(normalize(pred) == normalize(gold))


def f1(pred, gold):
    p, g = normalize(pred).split(), normalize(gold).split()
    common = Counter(p) & Counter(g)
    same = sum(common.values())
    if same == 0:
        return 0.0
    pr, rc = same / len(p), same / len(g)
    return 2 * pr * rc / (pr + rc)


def make_store():
    """HydraDB is the store. SQLITE_FALLBACK=1 only for quick local debugging."""
    if os.environ.get("SQLITE_FALLBACK") == "1":
        from selfgraph import SQLiteStore
        return SQLiteStore(os.environ.get("SQLITE_PATH", "graph.sqlite"))
    from selfgraph import HydraDBStore
    uri = os.environ.get("HYDRADB_URI", "bolt://127.0.0.1:7687")
    token = open(os.environ.get("HYDRADB_TOKEN_FILE", ".hydradb/auth-token")).read().strip()
    return HydraDBStore(uri, auth=("neo4j", token))
