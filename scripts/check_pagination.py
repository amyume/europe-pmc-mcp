
from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.services.articles import ArticleService


def main():
    client = EuropePmcClient()
    service = ArticleService(client)

    try:
        print("Consultando a primeira página...")

        first_page = service.search_articles(
            query="malaria",
            page_size=3,
        )

        print(f"Total de resultados: {first_page['total_results']}")

        for article in first_page["articles"]:
            print(f"- {article['id']}: {article['title']}")

        cursor = first_page["next_cursor_mark"]

        if not cursor or cursor == "*":
            print("Não há cursor para avançar.")
            return

        print("\nConsultando a segunda página...")

        second_page = service.search_articles(
            query="malaria",
            page_size=3,
            cursor_mark=cursor,
        )

        for article in second_page["articles"]:
            print(f"- {article['id']}: {article['title']}")

        first_ids = {
            (article["source"], article["id"])
            for article in first_page["articles"]
        }

        second_ids = {
            (article["source"], article["id"])
            for article in second_page["articles"]
        }

        assert first_ids.isdisjoint(second_ids), (
            "As páginas retornaram artigos repetidos."
        )

        print("\nPaginação validada com sucesso!")

    finally:
        client.close()


if __name__ == "__main__":
    main()
