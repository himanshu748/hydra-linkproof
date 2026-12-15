"""Captioned, screen-only demo video built from results/ (no face, no voice)."""
import json, os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont
W, H = 1920, 1080
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
font = lambda p, s: ImageFont.truetype(p, s)
S = json.load(open("results/summary.json")); M = S["methods"]
out = "video/frames"; os.makedirs(out, exist_ok=True)
slides = []

def slide(title, lines, secs, mono=False, caption=None):
    im = Image.new("RGB", (W, H), (16, 18, 26)); d = ImageDraw.Draw(im)
    d.text((100, 80), title, font=font(FB, 64), fill=(255, 255, 255))
    y = 210
    for ln in lines:
        col = (120, 220, 150) if ln.startswith("+") else (230, 232, 240)
        ln = ln.lstrip("+")
        for w in (textwrap.wrap(ln, 70 if not mono else 95) or [""]):
            d.text((100, y), w, font=font(FM if mono else F, 34 if mono else 42), fill=col); y += 52 if mono else 62
    if caption:
        d.rectangle([0, H - 110, W, H], fill=(40, 44, 60)); d.text((100, H - 85), caption, font=font(F, 36), fill=(255, 215, 120))
    p = f"{out}/{len(slides):02d}.png"; im.save(p); slides.append((p, secs))

g = M["selfgraph-hydradb"]; b = M["bm25"]; v = [k for k in M if k.startswith("vector")][0]; vv = M[v]
slide("hydra-linkproof", ["Who is connected to whom, with the path to prove it.", "",
      "SelfGraph turns text into a graph in HydraDB.", "Every answer comes back with its path and its sources.", "",
      "Prove It: the HydraDB Hackathon"], 5, caption="Screen-only demo, captions instead of voice")
slide("The problem", ["Compliance and intel analysts ask chain questions:",
      "  'Who is the mother of X, and when did she die?'", "",
      "Vector RAG finds passages that look like the question.",
      "It cannot follow 'mother of' to a second document", "that never mentions the person you started from."], 6)
slide("The benchmark", ["2WikiMultihopQA: real Wikipedia passages, gold answers,", "gold supporting facts (official dev split; test labels are private).", "",
      f"{S['n_questions']} questions against one shared corpus of {S['corpus_passages']} passages.",
      "Same text for every method. Gold supporting passages decide recall."], 6)
slide("How it works", ["passages  -> SelfGraph insert.text -> HydraDB", "             (entities, relations, cited passages)", "",
      "question  -> seed entities -> graph walk (depth 2)", "          -> passages + the path that reached them", "",
      "Baselines on the same passages: BM25 and vector RAG (WordLlama 256-d)."], 6, mono=True)
slide("make eval", ["$ make eval", "HydraDB ready",
      f"bm25               recall@2 {b['recall@2']:.3f}  recall@5 {b['recall@5']:.3f}",
      f"{v:<18} recall@2 {vv['recall@2']:.3f}  recall@5 {vv['recall@5']:.3f}",
      f"selfgraph-hydradb  recall@2 {g['recall@2']:.3f}  recall@5 {g['recall@5']:.3f}",
      "", "results/summary.json + results/answers_<method>.jsonl"], 7, mono=True, caption="One command reruns every number")
slide("Results", [f"Supporting passages found in top 5:",
      f"+  SelfGraph + HydraDB   {g['recall@5']*100:.1f}%",
      f"   BM25                  {b['recall@5']*100:.1f}%",
      f"   Vector RAG            {vv['recall@5']*100:.1f}%", "",
      f"Answer present in top 5: graph {g['answer_in_top5']*100:.1f}%, BM25 {b['answer_in_top5']*100:.1f}%, vector {vv['answer_in_top5']*100:.1f}%",
      f"Latency p50: graph {g['retrieval_ms_p50']:.0f} ms, BM25 {b['retrieval_ms_p50']:.0f} ms, vector {vv['retrieval_ms_p50']:.0f} ms. Cost $0 per question."], 9)
rows = [json.loads(l) for l in open("results/answers_selfgraph-hydradb.jsonl")]
ex = next((r for r in rows if r["recall@5"] == 1.0 and r["path"].get("relations")), rows[0])
slide("Every answer shows its path", [f"Q: {ex['question']}", f"Gold answer: {ex['gold']}", "",
      "Seeds: " + ", ".join(ex["path"].get("seeds", [])[:4]),
      *["Path: " + r[:80] for r in ex["path"].get("relations", [])[:3]],
      "Sources: " + "; ".join(s["title"] for s in ex["sources"][:4])], 9)
slide("Who pays", ["KYC / EDD / PEP screening teams at fintechs and payment companies,", "investigative newsrooms and OSINT teams.", "",
      "They need every link sourced for auditors and editors.", "Per-seat workspace + per-check API, self-hosted HydraDB option."], 7)
slide("Try it", ["github.com/himanshu748/hydra-linkproof", "", "make setup && make data && make eval", "",
      "Live results explorer: huggingface.co/spaces/HIMANSHUKUMARJHA/hydra-linkproof"], 6)
with open("video/list.txt", "w") as fh:
    for p, s in slides:
        fh.write(f"file '{os.path.abspath(p)}'\nduration {s}\n")
    fh.write(f"file '{os.path.abspath(slides[-1][0])}'\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "video/list.txt",
                "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-movflags", "+faststart", "video/hydra-linkproof-demo.mp4"], check=True)
print("video/hydra-linkproof-demo.mp4")
