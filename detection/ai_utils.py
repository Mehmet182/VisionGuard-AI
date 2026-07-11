import asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession
from llm_manager import LLMManager


async def run_ai_analysis(user_query):
    """MCP üzerinden verileri çekip LLM'e analiz ettiren ana fonksiyon."""
    llm = LLMManager()
    server_params = StdioServerParameters(
        command="C:/PythonProject/.venv/Scripts/python.exe",
        args=["C:/PythonProject/mcp_server.py"]
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Verileri çek
            stat = await session.call_tool("get_detailed_statistics", arguments={})
            recent = await session.call_tool("get_recent_activity", arguments={})

            data = f"SAATLİK İSTATİSTİKLER:\n{stat.content[0].text}\n\nSON AKTİVİTELER:\n{recent.content[0].text}"

            # Analizi yap
            prompt = f"Soru: {user_query}\n\nVeriler:\n{data}\n\nAnaliz et ve raporla."
            return llm.generate(prompt)