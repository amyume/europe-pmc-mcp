
from mcp.server.mcpserver import MCPServer

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.services.articles import ArticleService
from europe_pmc_mcp.tools.error_handler import handle_europe_pmc_errors


def register_article_tools(
    mcp: MCPServer,
    client: EuropePmcClient,
) -> None:
    """Registra as ferramentas de artigos usando o cliente recebido."""

    service = ArticleService(client)

    @mcp.tool()
    @handle_europe_pmc_errors
    def search_articles(
        query: str,
        page_size: int = 10,
        search_mode: str = "all",
        cursor_mark: str = "*",
    ) -> dict:
        """
        Pesquisa artigos científicos na Europe PMC.

        Modos de pesquisa:
        - all: pesquisa geral e consultas avançadas.
        - title: pesquisa somente no título.
        - title_abstract: pesquisa no título ou resumo.

        Para consultar a próxima página, informe o cursor
        retornado anteriormente em next_cursor_mark.
        """

        return service.search_articles(
            query=query,
            page_size=page_size,
            search_mode=search_mode,
            cursor_mark=cursor_mark,
        )

    @mcp.tool()
    @handle_europe_pmc_errors
    def get_article(source: str, article_id: str) -> dict:
        """Consulta os detalhes de um artigo científico na Europe PMC."""

        return service.get_article(
            source=source,
            article_id=article_id,
        )
