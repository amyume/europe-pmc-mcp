# Europe PMC MCP

An MCP server that provides access to scientific publications through the [Europe PMC REST API](https://europepmc.org/).

The server exposes tools for searching and retrieving scientific articles, returning normalized publication metadata through the Model Context Protocol (MCP).

## Features

- Search scientific publications using different search modes.
- Retrieve article details by source and article identifier.
- Normalize publication metadata.
- Support cursor-based pagination.
- Build advanced search queries.
- Handle HTTP errors, timeouts, and transient failures.
- Retry failed requests using exponential backoff.
- Respect the `Retry-After` HTTP header.
- Communicate through the MCP `stdio` transport.

## Available Tools

| Tool | Parameters | Description |
|---|---|---|
| `search_articles` | `query`, `page_size`, `search_mode`, `cursor_mark` | Searches scientific publications. |
| `get_article` | `source`, `article_id` | Retrieves detailed information about an article. |

### Search Modes

The `search_articles` tool supports three search modes:

| Mode | Description |
|---|---|
| `all` | General search, including advanced queries. |
| `title` | Searches only within article titles. |
| `title_abstract` | Searches within titles or abstracts. |

Default values:

- `page_size`: `10`
- `search_mode`: `all`
- `cursor_mark`: `*`

The page size must be between 1 and 100.

### Response Structure

Article metadata is normalized into the following fields:

```json
{
  "id": "12345678",
  "source": "MED",
  "title": "Example scientific publication",
  "authors": "Author A, Author B",
  "journal": "Example Journal",
  "publication_year": "2025",
  "doi": "10.xxxx/example",
  "pmid": "12345678",
  "pmcid": "PMC1234567",
  "abstract": "Publication abstract..."
}
```

Search responses include the total number of results, normalized articles, and a cursor for retrieving the next page:

```json
{
  "total_results": 100,
  "articles": [],
  "next_cursor_mark": "..."
}
```

To retrieve the next page, pass the returned `next_cursor_mark` as the `cursor_mark` parameter in the next request.

## Architecture

The project follows a layered structure:

```text
src/
└── europe_pmc_mcp/
    ├── clients/
    │   └── europe_pmc.py
    ├── services/
    │   └── articles.py
    ├── server.py
    └── __init__.py

tests/
├── test_articles_service.py
├── test_europe_pmc_client.py
├── test_mcp_server.py
└── test_project_setup.py
```

- **Clients:** Handles HTTP communication with the Europe PMC REST API, including retries and error handling.
- **Services:** Builds search queries, processes API responses, and normalizes article metadata.
- **Server:** Registers MCP tools and initializes the server using `stdio` transport.

## Requirements

- Python 3.10 or higher.
- Internet access to communicate with the Europe PMC API.

## Installation

Clone the repository:

```bash
git clone https://github.com/amyume/europe-pmc-mcp.git
cd europe-pmc-mcp
```

Create and activate a virtual environment.

**Windows:**

```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the project dependencies:

```bash
pip install -r requirements.txt
```

## Running the Server

Start the MCP server with:

```bash
python -m europe_pmc_mcp.server
```

The server communicates through standard input/output (`stdio`) and can be connected to MCP-compatible clients.

## Running Tests

Run the test suite with:

```bash
pytest -v
```

## Technologies

- Python
- Model Context Protocol (MCP)
- HTTPX
- Pytest

## Data Source

Publication metadata is retrieved from the [Europe PMC REST API](https://europepmc.org/RestfulWebService).