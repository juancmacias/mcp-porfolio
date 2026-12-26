# Portfolio MCP Server

Servidor remoto basado en [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
que permite consultar proyectos y artículos públicos del portfolio de
Juan Carlos Macías mediante transporte Streamable HTTP.

## Servicio publicado

| Recurso | URL |
|---|---|
| Endpoint MCP | `https://mcp.juancarlosmacias.es/mcp` |
| Estado | `https://mcp.juancarlosmacias.es/health` |
| Server Card | `https://mcp.juancarlosmacias.es/mcp/server-card` |
| Catálogo | `https://mcp.juancarlosmacias.es/.well-known/ai-catalog.json` |
| Server Card `.well-known` | `https://mcp.juancarlosmacias.es/.well-known/mcp/server-card.json` |

El servidor es público y únicamente expone operaciones de lectura.

## Herramientas

| Herramienta | Descripción |
|---|---|
| `list_projects` | Lista proyectos, con búsqueda, categoría y paginación. |
| `get_project` | Obtiene un proyecto por identificador. |
| `list_articles` | Lista artículos publicados. |
| `search_articles` | Busca artículos publicados. |
| `get_article` | Obtiene un artículo por ID o slug. |

Recursos disponibles:

- `portfolio://projects`
- `portfolio://articles`

## Requisitos

- Python 3.10 o superior.
- Acceso HTTPS a la API pública del portfolio.
- Un servidor ASGI local o Phusion Passenger para despliegue WSGI.

## Instalación local

```bash
git clone https://github.com/juancmacias/mcp-porfolio.git
cd mcp-porfolio
python -m venv .venv
```

Activa el entorno:

```powershell
.\.venv\Scripts\Activate.ps1
```

En Bash:

```bash
source .venv/bin/activate
```

Instala las dependencias:

```bash
python -m pip install -r requirements.txt
```

Opcionalmente, copia la configuración:

```bash
cp .env.example .env
```

## Ejecución local

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Endpoints locales:

- MCP: `http://127.0.0.1:8000/mcp`
- Estado: `http://127.0.0.1:8000/health`

## Conectar desde VS Code

Añade a la configuración MCP de VS Code:

```json
{
  "servers": {
    "portfolio": {
      "type": "http",
      "url": "https://mcp.juancarlosmacias.es/mcp"
    }
  }
}
```

Claude Desktop, ChatGPT y otros clientes pueden utilizarlo cuando permitan
configurar un conector MCP remoto mediante Streamable HTTP. No todas las cuentas
o planes muestran esa opción.

## Ejemplo desde PowerShell

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 1
    method = "tools/call"
    params = @{
        name = "list_projects"
        arguments = @{
            page = 1
            page_size = 5
        }
    }
} | ConvertTo-Json -Depth 8 -Compress

Invoke-RestMethod `
    -Method Post `
    -Uri "https://mcp.juancarlosmacias.es/mcp" `
    -Headers @{ Accept = "application/json, text/event-stream" } `
    -ContentType "application/json" `
    -Body $body
```

Las consultas deben enviar:

```text
Accept: application/json, text/event-stream
Content-Type: application/json
```

Consulta la guía completa en
[Doc/usar-mcp-desde-consola.md](Doc/usar-mcp-desde-consola.md).

## Configuración

Variables opcionales:

| Variable | Valor predeterminado |
|---|---|
| `PORTFOLIO_API_BASE_URL` | `https://www.juancarlosmacias.es/api/portfolio/` |
| `MCP_HTTP_TIMEOUT_SECONDS` | `15` |
| `MCP_PUBLIC_URL` | `https://mcp.juancarlosmacias.es/mcp` |

No se necesitan secretos para las herramientas actuales.

## Métricas privadas de uso

El servidor registra métricas anónimas en `logs/mcp-usage.jsonl`:

- Hora UTC.
- Tipo de petición MCP.
- Nombre de la herramienta invocada.
- Nombre declarado por el cliente durante la inicialización.
- Estado HTTP.
- Huella no reversible del `User-Agent`.

No se registran direcciones IP, consultas, argumentos de herramientas ni
contenidos devueltos. El archivo no es público y está excluido de Git.

Para consultar un resumen:

```bash
python scripts/usage_report.py
```

Para limitar el informe a los últimos 30 días:

```bash
python scripts/usage_report.py --since-days 30
```

Puedes cambiar el archivo con `MCP_USAGE_LOG_PATH`.

## Despliegue con Phusion Passenger

El punto de entrada WSGI se encuentra en `passenger_wsgi.py`:

- Startup file: `passenger_wsgi.py`
- Entry point: `application`

Instala las dependencias con el Python del virtualenv configurado por el
hosting:

```bash
python -m pip install -r requirements.txt
```

La capa WSGI usa `a2wsgi` para adaptar la aplicación ASGI y mantiene el ciclo
de vida que necesita FastMCP.

Los archivos de `mcp/.well-known/` proporcionan alternativas estáticas de
descubrimiento. La configuración `.htaccess` concreta del hosting se excluye
del repositorio para no publicar rutas internas.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

## Seguridad

- Solo hay herramientas de lectura.
- La paginación y las búsquedas están limitadas.
- Las consultas HTTP tienen timeout.
- Los artículos no publicados se excluyen.
- No se aceptan URLs arbitrarias proporcionadas por clientes.
- CORS está habilitado para facilitar clientes web porque el servicio solo
  expone información pública.

El servidor no publica credenciales, tokens de servicios ni el código del
backend privado.

## Arquitectura

```text
Cliente MCP
    |
    | Streamable HTTP
    v
FastMCP + Starlette
    |
    +--> API pública de proyectos PHP
    +--> API pública de artículos PHP
```

## Licencia

[MIT](LICENSE)
