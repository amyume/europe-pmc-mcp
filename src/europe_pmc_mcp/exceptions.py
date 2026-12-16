
class EuropePmcError(Exception):
    """Exceção base para erros relacionados à API Europe PMC."""

class EuropePmcConnectionError(EuropePmcError):
    """Indica falhas de conexão com a API."""

class EuropePmcTimeoutError(EuropePmcError):
    """Indica que uma requisição excedeu o tempo limite."""


class EuropePmcRateLimitError(EuropePmcError):
    """Indica que o limite de requisições foi atingido."""


class EuropePmcServerError(EuropePmcError):
    """Indica erros internos do servidor Europe PMC."""


class EuropePmcNotFoundError(EuropePmcError):
    """Indica que o recurso solicitado não foi encontrado."""