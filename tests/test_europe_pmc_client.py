
import httpx
import pytest

from datetime import datetime, timezone
from unittest.mock import patch

from europe_pmc_mcp.clients.europe_pmc import EuropePmcClient
from europe_pmc_mcp.exceptions import (
    EuropePmcConnectionError,
    EuropePmcError,
    EuropePmcNotFoundError,
    EuropePmcRateLimitError,
    EuropePmcServerError,
    EuropePmcTimeoutError,
)


# Teste da busca de artigos.
def test_search_sends_expected_parameters():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path.endswith("/search")
        assert request.url.params["query"] == "malaria"
        assert request.url.params["format"] == "json"
        assert request.url.params["resultType"] == "lite"
        assert request.url.params["pageSize"] == "5"
        assert request.url.params["cursorMark"] == "*"

        return httpx.Response(
            200,
            json={
                "hitCount": 1,
                "nextCursorMark": "next-page",
                "resultList": {
                    "result": [
                        {
                            "id": "42685738",
                            "source": "MED",
                            "title": "Example article",
                        }
                    ]
                },
            },
        )

    transport = httpx.MockTransport(handler)
    client = EuropePmcClient(transport=transport)

    try:
        result = client.search("malaria", page_size=5)

        assert result["hitCount"] == 1
        assert result["resultList"]["result"][0]["source"] == "MED"
    finally:
        client.close()


# Teste para retorno de metadados de um artigo.
def test_get_article_sends_expected_parameters():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path.endswith("/article/MED/42685738")
        assert request.url.params["format"] == "json"
        assert request.url.params["resultType"] == "core"

        return httpx.Response(
            200,
            json={
                "id": "42685738",
                "source": "MED",
                "title": "Example article",
            },
        )

    transport = httpx.MockTransport(handler)
    client = EuropePmcClient(transport=transport)

    try:
        result = client.get_article("MED", "42685738")

        assert result["id"] == "42685738"
        assert result["source"] == "MED"
    finally:
        client.close()


# Teste de erro HTTP 500.
def test_search_raises_error_when_api_returns_500():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            500,
            json={"error": "Internal Server Error"},
        )

    transport = httpx.MockTransport(handler)
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(EuropePmcServerError):
            client.search("malaria")
    finally:
        client.close()


# Teste para falha de conexão com o servidor.
def test_search_raises_error_when_connection_fails():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    transport = httpx.MockTransport(handler)
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(EuropePmcConnectionError):
            client.search("malaria")
    finally:
        client.close()


# Teste para quantidade de páginas inválida.
def test_search_rejects_invalid_page_size():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={})
    )
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(
            ValueError,
            match="page_size must be between 1 and 100",
        ):
            client.search("malaria", page_size=-5)
    finally:
        client.close()


# Teste para validar a consulta.
def test_search_rejects_empty_query():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={})
    )
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(
            ValueError,
            match="query must not be empty",
        ):
            client.search("   ")
    finally:
        client.close()


# Teste de validação do parâmetro source.
def test_get_article_rejects_empty_source():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={})
    )
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(
            ValueError,
            match="source must not be empty",
        ):
            client.get_article("", "42685738")
    finally:
        client.close()


# Teste de validação do parâmetro article_id.
def test_get_article_rejects_empty_article_id():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={})
    )
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(
            ValueError,
            match="article_id must not be empty",
        ):
            client.get_article("MED", "")
    finally:
        client.close()


def test_search_raises_connect_timeout():
    def mock_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout(
            "Tempo limite de conexão excedido.",
            request=request,
        )

    transport = httpx.MockTransport(mock_handler)

    client = EuropePmcClient(
        timeout=1.0,
        transport=transport,
    )

    try:
        with pytest.raises(EuropePmcTimeoutError):
            client.search(
                query="malaria",
                page_size=5,
            )
    finally:
        client.close()


