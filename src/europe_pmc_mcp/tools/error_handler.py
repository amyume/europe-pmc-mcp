from functools import wraps

from mcp.server.mcpserver.exceptions import ToolError

from europe_pmc_mcp.exceptions import EuropePmcError


def handle_europe_pmc_errors(func):
    """Converte exceções conhecidas em erros reconhecidos pelo MCP."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)

        except (EuropePmcError, ValueError) as error:
            raise ToolError(str(error)) from error

    return wrapper