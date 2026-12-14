
import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "europe_pmc_mcp.server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 1. Listar ferramentas disponíveis
            tools = await session.list_tools()

            print("Ferramentas disponíveis:")

            for tool in tools.tools:
                print(f"- {tool.name}")

            # 2. Pesquisar artigos científicos
            print("\nConsultando artigos científicos...")

            search_result = await session.call_tool(
                name="search_articles",
                arguments={
                    "query": "malaria AND vaccine",
                    "page_size": 3,
                    "search_mode": "title",
                },
            )

            if search_result.is_error:
                print("Erro ao pesquisar artigos.")

                for content in search_result.content:
                    if content.type == "text":
                        print(content.text)

                return

            search_content = next(
                (
                    content
                    for content in search_result.content
                    if content.type == "text"
                ),
                None,
            )

            if search_content is None:
                print("A pesquisa não retornou conteúdo textual.")
                return

            search_data = json.loads(search_content.text)

            print(
                json.dumps(
                    search_data,
                    indent=2,
                    ensure_ascii=False,
                )
            )

            # 3. Selecionar um artigo da pesquisa
            articles = search_data.get("articles", [])

            if not articles:
                print("Nenhum artigo encontrado.")
                return

            selected_article = articles[0]

            article_source = selected_article["source"]
            article_id = selected_article["id"]

            print("\nConsultando detalhes do artigo...")
            print(f"Fonte: {article_source}")
            print(f"Identificador: {article_id}")

            # 4. Consultar detalhes do artigo
            article_result = await session.call_tool(
                name="get_article",
                arguments={
                    "source": article_source,
                    "article_id": article_id,
                },
            )

            if article_result.is_error:
                print("Erro ao consultar os detalhes do artigo.")

                for content in article_result.content:
                    if content.type == "text":
                        print(content.text)

                return

            for content in article_result.content:
                if content.type == "text":
                    article_data = json.loads(content.text)

                    print(
                        json.dumps(
                            article_data,
                            indent=2,
                            ensure_ascii=False,
                        )
                    )


if __name__ == "__main__":
    asyncio.run(main())
