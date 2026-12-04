"""Test the AI connection before seeding.   Run:  python -m scripts.check_llm"""
from pydantic import BaseModel

from app.config import settings
from app.llm import _chat, embed, structured


class Ping(BaseModel):
    word: str


def step(name, fn):
    try:
        out = fn()
        print(f"  OK    {name}" + (f"  ->  {out}" if out else ""))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL  {name}\n        {repr(e.__cause__ or e)[:400]}")
        return False


def main():
    print(f"Chat model:      {settings.llm_model}  @ {settings.llm_base_url}")
    print(f"Embedding model: {settings.embed_model} (dim {settings.embed_dim})")
    print(f"LLM key set: {bool(settings.llm_api_key)}   Embed key set: {bool(settings.embed_key)}\n")
    if not settings.llm_api_key:
        raise SystemExit("LLM_API_KEY is empty. Put your key in .env first.")

    def list_models():
        ids = sorted(m.id.replace("models/", "") for m in _chat.models.list())
        flash = [i for i in ids if "flash" in i or "mini" in i or "llama" in i]
        return "chat-capable candidates: " + ", ".join(flash[:12])

    step("list available models", list_models)
    ok1 = step("chat + structured output (tool call)", lambda: structured(
        "Call the tool with the word 'pong'.", [{"role": "user", "content": "ping"}], "reply",
        "Reply with one word.", {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"]}, Ping).word)
    ok2 = step("embeddings", lambda: f"{len(embed(['hello world'])[0])} dimensions")
    print("\nAll good. Run: python -m scripts.seed --count 120" if ok1 and ok2
          else "\nFix the FAIL lines above (see the README step list), then rerun this check.")


if __name__ == "__main__":
    main()
