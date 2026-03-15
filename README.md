# 📈 QuantAgent

> AI-powered quantitative trading assistant — RAG-based financial analysis with real-time data.

QuantAgent is an open-source AI agent that helps quantitative traders by:
- **Summarizing financial reports** (10-K, 10-Q, earnings)
- **Aggregating daily stock news** from multiple sources
- **Providing 3 actionable trading suggestions** per query

Built with PostgreSQL + pgvector for unified vector & structured search, powered by KIMI (Moonshot AI).

## 🏗️ Architecture

```
User Query → Router → Retriever → Prompt Builder → KIMI LLM → Response
                        ↑
            PostgreSQL + pgvector (Supabase)
                        ↑
         Ingestion Pipeline (GitHub Actions cron)
              ↑              ↑              ↑
           Finnhub        SEC EDGAR        FMP
```

## 🛠️ Tech Stack

| Component        | Technology                          |
|-----------------|-------------------------------------|
| Language         | Python 3.11+                        |
| Database         | PostgreSQL + pgvector (Supabase)    |
| Embedding        | all-MiniLM-L6-v2 (384 dim, local)  |
| LLM              | KIMI / Moonshot AI (moonshot-v1-8k) |
| UI               | Streamlit                           |
| Auth             | Supabase Auth                       |
| Scheduling       | GitHub Actions (cron every 6h)      |
| Data Sources     | Finnhub, SEC EDGAR, FMP             |

## 📂 Project Structure

```
quant-agent/
├── config/           # Settings, prompts, environment config
├── ingestion/        # Data fetching, cleaning, chunking pipeline
│   └── fetchers/     # API clients (Finnhub, EDGAR, FMP)
├── embedder/         # Text → vector embedding
├── store/            # Database operations (pgvector + SQL)
├── retriever/        # Context retrieval (semantic + structured)
├── generator/        # LLM client (KIMI)
├── orchestrator/     # Query routing + orchestration
├── app/              # Streamlit UI
├── scripts/          # Ingestion scripts, DB schema
├── tests/            # Unit & integration tests
├── docs/             # Project plan & documentation
└── .github/workflows # CI/CD & scheduled jobs
```

## 🚀 Quick Start

### 1. Clone & Setup

```bash
git clone https://github.com/maotouxiao/copilot-template.git
cd copilot-template
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required API keys:
- **Finnhub**: [finnhub.io](https://finnhub.io/) (free tier)
- **FMP**: [financialmodelingprep.com](https://financialmodelingprep.com/) (free tier)
- **Moonshot/KIMI**: [platform.moonshot.cn](https://platform.moonshot.cn/)
- **Supabase**: [supabase.com](https://supabase.com/) (free tier)

### 3. Initialize Database

Run `scripts/schema.sql` in Supabase SQL Editor to create all tables and indexes.

### 4. Run Data Ingestion

```bash
# Ingest a specific ticker
python -m scripts.ingest --ticker AAPL

# Or ingest all active tickers
python -m scripts.ingest
```

### 5. Launch UI

```bash
streamlit run app/streamlit_app.py
```

## 📖 Documentation

See [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) for the full project plan, architecture details, API documentation, and two-person collaboration timeline.

## 🤝 Contributing

This is a two-person open-source project. See the project plan for task assignments and weekly milestones.

## 📝 License

MIT

## 📬 Links

- **Articles**: Coming soon on Medium
- **GitHub**: [github.com/maotouxiao/copilot-template](https://github.com/maotouxiao/copilot-template)
