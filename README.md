# Market Research Agent — classroom demo

One coordinator and three independent prompt-based Claude specialists. The coordinator chooses tools dynamically. The Python dispatcher executes tool calls in the same response concurrently, returns their results, and calls the coordinator again. Dependencies are expressed through successive tool-use turns, not a fixed pipeline.

## Setup (Mac/Linux)

```bash
cd market-research-demo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY='your-key'
python app.py
```

Open http://localhost:5051. Use `export CLAUDE_MODEL='your-enabled-haiku-model-id'` before launch to override the default `claude-haiku-4-5-20251001`. Live public research uses Anthropic's `web_search_20250305` server tool, which must be available on your account. No separate search key is used. Do not publish your API key or expose this local app publicly.

## Cost and scope

Each specialist runs at most once per request; web search at most once; specialist output capped at 384 tokens and coordinator at 512 tokens per API response. Four coordinator rounds maximum (including synthesis); at most seven Messages API requests per run, excluding internal server-tool work. Prompt word limits: 60 per specialist and 100 for final report. Actual input tokens and web-search charges vary. No automatic retries. Fictional local data is intentionally tiny. No database, RAG, MCP or Agent SDK required. The UI shows actual events and usage, not pre-scripted traces. Search errors, incomplete results and API failures are surfaced; no fabricated offline fallback.

## Files

- `app.py` — actual Claude Messages API tool-use loop and asynchronous dispatcher
- `index.html` — local UI and streamed events
- `prompts/` — four short editable system prompts
- `data/` — fictional internal notes and competitor records
- `DEMO_SCRIPT.md` — exact classroom prompts and talking points

This is a teaching example, not a production research system. Agent selection/order is model-driven and can vary. Test the live flow before class; API availability, model access and web-search availability depend on your account. Use fictional data only. Restart the app after changing environment variables.
