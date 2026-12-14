
from pprint import pprint

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.services.articles import ArticleService


def main() -> None:
    client = EuropePmcClient(timeout=15.0)
    service = ArticleService(client)

    try:
        print("Consultando a Europe PMC...")

        result = service.search_articles(
            query="malaria",
            page_size=2,
        )

        print("\nTotal de resultados:")
        print(result["total_results"])

        print("\nArtigos normalizados:")
        pprint(result["articles"])

        articles = result["articles"]

        if articles:
            first_article = articles[0]

            print("\nConsultando detalhes do primeiro artigo...")

            details = service.get_article(
                source=first_article["source"],
                article_id=first_article["id"],
            )   

            print("\nDetalhes normalizados:")
            pprint(details)

    finally:
        client.close()


if __name__ == "__main__":
    main()
