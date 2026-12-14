
import httpx
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


# Cliente da API REST do Europe PMC.
class EuropePmcClient:
    BASE_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest"

    # Construtor.
    def __init__(
        self,
        timeout: float = 10.0,
        transport: httpx.BaseTransport | None = None,
        max_attempts: int = 3,
        backoff_factor: float = 0.5,
        max_retry_delay: float = 30.0,
    ) -> None:
        if max_attempts < 1:
            raise ValueError(
                "max_attempts deve ser maior ou igual a 1."
            )

        if backoff_factor < 0:
            raise ValueError(
                "backoff_factor não pode ser negativo."
            )

        if max_retry_delay < 0:
            raise ValueError(
                "max_retry_delay não pode ser negativo."
            )

        self._max_attempts = max_attempts
        self._backoff_factor = backoff_factor
        self._max_retry_delay = max_retry_delay

        self._http = httpx.Client(
            timeout=timeout,
            transport=transport,
        )

    # Procura publicações e retorna uma resposta em JSON.
    def search(
        self,
        query: str,
        page_size: int = 10,
        cursor_mark: str = "*",
    ) -> dict:

        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")

        if not query.strip():
            raise ValueError("query must not be empty")

        response = self._request_with_retry(
            url=f"{self.BASE_URL}/search",
            params={
                "query": query,
                "format": "json",
                "resultType": "lite",
                "pageSize": page_size,
                "cursorMark": cursor_mark,
            },
        )

        return response.json()

    # Retorna metadados de uma publicação.
    def get_article(
        self,
        source: str,
        article_id: str,
    ) -> dict:

        if not source.strip():
            raise ValueError("source must not be empty")

        if not article_id.strip():
            raise ValueError("article_id must not be empty")

        response = self._request_with_retry(
            url=f"{self.BASE_URL}/article/{source}/{article_id}",
            params={
                "format": "json",
                "resultType": "core",
            },
        )

        return response.json()

    # Libera os recursos HTTP.
    def close(self) -> None:
        self._http.close()

    def _request_with_retry(
        self,
        url: str,
        params: dict,
    ) -> httpx.Response:
        """Executa requisições GET com retries e backoff exponencial."""

        retryable_status_codes = {429, 500, 502, 503, 504}

        for attempt in range(self._max_attempts):
            retry_after = None

            try:
                response = self._http.get(
                    url,
                    params=params,
                )

                if response.status_code not in retryable_status_codes:
                    response.raise_for_status()
                    return response

                if attempt == self._max_attempts - 1:
                    response.raise_for_status()

                retry_after = self._parse_retry_after(
                    response.headers.get("Retry-After")
                )

            except (httpx.ConnectTimeout, httpx.ReadTimeout):
                if attempt == self._max_attempts - 1:
                    raise

            delay = self._backoff_factor * (2 ** attempt)

            if retry_after is not None:
                delay = max(delay, retry_after)

            if delay > self._max_retry_delay:
                if retry_after is not None:
                    response.raise_for_status()

                raise TimeoutError(
                    "O tempo necessário para uma nova tentativa "
                    "excede o limite configurado."
                )

            time.sleep(delay)

        raise RuntimeError(
            "Não foi possível concluir a requisição HTTP."
        )

    def _parse_retry_after(
        self,
        header_value: str | None,
    ) -> float | None:
        """Interpreta Retry-After em segundos ou como data HTTP."""

        if header_value is None:
            return None

        try:
            delay = float(header_value)

            if 0 <= delay < float("inf"):
                return delay

            return None

        except ValueError:
            pass

        try:
            retry_date = parsedate_to_datetime(header_value)

            if retry_date.tzinfo is None:
                retry_date = retry_date.replace(tzinfo=timezone.utc)

            now = datetime.now(timezone.utc)

            delay = (retry_date - now).total_seconds()

            return max(0.0, delay)

        except (TypeError, ValueError, OverflowError):
            return None
