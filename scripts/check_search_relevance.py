
from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient


def main() -> None:
    queries = [
        "malaria",
        "TITLE:malaria",
        "TITLE:malaria OR ABSTRACT:malaria",
    ]

    client = EuropePmcClient()

    try:
        for query in queries:
            print(f"\nConsulta: {query}")

            response = client.search(
                query=query,
                page_size=3,
            )

            articles = response["resultList"]["result"]

            print(f"Total de resultados: {response['hitCount']}")

            for article in articles:
                print(f"- {article.get('title')}")

    finally:
        client.close()


if __name__ == "__main__":
    main()