def test_search_retries_after_service_unavailable():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(
                status_code=503,
                json={"error": "Serviço indisponível"},
            )

        return httpx.Response(
            status_code=200,
            json={
                "hitCount": 1,
                "resultList": {
                    "result": [
                        {
                            "id": "12345",
                            "title": "Malaria research",
                        }
                    ]
                },
            },
        )

    transport = httpx.MockTransport(mock_handler)
    client = EuropePmcClient(transport=transport)

    try:
        response = client.search(
            query="malaria",
            page_size=5,
        )

        assert attempts == 2
        assert response["hitCount"] == 1
        assert response["resultList"]["result"][0]["id"] == "12345"

    finally:
        client.close()


def test_search_stops_after_max_retry_attempts():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        return httpx.Response(
            status_code=503,
            json={"error": "Serviço indisponível"},
        )

    transport = httpx.MockTransport(mock_handler)
    client = EuropePmcClient(transport=transport)

    try:
        with pytest.raises(EuropePmcServerError):
            client.search(
                query="malaria",
                page_size=5,
            )

        assert attempts == 3

    finally:
        client.close()


def test_search_respects_configured_max_attempts():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        return httpx.Response(
            status_code=503,
            json={"error": "Serviço indisponível"},
        )

    transport = httpx.MockTransport(handler=mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=2,
        backoff_factor=0,
    )

    try:
        with pytest.raises(EuropePmcServerError):
            client.search(
                query="malaria",
                page_size=5,
            )

        assert attempts == 2

    finally:
        client.close()


@pytest.mark.parametrize(
    "max_attempts, backoff_factor",
    [
        (0, 0.5),
        (-1, 0.5),
        (3, -0.1),
    ],
)
def test_client_rejects_invalid_retry_configuration(
    max_attempts,
    backoff_factor,
):
    with pytest.raises(ValueError):
        EuropePmcClient(
            max_attempts=max_attempts,
            backoff_factor=backoff_factor,
        )


@pytest.mark.parametrize(
    "timeout_type",
    [
        httpx.ConnectTimeout,
        httpx.ReadTimeout,
    ],
)
def test_search_retries_after_timeout(timeout_type):
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            raise timeout_type(
                "Tempo limite excedido.",
                request=request,
            )

        return httpx.Response(
            status_code=200,
            json={
                "hitCount": 1,
                "resultList": {
                    "result": [
                        {
                            "id": "12345",
                            "title": "Malaria research",
                        }
                    ]
                },
            },
        )

    transport = httpx.MockTransport(mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=2,
        backoff_factor=0,
    )

    try:
        response = client.search(
            query="malaria",
            page_size=5,
        )

        assert attempts == 2
        assert response["hitCount"] == 1

    finally:
        client.close()


@pytest.mark.parametrize(
    "timeout_type",
    [
        httpx.ConnectTimeout,
        httpx.ReadTimeout,
    ],
)
def test_search_stops_after_persistent_timeout(timeout_type):
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        raise timeout_type(
            "Tempo limite excedido.",
            request=request,
        )

    transport = httpx.MockTransport(mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=3,
        backoff_factor=0,
    )

    try:
        with pytest.raises(EuropePmcTimeoutError):
            client.search(
                query="malaria",
                page_size=5,
            )

        assert attempts == 3

    finally:
        client.close()


@pytest.mark.parametrize(
    "status_code, expected_exception",
    [
        (400, EuropePmcError),
        (401, EuropePmcError),
        (403, EuropePmcError),
        (404, EuropePmcNotFoundError),
        (422, EuropePmcError),
    ],
)
def test_search_does_not_retry_permanent_http_errors(
    status_code,
    expected_exception,
):
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        return httpx.Response(
            status_code=status_code,
            json={"error": "Requisição inválida"},
        )

    transport = httpx.MockTransport(mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=3,
        backoff_factor=0,
    )

    try:
        with pytest.raises(expected_exception):
            client.search(query="malaria")

        assert attempts == 1

    finally:
        client.close()


