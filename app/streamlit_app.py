"""
QuantAgent - Streamlit UI
A chatbot-style interface for quantitative trading analysis.
"""

import streamlit as st
from orchestrator.orchestrator import Orchestrator
from store.db import DatabaseStore

# ──────────────── Page Config ────────────────

st.set_page_config(
    page_title="QuantAgent",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────── Session State Init ────────────────


def init_session():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "user_id" not in st.session_state:
        st.session_state.user_id = "demo-user"  # TODO: Replace with Supabase Auth
    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = Orchestrator()
    if "db" not in st.session_state:
        st.session_state.db = DatabaseStore()


init_session()

# ──────────────── Sidebar ────────────────

with st.sidebar:
    st.title("📈 QuantAgent")
    st.caption("AI-powered quantitative trading assistant")

    st.divider()

    # ── Watchlist Management ──
    st.subheader("🔖 关注列表")
    watchlist = st.session_state.db.get_watchlist(st.session_state.user_id)

    if watchlist:
        for ticker in watchlist:
            col1, col2 = st.columns([3, 1])
            col1.write(f"**{ticker}**")
            if col2.button("✕", key=f"rm_{ticker}"):
                st.session_state.db.remove_from_watchlist(
                    st.session_state.user_id, ticker
                )
                st.rerun()
    else:
        st.info("暂无关注的股票")

    # Add ticker
    new_ticker = st.text_input("添加股票代码", placeholder="例如: AAPL")
    if st.button("➕ 添加") and new_ticker:
        st.session_state.db.add_to_watchlist(
            st.session_state.user_id, new_ticker.upper().strip()
        )
        st.rerun()

    st.divider()

    # ── Quick Actions ──
    st.subheader("⚡ 快捷操作")
    if st.button("📰 今日简报"):
        digest_query = "今日简报"
        st.session_state.messages.append({"role": "user", "content": digest_query})

    if st.button("🗑️ 清空对话"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption("Powered by KIMI + pgvector")

# ──────────────── Chat UI ────────────────

st.title("💬 对话")

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input
if prompt := st.chat_input("输入你的问题，例如: AAPL最近有什么新闻？"):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("分析中..."):
            try:
                # Stream response
                response_placeholder = st.empty()
                full_response = ""
                for chunk in st.session_state.orchestrator.answer_stream(
                    query=prompt,
                    user_id=st.session_state.user_id,
                ):
                    full_response += chunk
                    response_placeholder.markdown(full_response + "▌")
                response_placeholder.markdown(full_response)
            except Exception as e:
                full_response = f"⚠️ 出错了: {str(e)}"
                st.error(full_response)

    # Save assistant response
    st.session_state.messages.append(
        {"role": "assistant", "content": full_response}
    )
