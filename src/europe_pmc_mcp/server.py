
import logging
import sys

from mcp.server.mcpserver import MCPServer

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.tools.articles import register_article_tools


logging.basicConfig(
    level=logging.ERROR,
    stream=sys.stderr,
    format="%(levelname)s - %(name)s - %(message)s",
)


def main() -> None:
    """Inicializa e executa o servidor MCP."""

    mcp = MCPServer("Europe PMC")
    client = EuropePmcClient()

    register_article_tools(mcp, client)

    try:
        mcp.run(transport="stdio")
    finally:
        client.close()


if __name__ == "__main__":
    main()
