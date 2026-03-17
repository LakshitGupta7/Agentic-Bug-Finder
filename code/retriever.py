import asyncio
from typing import List, Dict, Any

from fastmcp import Client
from fastmcp.client.transports import SSETransport


class MCPRetriever:
    def __init__(self) -> None:
        self.transport = SSETransport(url="http://127.0.0.1:8003/sse")
        self.client = Client(self.transport)

    def build_query(self, context: str, line_text: str, bug_type: str) -> str:
        parts = []

        if context and context.strip():
            parts.append(f"Context: {context.strip()}")

        if bug_type and bug_type.strip():
            parts.append(f"Detected bug type: {bug_type.strip()}")

        if line_text and line_text.strip():
            parts.append(f"Suspicious line: {line_text.strip()}")

        parts.append("Find relevant documentation, correct API usage, and likely bug explanation.")

        return "\n".join(parts)

    async def _search_async(self, query: str) -> List[Dict[str, Any]]:
        async with self.client:
            result = await self.client.call_tool(
                "search_documents",
                {"query": query}
            )

            # Best-case: normalized data field already exists
            if hasattr(result, "data") and isinstance(result.data, list):
                return result.data

            # Alternate structure
            if hasattr(result, "structured_content"):
                sc = result.structured_content
                if isinstance(sc, dict) and "result" in sc and isinstance(sc["result"], list):
                    return sc["result"]

            # Text content fallback
            if hasattr(result, "content"):
                extracted = []
                for item in result.content:
                    text = getattr(item, "text", None)
                    if text:
                        extracted.append({"text": text, "score": 0.0})
                if extracted:
                    return extracted

            return [{"text": str(result), "score": 0.0}]

    def search(self, context: str, line_text: str, bug_type: str) -> List[Dict[str, Any]]:
        query = self.build_query(context, line_text, bug_type)
        return asyncio.run(self._search_async(query))