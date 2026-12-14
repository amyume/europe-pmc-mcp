
from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.services.articles import build_search_query


def main() -> None:
    scenarios = [
        {
            "query": "malaria",
            "search_mode": "title",
        },
        {
            "query": "malaria AND vaccine",
            "search_mode": "title",
        },
        {
            "query": "(malaria OR dengue) AND vaccine",
            "search_mode": "title",
        },
        {
            "query": '"machine learning" AND malaria',
            "search_mode": "title_abstract",
        },
    ]

    client = EuropePmcClient()

    try:
        for scenario in scenarios:
            query = build_search_query(
                query=scenario["query"],
                search_mode=scenario["search_mode"],
            )

            print(f"\nConsulta original: {scenario['query']}")
            print(f"Modo: {scenario['search_mode']}")
            print(f"Consulta gerada: {query}")

            try:
                response = client.search(
                    query=query,
                    page_size=3,
                )

                print(
                    f"Total de resultados: {response['hitCount']}"
                )

                for article in response["resultList"]["result"]:
                    print(f"- {article.get('title')}")

            except Exception as error:
                print(
                    f"Erro ao executar consulta: "
                    f"{type(error).__name__}: {error}"
                )

    finally:
        client.close()


if __name__ == "__main__":
    main()
