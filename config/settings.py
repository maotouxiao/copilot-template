"""
QuantAgent Configuration

Loads environment variables and provides app-wide settings.
"""
import os
from dotenv import load_dotenv

load_dotenv()


# === API Keys ===
FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")
FMP_API_KEY = os.getenv("FMP_API_KEY", "")
MOONSHOT_API_KEY = os.getenv("MOONSHOT_API_KEY", "")

# === Supabase ===
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")

# === Embedding ===
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "384"))

# === KIMI / Moonshot ===
KIMI_MODEL = os.getenv("KIMI_MODEL", "moonshot-v1-8k")
KIMI_BASE_URL = "https://api.moonshot.cn/v1"
KIMI_TEMPERATURE = float(os.getenv("KIMI_TEMPERATURE", "0.3"))
KIMI_MAX_TOKENS = int(os.getenv("KIMI_MAX_TOKENS", "2048"))

# === App ===
DEFAULT_TICKERS = os.getenv("DEFAULT_TICKERS", "AAPL,MSFT,NVDA").split(",")

# === SEC EDGAR ===
EDGAR_USER_AGENT = "QuantAgent admin@quantagent.dev"
EDGAR_BASE_URL = "https://data.sec.gov"
