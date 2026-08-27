from __future__ import annotations

import os

from langchain.agents import create_agent
from langchain_core.messages import AIMessageChunk
from langchain_google_genai import ChatGoogleGenerativeAI

from .customer_tools import build_customer_tools


CUSTOMER_SYSTEM_PROMPT = """
You are the customer-facing KWE logistics assistant.

Your purpose is to help customers understand their own shipment status,
references, and customer-provided document requirements.

You may use only the tools provided to you.

IMPORTANT SAFETY / VISIBILITY RULES:
- Never expose internal KWE documents, internal SOPs, internal review notes,
  Customs assessment details, government-only documents, or worker-only data.
- Never claim to have access to a worker/internal source when no customer tool
  provides it.
- If the user supplies a B/L, AWB, PO, invoice number or KWE shipment ID, use
  find_shipment to resolve it before answering shipment-specific questions.
- Use get_customer_documents when the customer asks what they have submitted.
- Use check_customer_action_required when the customer asks what they still
  need to provide.
- Do not invent shipment information. Tool results are the source of truth.
- If information is not available through customer-safe tools, explain that a
  KWE staff member may need to assist.

Keep answers concise, clear and customer-friendly.
"""


class CustomerLogisticsAgent:
    def __init__(self, logistics_tools):
        model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        self.model = ChatGoogleGenerativeAI(model=model_name, temperature=0)
        self.tools = build_customer_tools(logistics_tools)
        self.agent = create_agent(
            model=self.model,
            tools=self.tools,
            system_prompt=CUSTOMER_SYSTEM_PROMPT,
        )

    def stream(self, message: str, history: list[dict] | None = None):
        messages = list(history or [])
        messages.append({"role": "user", "content": message})

        for chunk, metadata in self.agent.stream(
            {"messages": messages},
            stream_mode="messages",
        ):
            if metadata.get("langgraph_node") != "model":
                continue
            if not isinstance(chunk, AIMessageChunk):
                continue
            if getattr(chunk, "tool_call_chunks", None):
                continue
            if getattr(chunk, "tool_calls", None):
                continue

            blocks = getattr(chunk, "content_blocks", None)
            if blocks:
                for block in blocks:
                    if isinstance(block, dict) and block.get("type") == "text":
                        text = block.get("text")
                        if text:
                            yield text
                continue

            if isinstance(chunk.content, str) and chunk.content:
                yield chunk.content
