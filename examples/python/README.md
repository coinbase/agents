# Python Starter Pack

Connect any model (GPT, Claude, Gemini, Llama, DeepSeek) to Coinbase for Agents in ~3 lines using `coinbase_mcp.py` over local stdio (`coinbase mcp`) or hosted Streamable HTTP (`https://agents.coinbase.com/mcp`).

## Files

- `coinbase_mcp.py` — Thin MCP helper (`coinbase_mcp_server_params`, `coinbase_agent_tools`, `new_client_order_id`, `is_write_tool`, `confirm_live_order`).
- `openai_agents.py` — OpenAI Agents SDK starter (balance/price lookup + preview + gated execution).
- `anthropic_agent.py` — Anthropic Agent SDK starter with explicit read/preview `allowed_tools` before operator confirmation.
- `langgraph_agent.py` — LangGraph starter using `init_chat_model` (swap OpenAI, Anthropic, Gemini, Ollama/Llama, or DeepSeek with `LLM_MODEL`).

## Quick start

```sh
cd examples/python
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[openai]"     # or .[anthropic], .[langgraph], or .[all]
```

Set your model provider API key (`OPENAI_API_KEY` or `ANTHROPIC_API_KEY`), then run:

```sh
python3 openai_agents.py
python3 anthropic_agent.py
python3 langgraph_agent.py
```

## Configuration & swapping models

- `OPENAI_MODEL` (default `gpt-4.1`), `LLM_MODEL` (LangGraph default `openai:gpt-4.1`, e.g. `anthropic:claude-sonnet-4-5`, `google_genai:gemini-2.5-pro`, `ollama:llama3.3`).
- `ORDER_PRODUCT_ID` (default `BTC-USD`), `ORDER_QUOTE_SIZE` (default `10`): Product and quote amount for the previewed spot market buy.
- `COINBASE_MCP_URL` & `COINBASE_MCP_ACCESS_TOKEN`: Optional Streamable HTTP override (e.g. `https://agents.coinbase.com/mcp` with an OAuth bearer token).

See [examples/README.md](../README.md) for prerequisite CLI/OAuth setup and the safety checklist.
