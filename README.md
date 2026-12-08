# ✈️ Agentic Travel Planning Assistant — LangChain + MCP

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1.x-1C3C3C)
![MCP](https://img.shields.io/badge/MCP-FastMCP-6E56CF)
![Ollama](https://img.shields.io/badge/Ollama-qwen2.5%3A3b-000000)
![Streamlit](https://img.shields.io/badge/Streamlit-GUI-FF4B4B?logo=streamlit&logoColor=white)
![Codespaces](https://img.shields.io/badge/GitHub-Codespaces-181717?logo=github)

> **Lab 3 – Agentic AI** · INPT Rabat · INE3 ASEDS
> Author: **Mouad Bara**

An **AI agent** that plans trips. It reads a request like *"Plan 3 days in Marrakech for 2 people, total in EUR"*, **decides by itself** which tools it needs, calls them through the **Model Context Protocol (MCP)**, and writes a day-by-day plan with a budget.

The whole project runs in **GitHub Codespaces**: nothing is installed on the local PC, and the LLM runs locally inside the Codespace with **Ollama**.

![Streamlit result](docs/images/12-streamlit-result.png)

---

## 📑 Table of contents

1. [Objectives](#1-objectives)
2. [Architecture](#2-architecture)
3. [The 5 MCP tools](#3-the-5-mcp-tools)
4. [Technical choices](#4-technical-choices)
5. [Project structure](#5-project-structure)
6. [Step-by-step: how I built it](#6-step-by-step-how-i-built-it)
7. [Exercises](#7-exercises)
8. [Problems met and how I fixed them](#8-problems-met-and-how-i-fixed-them)
9. [Discussion questions](#9-discussion-questions)
10. [Limitations and next steps](#10-limitations-and-next-steps)
11. [Quick start](#11-quick-start)

---

## 1. Objectives

- Understand what makes an AI system **agentic**: the LLM chooses the next action itself.
- Expose tools as **independent MCP servers** and let the agent **discover them at runtime**.
- Build a LangChain agent that **selects tools autonomously** (weather? currency? calculation?).
- Add a **graphical interface** (Streamlit) that shows every tool call.
- Exercises: a **critic agent** and an **automatic re-plan** when the budget is exceeded.

---

## 2. Architecture

### 2.1 Components

```mermaid
flowchart LR
    U([User]) --> GUI["Streamlit GUI<br/>app.py · port 8501"]
    GUI --> AG["Coordinator agent<br/>agent.py · LangChain create_agent"]
    AG <--> LLM["LLM · Ollama<br/>qwen2.5:3b · port 11434"]
    AG --> MC["MCP client<br/>mcp_client.py"]
    subgraph MCP["5 independent MCP servers · FastMCP · streamable HTTP"]
        S1["travel-search-mcp<br/>:8001"]
        S2["finance-mcp<br/>:8002"]
        S3["weather-mcp<br/>:8003"]
        S4["currency-mcp<br/>:8004"]
        S5["calculator-mcp<br/>:8005"]
    end
    MC --> S1 & S2 & S3 & S4 & S5
    S3 -.-> OM[("Open-Meteo API")]
    S4 -.-> ER[("open.er-api.com")]
```

- The **agent never imports the tool functions**. It only knows the URLs of the MCP servers.
- At start-up, the MCP client asks each server *"which tools do you have?"* and gets back names, parameters and descriptions (**dynamic discovery**).
- The weather and currency servers call free public APIs that need no API key. They fall back to safe defaults if the internet is not reachable.

### 2.2 What happens during one request

```mermaid
sequenceDiagram
    actor User
    participant GUI as Streamlit
    participant Agent as LangChain agent
    participant LLM as Ollama (qwen2.5:3b)
    participant MCP as MCP servers
    User->>GUI: Plan 3 days in Marrakech, total in EUR
    GUI->>Agent: run_travel_agent(query)
    Agent->>MCP: list tools (discovery)
    MCP-->>Agent: 5 tools + JSON schemas
    loop ReAct loop, until the LLM stops calling tools
        Agent->>LLM: system prompt + tools + messages
        LLM-->>Agent: tool call, e.g. estimate_budget(days=3)
        Agent->>MCP: call the tool over HTTP (/mcp)
        MCP-->>Agent: JSON result
    end
    LLM-->>Agent: final plan + TOTAL_COST_USD line
    Agent-->>GUI: plan + list of tool calls
    GUI-->>User: plan, tool calls and live progress
```

This loop is called **ReAct** (*Reason + Act*): the LLM thinks, acts (calls a tool), reads the result, and repeats. **Autonomy comes from this loop.** The code never says *"call the weather tool now"*; the LLM decides.

### 2.3 Planner → critic → re-plan loop (exercises 2 & 3)

```mermaid
flowchart TD
    A["User request + maximum budget"] --> B["Planner agent writes a plan<br/>(calls MCP tools)"]
    B --> C["Python reads TOTAL_COST_USD<br/>and compares it with the budget"]
    C --> D["Critic agent reviews the plan<br/>VERDICT: APPROVED / REJECTED"]
    D --> E{"Budget OK<br/>and critic approved?"}
    E -- yes --> F(["Plan accepted ✅"])
    E -- no --> G{"Attempts left?"}
    G -- yes --> H["Send the reasons back to the planner<br/>(e.g. use style = budget)"]
    H --> B
    G -- no --> I(["Show last plan + warning ⚠️"])
```

---

## 3. The 5 MCP tools

| MCP server | Port | Tool | What it does |
|---|---|---|---|
| `travel-search-mcp` | 8001 | `search_destination(destination)` | Attractions split into **outdoor** and **indoor**, so the plan can follow the weather |
| `finance-mcp` | 8002 | `estimate_budget(destination, days, travelers, style)` | Cost in USD with a breakdown; `style` = budget / mid / luxury |
| `weather-mcp` | 8003 | `get_weather_forecast(city, days)` | Real forecast from **Open-Meteo** (max/min °C, rain %), with an indoor/outdoor suggestion |
| `currency-mcp` | 8004 | `convert_currency(amount, from, to)` | Live rates from **open.er-api.com** (supports MAD), with backup rates |
| `calculator-mcp` | 8005 | `calculate(expression)` | Exact arithmetic with a **safe parser** (`ast`), never `eval()` |

Example of an MCP server (all 5 follow the same pattern):

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("finance-mcp", port=8002, stateless_http=True)

@mcp.tool()
def estimate_budget(destination: str, days: int, travelers: int = 1,
                    style: str = "mid") -> dict:
    """Estimate the total travel cost in USD."""   # <- the LLM reads this
    ...

if __name__ == "__main__":
    mcp.run(transport="streamable-http")           # http://localhost:8002/mcp
```

The **function name, type hints and docstring** become the tool description that the LLM sees. A clear docstring means a better tool choice.

---

## 4. Technical choices

| Need | Choice | Why |
|---|---|---|
| Environment | GitHub Codespaces (4-core recommended) | Nothing to install on the PC; Linux; ports forwarded automatically |
| LLM | Ollama + `qwen2.5:3b` | Free, local, runs on CPU, and **supports tool calling** |
| Tool servers | MCP Python SDK (`FastMCP`), streamable HTTP | Each tool is a real independent service on its own port |
| MCP → LangChain | `langchain-mcp-adapters` (`MultiServerMCPClient`) | Turns MCP tools into LangChain tools automatically |
| Agent | LangChain 1.x `create_agent` | Ready-made ReAct loop |
| GUI | Streamlit | A web UI in a few lines of Python |

**The code in the lab handout does not run with today's libraries.** I kept its architecture and used the current APIs:

| Lab handout | What this project uses |
|---|---|
| `from mcp.server.fastapi import MCPServer` | `from mcp.server.fastmcp import FastMCP` |
| `langchain_community.tools.mcp.MCPToolkit` | `MultiServerMCPClient` (`langchain-mcp-adapters`) |
| `create_react_agent(llm, tools, prompt="...")` | `create_agent(llm, tools, system_prompt=...)` |
| `agent.invoke({"input": ...})` | `await agent.ainvoke({"messages": [...]})` / `astream` |
| `ChatOpenAI(model="gpt-4o-mini")` | `ChatOllama(model="qwen2.5:3b")` (free, local) |

---

## 5. Project structure

```
travel-agent-mcp/
├── README.md
├── docs/images/                 screenshots used in this README
└── project/
    ├── servers/
    │   ├── travel_search_server.py   MCP server · port 8001
    │   ├── finance_server.py         MCP server · port 8002
    │   ├── weather_server.py         MCP server · port 8003
    │   ├── currency_server.py        MCP server · port 8004
    │   └── calculator_server.py      MCP server · port 8005
    ├── start_servers.sh     starts the 5 servers in the background
    ├── test_servers.py      tests the servers without any LLM
    ├── mcp_client.py        connects LangChain to the MCP servers
    ├── llm.py               chooses the LLM (Ollama by default, Groq optional)
    ├── agent.py             coordinator agent + live progress
    ├── review.py            exercises 2 & 3 (critic + budget re-plan)
    ├── app.py               Streamlit GUI (final version)
    ├── app_part5.py         first GUI version (exercise 1 only)
    └── requirements.txt
```

<img src="docs/images/01-project-structure.png" width="300" alt="Project structure in Codespaces">

---

## 6. Step-by-step: how I built it

### Step 1 — Codespace and Python environment

I created the repository, opened a Codespace (4-core recommended for the CPU model), then created a virtual environment and installed the packages.

```bash
python -m venv venv
source venv/bin/activate
pip install -r project/requirements.txt
```

![pip install](docs/images/02-pip-install.png)

| Package | Role |
|---|---|
| `mcp` | Official MCP SDK (`FastMCP`) to write tool servers |
| `langchain`, `langgraph` | Agent and its execution loop |
| `langchain-mcp-adapters` | MCP tools → LangChain tools |
| `langchain-ollama` | LangChain ↔ Ollama |
| `streamlit` | Web GUI |
| `httpx` | HTTP calls to the weather and currency APIs |

### Step 2 — Ollama and the model

A Codespace has no `systemd`, so Ollama does not start by itself: I run `ollama serve` in the background. The installer also needs `zstd`.

```bash
sudo apt-get update && sudo apt-get install -y zstd
curl -fsSL https://ollama.com/install.sh | sh
mkdir -p logs
nohup ollama serve > logs/ollama.log 2>&1 &
ollama pull qwen2.5:3b
ollama run qwen2.5:3b "hello how are you today."
```

![Ollama pull and first answer](docs/images/03-ollama-pull.png)

`qwen2.5:3b` (1.9 GB) was chosen because it is small enough for a CPU **and supports tool calling**, which the agent requires.

### Step 3 — The 5 MCP servers

`start_servers.sh` starts each server in the background, with its own log file in `logs/`.

```bash
cd project
chmod +x start_servers.sh
./start_servers.sh
```

![Starting the servers](docs/images/04-start-servers.png)

Codespaces detects the ports automatically. They are kept **Private**, so only I can reach them:

![Ports 8001-8005 and 11434](docs/images/05-ports.png)

Before adding any LLM, I tested the servers alone. `test_servers.py` discovers the tools and calls some of them directly:

```bash
python test_servers.py
```

![5 tools discovered](docs/images/06-test-servers.png)

**5 tools discovered** proves that MCP discovery works. From then on, any problem would come from the agent, not from the tools.

### Step 4 — The agent in the terminal

`agent.py` connects the LLM to the discovered tools with `create_agent` and a system prompt that gives rules (always search the destination, always estimate the budget, use the calculator for sums…). I tested **four different requests** to observe the agent's autonomy:

**a) Full trip in another currency**: 6 tool calls (search, budget, weather, calculations).

```bash
python agent.py "Plan 3 days in Marrakech for 2 people. Give the total in EUR."
```

![Marrakech plan](docs/images/08-agent-marrakech.png)

**b) Pure calculation**: the agent uses **only** the calculator and ignores the travel tools.

![Calculator only](docs/images/09-agent-calculator-only.png)

**c) General question**: the agent uses **no tool at all**.

![No tool](docs/images/10-agent-no-tool.png)

➡️ **Same code, different decisions.** Choosing which tools to use is done by the LLM, not by `if` statements.

These runs also showed **mistakes typical of a small model** (see [section 8](#8-problems-met-and-how-i-fixed-them)). In the Marrakech plan: no call to `convert_currency` although EUR was asked, a *"Day 4"* in a 3-day trip, and a total that does not match the breakdown. In the first Barcelona run, the agent stopped after 2 tools and **asked me a question** instead of writing the plan:

![First Barcelona run](docs/images/07-agent-barcelona-first-run.png)

### Step 5 — Streamlit GUI

```bash
streamlit run app.py
```

Codespaces opens port **8501** in the browser. The GUI shows:
- a **live progress panel**: each tool call appears while the agent works, with a timer;
- the **travel plan**;
- one box per **tool call** with its arguments and JSON result (exercise 1).

![Streamlit result](docs/images/12-streamlit-result.png)

### Step 6 — Critic and budget loop

In the sidebar: tick **Critic + budget check**, set a maximum budget (e.g. `600` USD), and choose the number of attempts.

![Review mode running](docs/images/11-streamlit-review-running.png)

![Review mode result](docs/images/13-streamlit-review-result.png)

---

## 7. Exercises

| # | Exercise | Implementation |
|---|---|---|
| 1 | Display each tool call in the GUI | `extract_steps()` matches each AI tool call with its tool result by `tool_call_id`; Streamlit shows one expander per call, plus a **live** progress panel (`agent.astream`) |
| 2 | Critic agent | `critic_review()` in `review.py`: a second LLM call with another role. It must answer `VERDICT: APPROVED` or `VERDICT: REJECTED` + reasons |
| 3 | Budget constraint + automatic re-plan | `plan_with_review()`: **Python** reads `TOTAL_COST_USD` and compares it with the budget (a comparison is always right, an LLM can be wrong). If the plan is over budget or rejected, the reasons are sent back and the agent re-plans, up to N attempts |

---

## 8. Problems met and how I fixed them

| Problem | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: langchain_mcp_adapters` | The terminal was not in the virtual environment | `source venv/bin/activate` (the prompt must show `(venv)`) |
| `httpx.ConnectError: All connection attempts failed` | The MCP servers were started **before** activating the venv, so they crashed | Activate the venv, then `pkill -f servers/ && ./start_servers.sh` |
| `ollama: could not connect to ollama server` | Typed `ollama server` instead of `ollama serve`; no systemd in Codespaces | `nohup ollama serve > logs/ollama.log 2>&1 &` |
| `pull model manifest: file does not exist` | Model name typo `qwen2.5.3b` | Correct name: `qwen2.5:3b` (`:` before the size) |
| The agent printed tool calls but **an empty final answer** | Small models sometimes stop after the tool results | If the answer is empty, the agent is asked once more to write the plan (guardrail in `run_travel_agent`) |
| The agent **asked me a question** instead of planning, invented `travelers=2`, converted money "in its head" | Small-model reasoning limits | Stricter prompt: *never ask questions*, *travelers=1 by default*, *MUST call convert_currency*, *exactly N days* |
| Streamlit review mode **waited 7+ minutes with no feedback** | Up to 3 attempts × (6–8 agent LLM calls + 1 critic call) on a CPU | Live progress panel, attempts reduced to 2 by default (slider), answer length capped (`num_predict`), model kept in memory (`keep_alive`) |
| The lab handout code did not run | It uses imports that do not exist in the current libraries | Same architecture with current APIs (see [section 4](#4-technical-choices)) |

**Lesson:** with a small local model, the *architecture* works (discovery, tool calls, loop), but the *quality of decisions* varies. Guardrails written in code (budget check, empty-answer retry) are more reliable than instructions in the prompt.

---

## 9. Discussion questions

**Why is MCP preferable to hard-coded tool calls?**
Tools become independent services with a standard interface. The agent discovers them at runtime, so a tool can be added, changed or restarted without touching the agent. The same server can be reused by any MCP client (another agent, an IDE, Claude…). Each tool can be tested alone, as done in Step 3 without any LLM.

**Where does autonomy emerge in this system?**
In the LLM's decision at each turn of the ReAct loop: which tool, which arguments, in which order, and when to stop. The prompt gives rules, but the model decides whether they apply. Step 4 shows this: the same code used 6 tools, 1 tool or 0 tools depending on the question. In the review loop, the agent also **re-plans by itself** from the critic's feedback.

**What are the security implications of tool-using agents?**
The LLM's output now triggers real actions:
- **Prompt injection**: a tool result or a web page can contain instructions that the LLM follows.
- **Dangerous tools**: `eval()` would let the LLM run any Python code. The calculator uses a safe `ast` parser that only accepts numbers and `+ - * / **`.
- **Exposed services**: the MCP servers listen on `127.0.0.1` and the Codespaces ports stay **Private**.
- **Secrets**: API keys go in Codespaces secrets, never in the code.
- **Cost and loops**: the number of re-plan attempts is limited.

Good practice: give each tool the **smallest power** it needs, validate inputs, and ask a human before risky actions.

---

## 10. Limitations and next steps

- **Speed**: on CPU, one plan takes a few minutes. Using a GPU or a cloud API (Groq, supported in `llm.py`) makes it much faster.
- **Model quality**: `qwen2.5:3b` sometimes skips a tool or makes arithmetic mistakes; `qwen2.5:7b` or a larger cloud model is more reliable.
- **Travel data**: destinations and daily costs are a small local dataset; a real travel API could replace them without changing the agent.
- **Next steps** (lab extensions): conversation **memory** (LangGraph checkpointer), **Docker** / docker-compose for the 5 servers, and a full **planner–executor–critic** architecture.

---

## 11. Quick start

```bash
# 1. Python environment (from the repository root)
python -m venv venv
source venv/bin/activate
pip install -r project/requirements.txt

# 2. Ollama + model
sudo apt-get update && sudo apt-get install -y zstd
curl -fsSL https://ollama.com/install.sh | sh
mkdir -p project/logs
nohup ollama serve > project/logs/ollama.log 2>&1 &
ollama pull qwen2.5:3b

# 3. MCP servers
cd project
chmod +x start_servers.sh
./start_servers.sh
python test_servers.py          # → 5 tools discovered

# 4. Agent (terminal) or GUI
python agent.py "Plan 3 days in Marrakech. Give the total in EUR."
streamlit run app.py            # open port 8501 from the PORTS tab
```

**After a Codespace restart** (all processes stop, files stay):

```bash
source venv/bin/activate
cd project
nohup ollama serve > logs/ollama.log 2>&1 &
./start_servers.sh
streamlit run app.py
```

**Optional, faster LLM (Groq):** add `GROQ_API_KEY` as a Codespaces secret, then `export LLM_PROVIDER=groq`.
