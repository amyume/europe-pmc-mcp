
import json
from unittest.mock import patch

import pytest
import europe_pmc_mcp.server as server_module

from mcp.server.mcpserver import MCPServer


def test_mcp_server_initialization():
    assert isinstance(server_module.mcp, MCPServer)


@pytest.mark.anyio
async def test_search_articles_tool_is_registered():
    tools = await server_module.mcp.list_tools()

    tool_names = [tool.name for tool in tools]

    assert "search_articles" in tool_names


@pytest.mark.anyio
async def test_search_articles_tool_execution():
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
        "europe_pmc_mcp.server.ArticleService.search_articles",
        return_value=expected_result,
    ) as mock_search:

        result = await server_module.mcp.call_tool(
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
async def test_get_article_tool_is_registered():
    tools = await server_module.mcp.list_tools()

    tool_names = [tool.name for tool in tools]

    assert "get_article" in tool_names


@pytest.mark.anyio
async def test_get_article_tool_execution():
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
        "europe_pmc_mcp.server.ArticleService.get_article",
        return_value=expected_result,
    ) as mock_get_article:

        result = await server_module.mcp.call_tool(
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
async def test_search_articles_uses_default_search_mode():
    expected_result = {
        "total_results": 0,
        "articles": [],
    }

    with patch(
        "europe_pmc_mcp.server.ArticleService.search_articles",
        return_value=expected_result,
    ) as mock_search:

        result = await server_module.mcp.call_tool(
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
async def test_search_articles_tool_forwards_cursor_mark():
    expected_result = {
        "total_results": 25,
        "articles": [],
        "next_cursor_mark": "cursor-page-3",
    }

    with patch(
        "europe_pmc_mcp.server.ArticleService.search_articles",
        return_value=expected_result,
    ) as mock_search:

        result = await server_module.mcp.call_tool(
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
