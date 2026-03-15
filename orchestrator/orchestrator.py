"""
Orchestrator
The brain of QuantAgent. Coordinates: Router → Retriever → Prompt → LLM → Response.
This replaces what LangChain would do — we keep it simple and transparent.
"""

import logging
from typing import Generator

from orchestrator.router import QueryRouter
from retriever.retriever import Retriever
from generator.kimi import KimiClient
from store.db import DatabaseStore
from config.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, DAILY_DIGEST_PROMPT

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Main orchestrator for QuantAgent.

    Flow:
    1. Router classifies user query → mode + tickers
    2. Retriever fetches context (vector + SQL)
    3. PromptBuilder assembles final prompt
    4. KimiClient generates response
    5. Return to user
    """

    def __init__(self):
        self.router = QueryRouter()
        self.retriever = Retriever()
        self.llm = KimiClient()
        self.db = DatabaseStore()

    def answer(self, query: str, user_id: str) -> str:
        """
        Process a user query end-to-end.

        Args:
            query: User's natural language question
            user_id: Authenticated user ID (for watchlist scoping)

        Returns:
            LLM-generated response string
        """
        # Step 1: Route
        route = self.router.route(query)
        mode = route["mode"]
        tickers = route["tickers"]
        intent = route["intent"]

        logger.info(f"Query routed: mode={mode}, tickers={tickers}, intent={intent}")

        # If no tickers detected, use user's watchlist
        if not tickers:
            tickers = self.db.get_watchlist(user_id)
            logger.info(f"No tickers in query, using watchlist: {tickers}")

        # Step 2: Retrieve context
        if len(tickers) == 1:
            context = self.retriever.retrieve(
                query=query, ticker=tickers[0], mode=mode
            )
        elif tickers:
            context = self.retriever.retrieve_for_tickers(
                query=query, tickers=tickers
            )
        else:
            context = self.retriever.retrieve(query=query, mode="semantic")

        # Step 3: Build prompt
        user_prompt = USER_PROMPT_TEMPLATE.format(
            context=context, query=query
        )

        # Step 4: Generate
        response = self.llm.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        return response

    def answer_stream(
        self, query: str, user_id: str
    ) -> Generator[str, None, None]:
        """
        Stream a response token-by-token for Streamlit UI.

        Args:
            query: User's question
            user_id: User ID

        Yields:
            Text chunks
        """
        # Route + Retrieve (same as answer)
        route = self.router.route(query)
        tickers = route["tickers"] or self.db.get_watchlist(user_id)
        mode = route["mode"]

        if len(tickers) == 1:
            context = self.retriever.retrieve(
                query=query, ticker=tickers[0], mode=mode
            )
        elif tickers:
            context = self.retriever.retrieve_for_tickers(
                query=query, tickers=tickers
            )
        else:
            context = self.retriever.retrieve(query=query, mode="semantic")

        user_prompt = USER_PROMPT_TEMPLATE.format(
            context=context, query=query
        )

        # Stream response
        yield from self.llm.generate_stream(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

    def daily_digest(self, user_id: str) -> str:
        """
        Generate a daily digest for a user's watchlist.

        Args:
            user_id: User ID

        Returns:
            Daily digest text
        """
        tickers = self.db.get_watchlist(user_id)
        if not tickers:
            return "您的关注列表为空，请先添加股票。"

        context = self.retriever.retrieve_for_tickers(
            query="today's news and recent earnings",
            tickers=tickers,
            top_k_per_ticker=3,
        )

        prompt = DAILY_DIGEST_PROMPT.format(
            context=context,
            tickers=", ".join(tickers),
        )

        return self.llm.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
        )
