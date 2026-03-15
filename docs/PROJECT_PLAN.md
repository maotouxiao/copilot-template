# QuantAgent — Project Plan

> 为量化交易员打造的 AI Agent：基于 RAG 的财报分析 + 新闻摘要 + 交易建议
> 
> **Deadline**: 2026-06-10 | **Budget**: $1,000 | **Team**: 2人

---

## 📋 目录

- [技术栈](#技术栈)
- [架构总览](#架构总览)
- [数据库设计](#数据库设计)
- [模块职责](#模块职责)
- [两人分工](#两人分工)
- [12周详细计划](#12周详细计划)
- [接口契约](#接口契约)
- [API 文档汇总](#api-文档汇总)
- [成本估算](#成本估算)
- [协作规则](#协作规则)
- [Medium 文章计划](#medium-文章计划)

---

## 技术栈

| 组件 | 选择 | 理由 |
|---|---|---|
| **语言** | Python | 所有 SDK、ML 库、Streamlit 的唯一交集 |
| **数据源** | Finnhub + SEC EDGAR + FMP | 三个免费 API 覆盖新闻+财报+财务数据 |
| **Embedding** | all-MiniLM-L6-v2 | 本地跑，零成本，384维，M4 Pro <50ms/query |
| **数据库** | PostgreSQL + pgvector (Supabase) | 一个库同时搞定向量检索+结构化查询+JOIN |
| **LLM** | KIMI (Moonshot moonshot-v1-8k) | 中文强，API 便宜，兼容 OpenAI SDK |
| **UI** | Streamlit | 10行代码出 chatbot，dark theme 内置 |
| **用户认证** | Supabase Auth | 免费50K月活，内置 OAuth |
| **部署** | Streamlit Community Cloud | 免费，GitHub 连上就跑 |
| **定时抓取** | GitHub Actions | 免费2000分钟/月 |

---

## 架构总览

```
┌──────────────────────────────────────────────────────────────────┐
│                         用户层 (app/)                            │
│  Streamlit Chatbot (dark/white theme)                           │
│  用户注册/登录 (Supabase Auth) → 选择关注股票 (watchlist)         │
└──────────────────────┬───────────────────────────────────────────┘
                       │ 用户 query
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                     编排层 (orchestrator/)                        │
│  QueryRouter → 语义/结构化/混合 → PromptBuilder → KIMI 生成       │
└──────────────────────┬───────────────────────────────────────────┘
                       │
          ┌────────────┼────────────┐
          ▼            ▼            ▼
   ┌──────────────┐ ┌─────────┐ ┌──────────────┐
   │  retriever/  │ │  store/  │ │  generator/  │
   │ pgvector检索  │ │ Supabase│ │ KIMI API     │
   └──────────────┘ └─────────┘ └──────────────┘
          ▲
          │ 数据来自摄入管道（后台定时运行）
┌──────────────────────────────────────────────────────────────────┐
│                     摄入层 (ingestion/)                           │
│  fetchers → cleaner → chunker → embedder → store (pgvector写入)  │
│  触发: GitHub Actions (每6小时) 或 用户添加新股票时立即触发         │
└──────────────────────────────────────────────────────────────────┘
```

### 数据流向

```
文字 (新闻正文/财报段落) → clean → chunk → embed → documents 表 (带 VECTOR 列)
数字 (EPS/Revenue/PE)    → format → earnings 表 / price_snapshot 表

用户提问 → embed query → pgvector 相似度搜索 + SQL 查结构化数据
         → 合并成 context 字符串 → 塞进 prompt → KIMI 生成回答
```

---

## 数据库设计

所有数据存在同一个 Supabase PostgreSQL 实例中。

```sql
-- 启用 pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- ============ 用户相关 ============

-- user_watchlist: 用户关注的股票
CREATE TABLE user_watchlist (
    user_id     UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    ticker      TEXT NOT NULL,
    added_at    TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (user_id, ticker)
);

-- tracked_tickers: 全局追踪池（所有被关注的股票）
CREATE TABLE tracked_tickers (
    ticker              TEXT PRIMARY KEY,
    follower_count      INT DEFAULT 1,
    last_news_fetch     TIMESTAMP,
    last_filing_fetch   TIMESTAMP,
    last_financial_fetch TIMESTAMP,
    is_active           BOOLEAN DEFAULT TRUE
);

-- ============ 数据存储 ============

-- documents: 新闻+财报文本+向量（替代 ChromaDB）
CREATE TABLE documents (
    id          TEXT PRIMARY KEY,
    content     TEXT NOT NULL,
    embedding   VECTOR(384) NOT NULL,
    ticker      TEXT NOT NULL,
    date        DATE NOT NULL,
    source      TEXT NOT NULL,        -- "finnhub" | "edgar" | "fmp"
    doc_type    TEXT NOT NULL,        -- "news" | "10-Q" | "10-K" | "earnings"
    section     TEXT,                 -- "risk_factors" | "mda" | NULL
    title       TEXT,
    created_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_doc_embedding ON documents USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_doc_ticker ON documents(ticker);
CREATE INDEX idx_doc_date ON documents(date);
CREATE INDEX idx_doc_doc_type ON documents(doc_type);

-- earnings: 结构化财务数据
CREATE TABLE earnings (
    ticker      TEXT NOT NULL,
    quarter     TEXT NOT NULL,        -- "Q1 2026"
    date        DATE NOT NULL,
    eps         REAL,
    revenue     BIGINT,               -- 单位: USD
    net_income  BIGINT,
    guidance    TEXT,
    PRIMARY KEY (ticker, quarter)
);

-- price_snapshot: 价格快照
CREATE TABLE price_snapshot (
    ticker      TEXT NOT NULL,
    date        DATE NOT NULL,
    close_price REAL,
    pe_ratio    REAL,
    market_cap  BIGINT,
    PRIMARY KEY (ticker, date)
);
```

---

## 模块职责

| 模块 | 目录 | 职责 | Owner |
|---|---|---|---|
| **config** | `config/` | 环境变量、Prompt 模板 | 共同 |
| **fetchers** | `ingestion/fetchers/` | Finnhub/EDGAR/FMP API 调用 | Person A |
| **cleaner** | `ingestion/cleaner.py` | HTML去标签、日期标准化、文本清洗 | Person A |
| **chunker** | `ingestion/chunker.py` | 文本分块（新闻不切，财报按section+滑动窗口） | Person A |
| **pipeline** | `ingestion/pipeline.py` | 摄入流程编排（fetch→clean→chunk→embed→store） | Person A |
| **embedder** | `embedder/` | all-MiniLM-L6-v2 封装 | Person A |
| **store** | `store/` | Supabase/PostgreSQL 读写封装 | Person B |
| **retriever** | `retriever/` | pgvector 语义检索 + 结构化查询 | Person B |
| **generator** | `generator/` | KIMI API 封装（同步/流式） | Person B |
| **orchestrator** | `orchestrator/` | QueryRouter + PromptBuilder + 主流程 | Person B |
| **app** | `app/` | Streamlit UI + Auth | Person B |
| **scripts** | `scripts/` | 摄入脚本 + 定时任务 | Person A |

---

## 两人分工

```
Person A — 数据管道                    Person B — 产品 & 交付
(数据进来)                             (数据出去 + 用户看到)

┌───────────────────────┐             ┌───────────────────────┐
│ Finnhub client        │             │ Supabase 项目创建      │
│ EDGAR client          │             │ 数据库表结构 (SQL)      │
│ FMP client            │             │ Supabase Auth 集成     │
│ 文本清洗 + 分块        │             │ 向量检索 (pgvector)    │
│ Embedding 模块        │             │ Orchestrator 编排      │
│ 摄入 Pipeline         │             │ KIMI 生成模块          │
│ GitHub Actions 定时   │             │ Streamlit UI           │
│ 数据质量 + 去重        │             │ Streamlit Cloud 部署   │
└───────────────────────┘             └───────────────────────┘

核心原则: A 负责 "数据从外部 → 进入数据库"
         B 负责 "数据从数据库 → 呈现给用户"
         两人通过 PostgreSQL 的表结构解耦
```

---

## 12周详细计划

### Phase 1: 基础搭建 (Week 1-2)

#### Week 1 (3/15 - 3/22) — 各自搭通核心路径

**Person A:**

| # | 任务 | 文件 | 验收标准 |
|---|---|---|---|
| A-1 | Finnhub 新闻 client | `ingestion/fetchers/finnhub_client.py` | `fetch_news("AAPL")` 返回 List[dict] |
| A-2 | Finnhub earnings client | 同上 | `fetch_earnings("AAPL")` 返回最近4季度 |
| A-3 | Embedding 模块 | `embedder/embedding.py` | `encode(["hello"])` 返回 (1, 384) numpy array |
| A-4 | 新闻清洗 | `ingestion/cleaner.py` | HTML 去标签，日期标准化 |
| A-5 | 文本分块 | `ingestion/chunker.py` | 新闻不切，长文本按512切 |
| A-6 | 配置模块 | `config/settings.py` | 从 .env 读取所有 key |

**Person B:**

| # | 任务 | 文件 | 验收标准 |
|---|---|---|---|
| B-1 | Supabase 项目 + 建表 | Supabase Dashboard | 所有表创建完毕，pgvector 启用 |
| B-2 | DB 封装 — 写入 | `store/db.py` | `upsert_documents()` 成功写入 |
| B-3 | DB 封装 — 向量检索 | `store/db.py` | `semantic_search("risk", "AAPL")` 返回 Top-5 |
| B-4 | DB 封装 — 结构化查询 | `store/db.py` | `get_earnings("AAPL")` 返回财务数据 |
| B-5 | KIMI client | `generator/kimi.py` | `generate(prompt)` 返回字符串 |
| B-6 | KIMI 流式 | `generator/kimi.py` | `generate_stream(prompt)` 逐字返回 |

**🔗 周末集成:** A 的 embed 输出 → B 的 db.upsert_documents() → B 的 semantic_search()

---

#### Week 2 (3/22 - 3/29) — 跑通完整管道

**Person A:**
- `ingestion/pipeline.py` — fetch→clean→chunk→embed→store 全流程串联
- `ingestion/fetchers/fmp_client.py` — FMP 财务数据 → earnings 表
- `ingestion/fetchers/edgar_client.py` — SEC EDGAR 10-Q/10-K 下载+解析

**Person B:**
- `orchestrator/orchestrator.py` — QueryRouter + PromptBuilder + answer()
- Supabase Auth 集成 — 注册/登录/session
- `store/db.py` 扩展 — user_watchlist CRUD + tracked_tickers 管理

**✅ 里程碑:** 命令行跑通 `python -c "from orchestrator import answer; print(answer('AAPL最近怎么样', 'AAPL'))"`

---

### Phase 2: 功能完善 (Week 3-5)

#### Week 3 (3/29 - 4/05)

**Person A:**
- `initial_fetch()` — 新 ticker 首次抓取历史数据
- `scheduled_fetch()` — 增量抓取 + 去重
- GitHub Actions `ingest.yml` — 每6小时定时

**Person B:**
- Streamlit UI 雏形 — 登录 + watchlist + 聊天
- dark/white 主题切换
- 流式打字效果

**📝 一起写 Medium 第1篇大纲**

---

#### Week 4 (4/05 - 4/12)

**Person A:**
- EDGAR 解析异常处理 + API 限流降级
- 日志系统 (logging)
- 单元测试

**Person B:**
- 双管道合并查询（向量+SQL结果拼接）
- 对话历史管理
- 多 ticker 查询支持（"我关注的股票里哪个风险最大"）

**✅ 里程碑:** MVP 功能完整可演示

---

#### Week 5 (4/12 - 4/19)

**Person A:**
- 多 ticker 并行优化
- 集成测试

**Person B:**
- 建议卡片样式 + 数据源标注
- UI 响应式布局

**📝 Medium 第1篇发布:** "Building a RAG-Powered Quant Trading Agent with pgvector"

---

### Phase 3: 部署上线 (Week 6-8)

#### Week 6 (4/19 - 4/26)

**Person A:** GitHub Actions 优化 + Embedding 缓存
**Person B:** Streamlit Community Cloud 部署 + secrets 配置

**✅ 里程碑:** 线上可访问

---

#### Week 7-8 (4/26 - 5/10)

**Person A:** 性能优化 + 数据质量打磨
**Person B:** UX 优化 + 线上 bug 修复

**📝 Medium 第2篇发布:** "pgvector vs Dedicated Vector DBs: Why PostgreSQL is Enough for RAG"

---

### Phase 4: 开源 & 收尾 (Week 9-12)

#### Week 9-10 (5/10 - 5/24)

**共同:**
- README.md（架构图 + Quick Start + 截图/GIF）
- CONTRIBUTING.md + LICENSE (MIT) + .env.example
- 代码注释 + type hints + docstrings
- GitHub Release v1.0

---

#### Week 11-12 (5/24 - 6/07)

**共同:**
- Medium 第3篇: "Deploying a Quant AI Agent for Free with Supabase + Streamlit Cloud"
- Reddit 推广 (r/algotrading, r/Python)
- Buffer week 处理延期

**🎯 6/07 Feature Freeze**
**🎯 6/10 正式发布 🚀**

---

## 接口契约

两人并行开发的前提 — Day 1 定死这些接口：

### Embedder 接口
```python
class Embedder:
    def encode(self, texts: list[str]) -> np.ndarray:
        """批量编码，返回 shape (N, 384) 的 numpy array"""
        ...
    
    def encode_query(self, query: str) -> list[float]:
        """单条查询编码，返回 384 维 list"""
        ...
```

### Store 接口
```python
# 写入
def upsert_documents(docs: list[dict], embeddings: np.ndarray) -> int:
    """写入文档+向量到 documents 表，返回写入数量"""

def upsert_earnings(ticker: str, quarter: str, eps: float, revenue: int, ...) -> None:
    """写入/更新 earnings 表"""

# 读取
def semantic_search(query_embedding: list[float], tickers: list[str], top_k: int = 5) -> list[dict]:
    """pgvector 语义检索，返回 [{content, title, date, similarity, ...}]"""

def get_earnings(ticker: str, limit: int = 4) -> list[dict]:
    """查询最近N季度财务数据"""

# 用户
def add_to_watchlist(user_id: str, ticker: str) -> None:
def remove_from_watchlist(user_id: str, ticker: str) -> None:
def get_watchlist(user_id: str) -> list[str]:
def get_active_tickers() -> list[str]:
```

### Document Schema
```python
{
    "id": "finnhub_12345",           # 唯一ID
    "content": "Apple reports...",    # 原始文本
    "ticker": "AAPL",                # 大写
    "date": "2026-03-15",            # ISO格式
    "source": "finnhub",             # finnhub | edgar | fmp
    "doc_type": "news",              # news | 10-Q | 10-K | earnings
    "section": null,                 # risk_factors | mda | null
    "title": "Apple reports..."      # 标题
}
```

---

## API 文档汇总

| API | 文档 | 注册 | 免费限制 |
|---|---|---|---|
| **Finnhub** | https://finnhub.io/docs/api | https://finnhub.io/register | 60次/分钟 |
| **FMP** | https://site.financialmodelingprep.com/developer/docs | https://site.financialmodelingprep.com/developer | 250次/天 |
| **SEC EDGAR** | https://www.sec.gov/edgar/sec-api-documentation | 无需注册 | 10次/秒 |
| **KIMI (Moonshot)** | https://platform.moonshot.cn/docs/api/chat | https://platform.moonshot.cn/console | 按量付费 |

### 项目要用的 Finnhub 免费 Endpoints:
- `GET /company-news` — 公司新闻（免费1年历史）
- `GET /stock/earnings` — Earnings Surprise（免费最近4季度）
- `GET /calendar/earnings` — 财报日历
- `GET /stock/financials-reported` — 财务数据（XBRL）
- `GET /stock/filings` — SEC Filing 列表
- `GET /stock/metric?metric=all` — 基础财务指标

### 项目要用的 FMP 免费 Endpoints:
- `GET /stable/income-statement` — 利润表
- `GET /stable/balance-sheet-statement` — 资产负债表
- `GET /stable/key-metrics` — 关键财务指标
- `GET /stable/quote` — 实时报价
- `GET /stable/ratios` — 财务比率

### SEC EDGAR (无需 Key):
- `https://data.sec.gov/submissions/CIK{CIK}.json` — 公司提交历史
- `https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json` — 全部财务数据

### KIMI:
- `POST https://api.moonshot.cn/v1/chat/completions` — 兼容 OpenAI SDK
- 模型: `moonshot-v1-8k` (MVP) / `moonshot-v1-32k` (长文本)

---

## 成本估算

```
Supabase Free Tier:        $0  (500MB 存储 + pgvector)
Streamlit Community Cloud: $0  (免费部署)
GitHub Actions:            $0  (2000 分钟/月)
Finnhub:                   $0  (免费 tier)
FMP:                       $0  (免费 tier)
SEC EDGAR:                 $0  (完全免费)
KIMI API:                  ~$10-20 (开发+测试+线上)
域名 (可选):               $12

预计总花费:                $10-30
剩余 Budget:               $970+
```

---

## 协作规则

### Git 分支策略
```
main        ← 只通过 PR 合并，始终可运行
├── feat/news-pipeline         (A)
├── feat/edgar-parser          (A)
├── feat/scheduler             (A)
├── feat/auth                  (B)
├── feat/retriever             (B)
├── feat/ui                    (B)
├── feat/deploy                (B)
└── ...
```

### PR 规则
- 每个 PR < 300 行
- 对方必须 Review
- 有冲突当天解决
- CI 通过才能合并

### 每日 Standup (5分钟，微信/Discord)
1. 昨天做了什么
2. 今天做什么
3. 卡在哪里

### 每周集成 (周末30分钟)
1. 合并双方代码到 main
2. 跑一遍完整流程
3. 记录 bug → 分配到下周

---

## Medium 文章计划

| # | 标题 | 主写 | 发布时间 |
|---|---|---|---|
| 1 | "Building a RAG-Powered Quant Trading Agent with pgvector" | 共同 | Week 5 (4/19) |
| 2 | "pgvector vs Dedicated Vector DBs: Why PostgreSQL is Enough for RAG" | Person A | Week 8 (5/10) |
| 3 | "Deploying a Quant AI Agent for Free with Supabase + Streamlit Cloud" | Person B | Week 11 (5/31) |
