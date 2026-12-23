from contextlib import asynccontextmanager
import os

from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from app.portfolio_api import PortfolioClient


MAX_RESOURCE_SIZE = 20
MCP_PUBLIC_URL = os.getenv(
    "MCP_PUBLIC_URL",
    "https://mcp.juancarlosmacias.es/mcp",
).rstrip("/")
SERVER_NAME = "es.juancarlosmacias/portfolio"
SERVER_TITLE = "Portfolio MCP"
SERVER_VERSION = "1.30.0"
SERVER_CARD_SCHEMA = (
    "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json"
)

mcp = FastMCP(
    SERVER_NAME,
    host="0.0.0.0",
    stateless_http=True,
    json_response=True,
    website_url="https://www.juancarlosmacias.es/",
)
portfolio = PortfolioClient()


@mcp.tool()
async def list_projects(
    query: str = "",
    category: str = "",
    page: int = 1,
    page_size: int = 10,
) -> dict:
    """Lista proyectos públicos, con búsqueda, categoría y paginación."""
    return await portfolio.list_projects(query, category, page, page_size)


@mcp.tool()
async def get_project(project_id: int) -> dict:
    """Obtiene un proyecto público por su identificador numérico."""
    return await portfolio.get_project(project_id)


@mcp.tool()
async def list_articles(page: int = 1, page_size: int = 10) -> dict:
    """Lista artículos publicados con paginación."""
    return await portfolio.list_articles(page, page_size)


@mcp.tool()
async def search_articles(query: str, limit: int = 10) -> dict:
    """Busca artículos publicados por título, extracto, etiquetas o metadatos."""
    return await portfolio.search_articles(query, limit)


@mcp.tool()
async def get_article(identifier: str) -> dict:
    """Obtiene un artículo publicado por identificador numérico o slug."""
    return await portfolio.get_article(identifier)


@mcp.resource(
    "portfolio://projects",
    name="portfolio-projects",
    description="Primera página de proyectos públicos del portfolio.",
)
async def portfolio_projects() -> dict:
    return await portfolio.list_projects(page_size=MAX_RESOURCE_SIZE)


@mcp.resource(
    "portfolio://articles",
    name="portfolio-articles",
    description="Primera página de artículos publicados del portfolio.",
)
async def portfolio_articles() -> dict:
    return await portfolio.list_articles(page_size=MAX_RESOURCE_SIZE)


async def health(_request):
    return JSONResponse(
        {
            "status": "ok",
            "service": "portfolio-mcp",
            "message": "Servidor MCP del portfolio activo",
        }
    )


async def server_card(_request):
    return JSONResponse(
        build_server_card(),
        media_type="application/mcp-server-card+json",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "public, max-age=3600",
        },
    )


async def compatibility_server_card(_request):
    return JSONResponse(
        build_server_card(),
        media_type="application/json",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "public, max-age=3600",
        },
    )


def build_server_card() -> dict:
    return {
        "$schema": SERVER_CARD_SCHEMA,
        "name": SERVER_NAME,
        "title": SERVER_TITLE,
        "description": (
            "Acceso de solo lectura a proyectos y artículos públicos del "
            "portfolio de Juan Carlos Macías."
        ),
        "version": SERVER_VERSION,
        "websiteUrl": "https://www.juancarlosmacias.es/",
        "remotes": [
            {
                "type": "streamable-http",
                "url": MCP_PUBLIC_URL,
                "supportedProtocolVersions": ["2025-06-18"],
            }
        ],
    }


async def ai_catalog(_request):
    catalog = {
        "specVersion": "1.0",
        "entries": [
            {
                "identifier": "urn:air:juancarlosmacias.es:mcp:portfolio",
                "type": "application/mcp-server-card+json",
                "url": f"{MCP_PUBLIC_URL}/server-card",
            }
        ],
    }
    return JSONResponse(
        catalog,
        media_type="application/ai-catalog+json",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "public, max-age=3600",
        },
    )


async def glama_verification(_request):
    return JSONResponse(
        {
            "$schema": "https://glama.ai/mcp/schemas/connector.json",
            "claim": "glama_claim_uF5hzR8OLMoTebSvWmOgWi7TumdFIEMu",
        },
        media_type="application/json",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "public, max-age=3600",
        },
    )


@asynccontextmanager
async def lifespan(_app):
    async with mcp.session_manager.run():
        yield


mcp_app = mcp.streamable_http_app()

app = Starlette(
    routes=[
        Route("/health", endpoint=health, methods=["GET"]),
        Route("/mcp/server-card", endpoint=server_card, methods=["GET"]),
        Route(
            "/mcp/.well-known/glama.json",
            endpoint=glama_verification,
            methods=["GET"],
        ),
        Route(
            "/.well-known/mcp/server-card.json",
            endpoint=compatibility_server_card,
            methods=["GET"],
        ),
        Route(
            "/.well-known/ai-catalog.json",
            endpoint=ai_catalog,
            methods=["GET"],
        ),
        Mount("/", app=mcp_app),
    ],
    middleware=[
        Middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
            allow_headers=[
                "Accept",
                "Content-Type",
                "Mcp-Protocol-Version",
                "Mcp-Session-Id",
                "Last-Event-ID",
            ],
            expose_headers=[
                "Mcp-Session-Id",
                "Mcp-Protocol-Version",
            ],
        )
    ],
    lifespan=lifespan,
)
