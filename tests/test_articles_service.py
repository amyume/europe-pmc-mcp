
from europe_pmc_mcp.services.articles import normalize_article
from europe_pmc_mcp.services.articles import ArticleService
from unittest.mock import Mock
import pytest
from europe_pmc_mcp.services.articles import build_search_query

def test_normalize_article_with_complete_metadata():
    article = {
        "id": "123",
        "source": "MED",
        "title": "Example article",
        "authorString": "Smith J, Doe A",
        "journalTitle": "Example Journal",
        "pubYear": "2025",
        "doi": "10.1234/example",
        "pmid": "123",
        "pmcid": "PMC456",
    }

    result = normalize_article(article)

    assert result["id"] == "123"
    assert result["source"] == "MED"
    assert result["authors"] == "Smith J, Doe A"
    assert result["publication_year"] == "2025"
    assert result["doi"] == "10.1234/example"

def test_normalize_article_with_missing_optional_fields():
    article = {
        "id": "PMC456",
        "source": "PMC",
        "title": "Example article",
    }

    result = normalize_article(article)

    assert result["id"] == "PMC456"
    assert result["title"] == "Example article"
    assert result["doi"] is None
    assert result["authors"] is None
    assert result["pmid"] is None


def test_search_articles_normalizes_results():
    client = Mock()

    client.search.return_value = {
        "hitCount": 1,
        "resultList": {
            "result": [
                {
                    "id": "123",
                    "source": "MED",
                    "title": "Example article",
                    "authorString": "Smith J",
                    "pubYear": "2025",
                }
            ]
        },
    }

    service = ArticleService(client)

    result = service.search_articles(
        query="malaria",
        page_size=5,
    )

    assert result["total_results"] == 1
    assert len(result["articles"]) == 1
    assert result["articles"][0]["title"] == "Example article"
    assert result["articles"][0]["authors"] == "Smith J"

    client.search.assert_called_once_with(
        query="malaria",
        page_size=5,
        cursor_mark="*",
    )

def test_get_article_normalizes_details():
    client = Mock()

    client.get_article.return_value = {
        "version": "6.9",
        "hitCount": 1,
        "request": {
            "id": "42685738",
            "source": "MED",
            "resultType": "CORE",
        },
        "result": {
            "id": "42685738",
            "source": "MED",
            "title": "Example article",
            "authorString": "Smith J",
            "pubYear": "2025",
            "doi": "10.1234/example",
        },
    }

    service = ArticleService(client)

    result = service.get_article(
        source="MED",
        article_id="42685738",
    )

    assert result["id"] == "42685738"
    assert result["source"] == "MED"
    assert result["title"] == "Example article"
    assert result["authors"] == "Smith J"
    assert result["doi"] == "10.1234/example"

    client.get_article.assert_called_once_with(
        source="MED",
        article_id="42685738",
    )


def test_normalize_article_with_core_metadata():
    article = {
        "id": "42685738",
        "source": "MED",
        "title": "Example article",
        "authorString": "Smith J",
        "pubYear": "2027",
        "journalInfo": {
            "journal": {
                "title": "Lancet Microbe",
            }
        },
        "abstractText": "Example scientific abstract.",
    }

    result = normalize_article(article)

    assert result["id"] == "42685738"
    assert result["journal"] == "Lancet Microbe"
    assert result["abstract"] == "Example scientific abstract."


@pytest.mark.parametrize(
    "query, search_mode, expected",
    [
        #Consulta simples:
        ("malaria", "all", "malaria"),
        ("malaria", "title", "TITLE:malaria"),
        (
            "malaria",
            "title_abstract",
            "(TITLE:malaria OR ABSTRACT:malaria)",
        ),

        #Consulta booleana:
        (
            "malaria AND vaccine",
            "all",
            "malaria AND vaccine",
        ),
        (
            "malaria AND vaccine",
            "title",
            "TITLE:(malaria AND vaccine)",
        ),
        (
            "malaria AND vaccine",
            "title_abstract",
            (
                "(TITLE:(malaria AND vaccine) "
                "OR ABSTRACT:(malaria AND vaccine))"
            ),
        ),

        #Consulta com agrupamento:
        (
            "(malaria OR dengue) AND vaccine",
            "title",
            "TITLE:((malaria OR dengue) AND vaccine)",
        ),

        #Consulta com frase exata:
        (
            '"machine learning" AND malaria',
            "title",
            'TITLE:("machine learning" AND malaria)',
        ),
    ],
)

