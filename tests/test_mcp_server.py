
import importlib
import json
from unittest.mock import MagicMock, patch

import pytest

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError

import europe_pmc_mcp.server as server_module

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.exceptions import EuropePmcError
from europe_pmc_mcp.tools.articles import register_article_tools


@pytest.fixture
def test_mcp():
    """Cria um servidor MCP isolado para os testes."""

    mcp = MCPServer("Test Europe PMC")
    client = MagicMock(spec=EuropePmcClient)

    register_article_tools(mcp, client)

    return mcp


def test_mcp_server_initialization():
    mock_mcp = MagicMock()

    with patch(
        "europe_pmc_mcp.server.MCPServer",
        return_value=mock_mcp,
    ):
        with patch(
            "europe_pmc_mcp.server.EuropePmcClient",
        ):
            server_module.main()

    assert mock_mcp.run.called


@pytest.mark.anyio
async def test_search_articles_tool_is_registered(test_mcp):
    tools = await test_mcp.list_tools()

    tool_names = [tool.name for tool in tools]

    assert "search_articles" in tool_names


@pytest.mark.anyio
async def test_search_articles_tool_execution(test_mcp):
    expected_result = {
        "total_results": 1,
        "articles": [
            {
                "id": "12345",
                "source": "MED",
                "title": "Example article",
            }
        ],
    }

    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.search_articles",
        return_value=expected_result,
    ) as mock_search:

        result = await test_mcp.call_tool(
            name="search_articles",
            arguments={
                "query": "malaria",
                "page_size": 2,
                "search_mode": "title",
            },
        )

        mock_search.assert_called_once_with(
            query="malaria",
            page_size=2,
            search_mode="title",
            cursor_mark="*",
        )

        assert result.is_error is False
        assert len(result.content) == 1

        content = result.content[0]

        assert content.type == "text"

        response_data = json.loads(content.text)

        assert response_data == expected_result


@pytest.mark.anyio
async def test_get_article_tool_is_registered(test_mcp):
    tools = await test_mcp.list_tools()

    tool_names = [tool.name for tool in tools]

    assert "get_article" in tool_names


@pytest.mark.anyio
async def test_get_article_tool_execution(test_mcp):
    expected_result = {
        "id": "12345",
        "source": "MED",
        "title": "Example article",
        "authors": "Smith J",
        "journal": "Example Journal",
        "publication_year": "2025",
        "doi": "10.1234/example",
        "pmid": "12345",
        "pmcid": None,
        "abstract": "Example abstract.",
    }

    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.get_article",
        return_value=expected_result,
    ) as mock_get_article:

        result = await test_mcp.call_tool(
            name="get_article",
            arguments={
                "source": "MED",
                "article_id": "12345",
            },
        )

        mock_get_article.assert_called_once_with(
            source="MED",
            article_id="12345",
        )

        assert result.is_error is False
        assert len(result.content) == 1

        content = result.content[0]

        assert content.type == "text"

        response_data = json.loads(content.text)

        assert response_data == expected_result


@pytest.mark.anyio
async def test_search_articles_uses_default_search_mode(test_mcp):
    expected_result = {
        "total_results": 0,
        "articles": [],
    }

    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.search_articles",
        return_value=expected_result,
    ) as mock_search:

        result = await test_mcp.call_tool(
            name="search_articles",
            arguments={
                "query": "malaria",
                "page_size": 2,
            },
        )

        mock_search.assert_called_once_with(
            query="malaria",
            page_size=2,
            search_mode="all",
            cursor_mark="*",
        )

        assert result.is_error is False
        assert json.loads(result.content[0].text) == expected_result


@pytest.mark.anyio
async def test_search_articles_tool_forwards_cursor_mark(test_mcp):
    expected_result = {
        "total_results": 25,
        "articles": [],
        "next_cursor_mark": "cursor-page-3",
    }

    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.search_articles",
        return_value=expected_result,
    ) as mock_search:

        result = await test_mcp.call_tool(
            name="search_articles",
            arguments={
                "query": "malaria",
                "page_size": 10,
                "cursor_mark": "cursor-page-2",
            },
        )

        mock_search.assert_called_once_with(
            query="malaria",
            page_size=10,
            search_mode="all",
            cursor_mark="cursor-page-2",
        )

        assert result.is_error is False
        assert json.loads(result.content[0].text) == expected_result


