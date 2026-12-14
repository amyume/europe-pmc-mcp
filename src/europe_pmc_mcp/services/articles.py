
from typing import Any

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
import re


def normalize_article(article: dict[str, Any]) -> dict[str, Any]:
    """Normalize article metadata returned by Europe PMC."""

    journal_info = article.get("journalInfo") or {}
    journal = journal_info.get("journal") or {}

    journal_title = (
        article.get("journalTitle")
        or journal.get("title")
    )

    return {
        "id": article.get("id"),
        "source": article.get("source"),
        "title": article.get("title"),
        "authors": article.get("authorString"),
        "journal": journal_title,
        "publication_year": article.get("pubYear"),
        "doi": article.get("doi"),
        "pmid": article.get("pmid"),
        "pmcid": article.get("pmcid"),
        "abstract": article.get("abstractText"),
    }



def build_search_query(
    query: str,
    search_mode: str = "all",
) -> str:
    """Constrói uma consulta para a Europe PMC."""

    query = query.strip()

    if not query:
        raise ValueError("A consulta não pode estar vazia.")

    valid_modes = {"all", "title", "title_abstract"}

    if search_mode not in valid_modes:
        raise ValueError(
            f"Modo de pesquisa inválido: {search_mode}"
        )

    if search_mode == "all":
        return query

    # Detecta expressões que já possuem campos explícitos.
    explicit_field_pattern = r"\b[A-Za-z_][A-Za-z0-9_]*\s*:"

    if re.search(explicit_field_pattern, query):
        raise ValueError(
            "Consultas com campos explícitos devem "
            "utilizar search_mode='all'."
        )

    is_simple_term = (
        " " not in query
        and "(" not in query
        and ")" not in query
        and '"' not in query
    )

    expression = query if is_simple_term else f"({query})"

    if search_mode == "title":
        return f"TITLE:{expression}"

    return (
        f"(TITLE:{expression} "
        f"OR ABSTRACT:{expression})"
    )



class ArticleService:
    def __init__(self, client: EuropePmcClient) -> None:
        self._client = client

    
    
    
    def search_articles(
        self,
        query: str,
        page_size: int = 10,
        search_mode: str = "all",
        cursor_mark: str = "*",
    ) -> dict:
        formatted_query = build_search_query(
            query=query,
            search_mode=search_mode,
        )

        response = self._client.search(
            query=formatted_query,
            page_size=page_size,
            cursor_mark=cursor_mark,
        )

        articles = response["resultList"]["result"]

        return {
            "total_results": response["hitCount"],
            "articles": [
                normalize_article(article)
                for article in articles
            ],
            "next_cursor_mark": response.get("nextCursorMark"),
        }


    def get_article(
        self,
        source: str,
        article_id: str,
    ) -> dict:
        response = self._client.get_article(
            source=source,
            article_id=article_id,
        )

        article = response["result"]

        return normalize_article(article)


