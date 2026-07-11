import asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession
from llm_manager import LLMManager  # Kendi LLMManager'ın


async def main():
    # 1. LLM Yöneticiyi başlat
    llm = LLMManager()

    # Sunucu yolu (VENV yolunun doğru olduğundan emin ol)
    server_params = StdioServerParameters(
        command="C:/PythonProject/.venv/Scripts/python.exe",
        args=["C:/PythonProject/mcp_server.py"]
    )

    print("🔄 MCP Sunucusuna bağlanılıyor...")

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Sunucudaki araçları listele
            tools_response = await session.list_tools()
            print("\n🛠️ Sunucunun Sunduğu Araçlar:")
            for tool in tools_response.tools:
                print(f" - {tool.name}: {tool.description}")

            # KULLANICI SORUSU (Bunu dinamik alabiliriz)
            soru = "Bugün kameralarda neler oldu, saatlik yoğunluk nedir ve en son ne yakalandı?"
            print(f"\n🧠 Soru: {soru}")

            # İki aracı da çekelim ki LLM tam analiz yapabilsin
            stat_result = await session.call_tool("get_detailed_statistics", arguments={})
            recent_result = await session.call_tool("get_recent_activity", arguments={})

            tum_veri = f"SAATLİK İSTATİSTİKLER:\n{stat_result.content[0].text}\n\nSON AKTİVİTELER:\n{recent_result.content[0].text}"

            # LLM'e gönder
            prompt = f"Sen bir güvenlik analistisin. İşte sistemden gelen veriler:\n{tum_veri}\n\nLütfen bunları analiz et, saatlik yoğunluğu yorumla ve güvenlik açısından bir rapor sun."

            print(f"\n🤖 {llm.provider.upper()} analiz ediyor...")
            analiz = llm.generate(prompt)

            print("\n📝 GÜVENLİK ANALİZ RAPORU:")
            print(analiz)


if __name__ == "__main__":
    asyncio.run(main())