@pytest.mark.anyio
async def test_search_articles_converts_europe_pmc_error(test_mcp):
    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.search_articles",
        side_effect=EuropePmcError("Erro de comunicação."),
    ):
        with pytest.raises(ToolError):
            await test_mcp.call_tool(
                name="search_articles",
                arguments={"query": "malaria"},
            )


@pytest.mark.anyio
async def test_search_articles_converts_value_error(test_mcp):
    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.search_articles",
        side_effect=ValueError("Consulta inválida."),
    ):
        with pytest.raises(ToolError):
            await test_mcp.call_tool(
                name="search_articles",
                arguments={"query": "malaria"},
            )


@pytest.mark.anyio
async def test_search_articles_does_not_convert_unexpected_errors(test_mcp):
    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.search_articles",
        side_effect=RuntimeError("Erro inesperado."),
    ):
        with pytest.raises(UnexpectedToolError):
            await test_mcp.call_tool(
                name="search_articles",
                arguments={"query": "malaria"},
            )


@pytest.mark.anyio
async def test_get_article_converts_europe_pmc_error(test_mcp):
    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.get_article",
        side_effect=EuropePmcError("Erro de comunicação."),
    ):
        with pytest.raises(ToolError):
            await test_mcp.call_tool(
                name="get_article",
                arguments={
                    "source": "MED",
                    "article_id": "12345",
                },
            )


@pytest.mark.anyio
async def test_get_article_converts_value_error(test_mcp):
    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.get_article",
        side_effect=ValueError("Identificador inválido."),
    ):
        with pytest.raises(ToolError):
            await test_mcp.call_tool(
                name="get_article",
                arguments={
                    "source": "MED",
                    "article_id": "12345",
                },
            )


@pytest.mark.anyio
async def test_get_article_does_not_convert_unexpected_errors(test_mcp):
    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService.get_article",
        side_effect=RuntimeError("Erro inesperado."),
    ):
        with pytest.raises(UnexpectedToolError):
            await test_mcp.call_tool(
                name="get_article",
                arguments={
                    "source": "MED",
                    "article_id": "12345",
                },
            )


@pytest.mark.anyio
async def test_article_tools_share_the_same_service_instance():
    test_server = MCPServer("Test Europe PMC")
    client = MagicMock(spec=EuropePmcClient)
    service = MagicMock()

    service.search_articles.return_value = {
        "total_results": 0,
        "articles": [],
    }

    service.get_article.return_value = {
        "id": "12345",
        "title": "Example article",
    }

    with patch(
        "europe_pmc_mcp.tools.articles.ArticleService",
        return_value=service,
    ) as mock_service_class:

        register_article_tools(test_server, client)

        mock_service_class.assert_called_once_with(client)

        await test_server.call_tool(
            name="search_articles",
            arguments={"query": "malaria"},
        )

        await test_server.call_tool(
            name="get_article",
            arguments={
                "source": "MED",
                "article_id": "12345",
            },
        )

        service.search_articles.assert_called_once()
        service.get_article.assert_called_once()

        assert mock_service_class.call_count == 1


def test_client_is_closed_after_server_stops():
    mock_client = MagicMock()
    mock_mcp = MagicMock()

    with patch(
        "europe_pmc_mcp.server.MCPServer",
        return_value=mock_mcp,
    ):
        with patch(
            "europe_pmc_mcp.server.EuropePmcClient",
            return_value=mock_client,
        ):
            server_module.main()

    mock_mcp.run.assert_called_once_with(transport="stdio")
    mock_client.close.assert_called_once()


def test_client_is_closed_when_server_raises_exception():
    mock_client = MagicMock()
    mock_mcp = MagicMock()

    mock_mcp.run.side_effect = RuntimeError(
        "Erro inesperado no servidor"
    )

    with patch(
        "europe_pmc_mcp.server.MCPServer",
        return_value=mock_mcp,
    ):
        with patch(
            "europe_pmc_mcp.server.EuropePmcClient",
            return_value=mock_client,
        ):
            with pytest.raises(RuntimeError):
                server_module.main()

    mock_client.close.assert_called_once()


def test_importing_server_does_not_create_client():
    with patch(
        "europe_pmc_mcp.server.EuropePmcClient"
    ) as mock_client_class:

        importlib.reload(server_module)

        mock_client_class.assert_not_called()
