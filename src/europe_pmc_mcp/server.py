
from mcp.server.mcpserver import MCPServer

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.services.articles import ArticleService
import logging
import sys

logging.basicConfig(
    level=logging.ERROR,
    stream=sys.stderr,
    format="%(levelname)s - %(name)s - %(message)s",
)

logger = logging.getLogger(__name__)


mcp = MCPServer("Europe PMC")





@mcp.tool()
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

    client = EuropePmcClient()
    service = ArticleService(client)

    try:
        return service.search_articles(
            query=query,
            page_size=page_size,
            search_mode=search_mode,
            cursor_mark=cursor_mark,
        )

    except Exception:
        logger.exception(
            "Erro ao pesquisar artigos na Europe PMC."
        )
        raise

    finally:
        client.close()




@mcp.tool()
def get_article(source: str, article_id: str) -> dict:
    """Consulta os detalhes de um artigo científico na Europe PMC."""

    client = EuropePmcClient()
    service = ArticleService(client)

    try:
        return service.get_article(
            source=source,
            article_id=article_id,
        )
    finally:
        client.close()


def main() -> None:
    """Inicializa o servidor MCP usando o transporte stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
