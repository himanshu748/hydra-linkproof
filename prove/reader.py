"""Same LLM reads the top passages for every retriever. Configure any OpenAI-compatible endpoint:
LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, and prices LLM_USD_PER_MTOK_IN / LLM_USD_PER_MTOK_OUT."""
import os

PROMPT = ("Answer the question using only the numbered passages. Reply with the short answer only "
          "(a name, date, place or yes/no), no explanation.\n\n{ctx}\n\nQuestion: {q}\nAnswer:")

def enabled():
    return bool(os.environ.get("LLM_API_KEY"))

def model_name():
    return os.environ.get("LLM_MODEL") if enabled() else None

def answer(question, passages):
    from openai import OpenAI
    cli = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"])
    ctx = "\n".join(f"[{i+1}] {p['title']}: {p['text']}" for i, p in enumerate(passages))
    r = cli.chat.completions.create(model=os.environ["LLM_MODEL"], temperature=0, max_tokens=32,
                                    messages=[{"role": "user", "content": PROMPT.format(ctx=ctx, q=question)}])
    u = r.usage
    cost = (u.prompt_tokens * float(os.environ.get("LLM_USD_PER_MTOK_IN", 0))
            + u.completion_tokens * float(os.environ.get("LLM_USD_PER_MTOK_OUT", 0))) / 1e6
    return (r.choices[0].message.content or "").strip(), {"prompt_tokens": u.prompt_tokens,
            "completion_tokens": u.completion_tokens, "cost_usd": cost}