def test_search_respects_retry_after_header():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(
                status_code=429,
                headers={"Retry-After": "3"},
                json={"error": "Muitas requisições"},
            )

        return httpx.Response(
            status_code=200,
            json={
                "hitCount": 1,
                "resultList": {
                    "result": [
                        {
                            "id": "12345",
                            "title": "Malaria research",
                        }
                    ]
                },
            },
        )

    transport = httpx.MockTransport(handler=mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=2,
        backoff_factor=0.5,
    )

    try:
        with patch(
            "europe_pmc_mcp.clients.europe_pmc.time.sleep"
        ) as mock_sleep:
            response = client.search(
                query="malaria",
                page_size=5,
            )

        assert attempts == 2
        assert response["hitCount"] == 1
        mock_sleep.assert_called_once_with(3.0)

    finally:
        client.close()


def test_search_respects_retry_after_http_date():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(
                status_code=503,
                headers={
                    "Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"
                },
            )

        return httpx.Response(
            status_code=200,
            json={
                "hitCount": 1,
                "resultList": {
                    "result": []
                },
            },
        )

    transport = httpx.MockTransport(handler=mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=2,
        backoff_factor=0.5,
    )

    fixed_now = datetime(
        2015, 10, 21, 7, 27, 55,
        tzinfo=timezone.utc,
    )

    try:
        with (
            patch(
                "europe_pmc_mcp.clients.europe_pmc.datetime"
            ) as mock_datetime,
            patch(
                "europe_pmc_mcp.clients.europe_pmc.time.sleep"
            ) as mock_sleep,
        ):
            mock_datetime.now.return_value = fixed_now

            response = client.search(query="malaria")

        assert attempts == 2
        assert response["hitCount"] == 1
        mock_sleep.assert_called_once_with(5.0)

    finally:
        client.close()


@pytest.mark.parametrize(
    "header_value, expected",
    [
        ("3", 3.0),
        ("0", 0.0),
        ("-5", None),
        ("invalid", None),
        ("NaN", None),
        ("Infinity", None),
        (None, None),
    ],
)
def test_parse_retry_after_values(header_value, expected):
    client = EuropePmcClient()

    try:
        result = client._parse_retry_after(header_value)

        assert result == expected

    finally:
        client.close()


def test_parse_retry_after_expired_http_date():
    client = EuropePmcClient()

    try:
        result = client._parse_retry_after(
            "Wed, 21 Oct 2015 07:28:00 GMT"
        )

        assert result == 0.0

    finally:
        client.close()


def test_search_rejects_retry_after_above_max_delay():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        return httpx.Response(
            status_code=429,
            headers={"Retry-After": "3600"},
            json={"error": "Muitas requisições"},
        )

    transport = httpx.MockTransport(handler=mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=3,
        backoff_factor=0.5,
        max_retry_delay=30.0,
    )

    try:
        with patch(
            "europe_pmc_mcp.clients.europe_pmc.time.sleep"
        ) as mock_sleep:

            with pytest.raises(EuropePmcRateLimitError):
                client.search(query="malaria")

        assert attempts == 1
        mock_sleep.assert_not_called()

    finally:
        client.close()


def test_get_article_retries_after_service_unavailable():
    attempts = 0

    def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(
                status_code=503,
                json={"error": "Serviço indisponível"},
            )

        return httpx.Response(
            status_code=200,
            json={
                "id": "42685738",
                "source": "MED",
                "title": "Example article",
            },
        )

    transport = httpx.MockTransport(handler=mock_handler)

    client = EuropePmcClient(
        transport=transport,
        max_attempts=2,
        backoff_factor=0,
    )

    try:
        result = client.get_article("MED", "42685738")

        assert attempts == 2
        assert result["id"] == "42685738"

    finally:
        client.close()
