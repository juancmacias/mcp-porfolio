import asyncio
import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen


DEFAULT_PORTFOLIO_API_BASE_URL = "https://www.juancarlosmacias.es/api/portfolio/"
MAX_PAGE_SIZE = 20
MAX_ARTICLE_SCAN = 100


class PortfolioAPIError(RuntimeError):
    pass


class PortfolioDataError(PortfolioAPIError):
    pass


class PortfolioClient:
    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None,
    ) -> None:
        configured_url = base_url or os.getenv(
            "PORTFOLIO_API_BASE_URL",
            DEFAULT_PORTFOLIO_API_BASE_URL,
        )
        self.base_url = configured_url.rstrip("/") + "/"
        self.timeout = timeout or float(
            os.getenv("MCP_HTTP_TIMEOUT_SECONDS", "15")
        )

    def _get(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        query = urlencode(
            {key: value for key, value in params.items() if value not in ("", None)}
        )
        url = urljoin(self.base_url, endpoint)
        if query:
            url = f"{url}?{query}"

        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "portfolio-mcp/1.0",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except HTTPError as exc:
            raise PortfolioAPIError(
                f"El API del portfolio respondió HTTP {exc.code}."
            ) from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise PortfolioAPIError(
                "No se pudo obtener una respuesta JSON válida del portfolio."
            ) from exc

        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise PortfolioDataError("El API del portfolio devolvió una respuesta no válida.")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise PortfolioDataError("La respuesta del portfolio no contiene datos.")
        return data

    async def list_projects(
        self,
        query: str = "",
        category: str = "",
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        page, page_size = self._pagination(page, page_size)
        query = self._bounded_text(query, "query")
        category = self._bounded_text(category, "category")
        data = await asyncio.to_thread(
            self._get,
            "projects.php",
            {
                "search": query,
                "type": category,
                "page": page,
                "limit": page_size,
            },
        )
        projects = data.get("projects")
        if not isinstance(projects, list):
            raise PortfolioDataError("No se pudo leer el listado de proyectos.")
        return {
            "projects": [self._normalize_project(item) for item in projects],
            "pagination": data.get("pagination", {}),
        }

    async def get_project(self, project_id: int) -> dict[str, Any]:
        if project_id < 1:
            raise ValueError("project_id debe ser un entero positivo.")
        data = await asyncio.to_thread(
            self._get,
            "projects.php",
            {"id": project_id},
        )
        return self._normalize_project(data)

    async def list_articles(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        page, page_size = self._pagination(page, page_size)
        data = await asyncio.to_thread(
            self._get,
            "articles.php",
            {"page": page, "limit": page_size},
        )
        articles = data.get("articles")
        if not isinstance(articles, list):
            raise PortfolioDataError("No se pudo leer el listado de artículos.")
        published = [
            self._normalize_article(item, include_content=False)
            for item in articles
            if item.get("status") == "published"
        ]
        return {
            "articles": published,
            "pagination": data.get("pagination", {}),
        }

    async def get_article(self, identifier: str) -> dict[str, Any]:
        identifier = self._bounded_text(identifier, "identifier")
        if not identifier:
            raise ValueError("identifier no puede estar vacío.")

        if identifier.isdigit():
            data = await asyncio.to_thread(
                self._get,
                "articles.php",
                {"id": int(identifier)},
            )
            article = data
        else:
            article = await self._find_article_by_slug(identifier)

        if article.get("status") != "published":
            raise PortfolioDataError("El artículo solicitado no está publicado.")
        return self._normalize_article(article, include_content=True)

    async def search_articles(
        self,
        query: str,
        limit: int = 10,
    ) -> dict[str, Any]:
        query = self._bounded_text(query, "query")
        if len(query) < 2:
            raise ValueError("query debe contener al menos 2 caracteres.")
        limit = self._bounded_limit(limit)
        needle = query.casefold()
        matches: list[dict[str, Any]] = []
        scanned = 0
        page = 1

        while scanned < MAX_ARTICLE_SCAN and len(matches) < limit:
            result = await self.list_articles(page=page, page_size=MAX_PAGE_SIZE)
            articles = result["articles"]
            if not articles:
                break

            for article in articles:
                searchable = " ".join(
                    str(article.get(field, ""))
                    for field in ("title", "slug", "excerpt", "tags", "meta_description")
                ).casefold()
                if needle in searchable:
                    matches.append(article)
                    if len(matches) == limit:
                        break

            scanned += len(articles)
            pagination = result["pagination"]
            if not pagination.get("has_next"):
                break
            page += 1

        return {
            "query": query,
            "articles": matches,
            "returned": len(matches),
            "scan_limit": MAX_ARTICLE_SCAN,
        }

    async def _find_article_by_slug(self, slug: str) -> dict[str, Any]:
        scanned = 0
        page = 1

        while scanned < MAX_ARTICLE_SCAN:
            data = await asyncio.to_thread(
                self._get,
                "articles.php",
                {"page": page, "limit": MAX_PAGE_SIZE},
            )
            articles = data.get("articles")
            if not isinstance(articles, list):
                raise PortfolioDataError("No se pudo leer el listado de artículos.")

            for article in articles:
                if article.get("slug") == slug:
                    return article

            scanned += len(articles)
            pagination = data.get("pagination", {})
            if not pagination.get("has_next"):
                break
            page += 1

        raise PortfolioDataError("No se encontró el artículo solicitado.")

    @staticmethod
    def _pagination(page: int, page_size: int) -> tuple[int, int]:
        if page < 1:
            raise ValueError("page debe ser mayor o igual que 1.")
        if page_size < 1 or page_size > MAX_PAGE_SIZE:
            raise ValueError(f"page_size debe estar entre 1 y {MAX_PAGE_SIZE}.")
        return page, page_size

    @staticmethod
    def _bounded_limit(limit: int) -> int:
        if limit < 1 or limit > MAX_PAGE_SIZE:
            raise ValueError(f"limit debe estar entre 1 y {MAX_PAGE_SIZE}.")
        return limit

    @staticmethod
    def _bounded_text(value: str, field: str, max_length: int = 100) -> str:
        value = value.strip()
        if len(value) > max_length:
            raise ValueError(f"{field} no puede superar {max_length} caracteres.")
        return value

    @staticmethod
    def _normalize_project(project: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": project.get("id"),
            "title": project.get("title"),
            "description": project.get("description"),
            "category": project.get("tipo"),
            "image_url": project.get("imgPath"),
            "repository_url": project.get("ghLink") or None,
            "demo_url": project.get("demoLink") or None,
            "is_article": bool(project.get("isBlog")),
        }

    @staticmethod
    def _normalize_article(
        article: dict[str, Any],
        *,
        include_content: bool,
    ) -> dict[str, Any]:
        normalized = {
            "id": article.get("id"),
            "title": article.get("title"),
            "slug": article.get("slug"),
            "excerpt": article.get("excerpt"),
            "status": article.get("status"),
            "featured_image": article.get("featured_image"),
            "tags": article.get("tags") or [],
            "meta_description": article.get("meta_description"),
            "published_at": article.get("published_at"),
            "updated_at": article.get("updated_at"),
        }
        if include_content:
            normalized["content"] = article.get("content")
        return normalized