def test_build_search_query(query, search_mode, expected):
    result = build_search_query(
        query=query,
        search_mode=search_mode,
    )

    assert result == expected


@pytest.mark.parametrize(
    "query, search_mode",
    [
        ("TITLE:malaria", "title"),
        ("ABSTRACT:malaria", "title_abstract"),
        ("TITLE:malaria AND vaccine", "title"),
        ("PUB_YEAR:[2020 TO 2025]", "title_abstract"),
    ],
)

def test_build_search_query_rejects_explicit_fields(
    query,
    search_mode,
):
    with pytest.raises(
        ValueError,
        match="campos explícitos",
    ):
        build_search_query(
            query=query,
            search_mode=search_mode,
        )

def test_search_articles_applies_search_mode():
    client = Mock()

    client.search.return_value = {
        "hitCount": 1,
        "resultList": {
            "result": [
                {
                    "id": "12345",
                    "source": "MED",
                    "title": "Malaria vaccine research",
                }
            ]
        },
    }

    service = ArticleService(client)

    result = service.search_articles(
        query="malaria AND vaccine",
        page_size=5,
        search_mode="title",
    )

    client.search.assert_called_once_with(
        query="TITLE:(malaria AND vaccine)",
        page_size=5,
        cursor_mark="*",
    )

    assert result["total_results"] == 1
    assert result["articles"][0]["title"] == "Malaria vaccine research"

def test_search_articles_returns_next_cursor_mark():
    client = Mock()

    client.search.return_value = {
        "hitCount": 25,
        "nextCursorMark": "cursor-page-2",
        "resultList": {
            "result": [
                {
                    "id": "12345",
                    "source": "MED",
                    "title": "Malaria research",
                }
            ]
        },
    }

    service = ArticleService(client)

    result = service.search_articles(
        query="malaria",
        page_size=10,
    )

    assert result["total_results"] == 25
    assert len(result["articles"]) == 1
    assert result["next_cursor_mark"] == "cursor-page-2"

def test_search_articles_forwards_cursor_mark():
    client = Mock()

    client.search.return_value = {
        "hitCount": 25,
        "nextCursorMark": "cursor-page-3",
        "resultList": {
            "result": []
        },
    }

    service = ArticleService(client)

    result = service.search_articles(
        query="malaria",
        page_size=10,
        cursor_mark="cursor-page-2",
    )

    client.search.assert_called_once_with(
        query="malaria",
        page_size=10,
        cursor_mark="cursor-page-2",
    )

    assert result["next_cursor_mark"] == "cursor-page-3"

def test_search_articles_raises_error_when_result_list_is_missing():
    client = Mock()

    client.search.return_value = {
        "hitCount": 0,
    }

    service = ArticleService(client)

    with pytest.raises(KeyError):
        service.search_articles(query="malaria")

def test_build_search_query_rejects_invalid_search_mode():
    with pytest.raises(ValueError, match="Modo de pesquisa inválido"):
        build_search_query(
            query="malaria",
            search_mode="invalid",
        )

@pytest.mark.parametrize(
    "query",
    [
        "",
        " ",
        "   ",
    ],
)
def test_build_search_query_rejects_empty_query(query):
    with pytest.raises(ValueError, match="A consulta não pode estar vazia"):
        build_search_query(
            query=query,
            search_mode="all",
        )

def test_search_articles_returns_none_when_next_cursor_mark_is_missing():
    client = Mock()
    client.search.return_value = {
        "hitCount": 0,
        "resultList": {
            "result": [],
        },
    }

    service = ArticleService(client)

    result = service.search_articles(query="malaria")

    assert result["next_cursor_mark"] is None

def test_normalize_article_prefers_journal_title():
    article = {
        "id": "123",
        "journalTitle": "Journal Title Direct",
        "journalInfo": {
            "journal": {
                "title": "Journal Title Nested",
            }
        },
    }

    result = normalize_article(article)

    assert result["journal"] == "Journal Title Direct"

def test_get_article_raises_error_when_result_is_missing():
    client = Mock()
    client.get_article.return_value = {
        "version": "6.9",
        "hitCount": 0,
    }

    service = ArticleService(client)

    with pytest.raises(KeyError):
        service.get_article(
            source="MED",
            article_id="12345",
        )