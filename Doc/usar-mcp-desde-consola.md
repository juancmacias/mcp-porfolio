# Usar el servidor MCP desde la consola

## Consultar métricas privadas

Tras desplegar la versión con métricas, el servidor registra conexiones y
llamadas anónimas en `logs/mcp-usage.jsonl`. No guarda IP, consultas ni
argumentos de herramientas.

Desde el terminal del hosting:

```bash
python scripts/usage_report.py
```

Ejemplo limitado a los últimos 7 días:

```bash
python scripts/usage_report.py --since-days 7
```

El informe muestra inicializaciones, llamadas a herramientas, clientes
declarados y estados HTTP.

Servidor MCP:

```text
https://mcp.juancarlosmacias.es/mcp
```

## Compatibilidad de clientes

El servidor es remoto, público y de solo lectura. Usa Streamable HTTP y no
requiere autenticación. Es compatible directamente con clientes MCP que
permitan configurar un servidor HTTP remoto, como VS Code/Copilot y
clientes de escritorio o línea de comandos.

ChatGPT y Claude pueden conectarse cuando la cuenta o la interfaz utilizada
ofrezca conectores MCP remotos personalizados. La aplicación concreta y su
plan pueden exigir añadir la conexión desde una pantalla de administración en
lugar de aceptar la URL directamente dentro de una conversación.

El endpoint anuncia CORS para clientes web y acepta `GET`, `POST`, `DELETE` y
`OPTIONS`. Las operaciones disponibles son únicamente de lectura; no se
exponen credenciales, herramientas de escritura ni acceso al RAG.

Server Card pública:

```text
https://mcp.juancarlosmacias.es/mcp/server-card
```

Catálogo de descubrimiento:

```text
https://mcp.juancarlosmacias.es/.well-known/ai-catalog.json
```

Alias compatible con clientes y rastreadores que buscan `.well-known`:

```text
https://mcp.juancarlosmacias.es/.well-known/mcp/server-card.json
```

Este alias también está publicado como archivo físico en
`mcp/.well-known/mcp/server-card.json`. Apache lo sirve directamente, sin
ejecutar Passenger ni conectar primero con el servidor MCP.

El catálogo físico está en `mcp/.well-known/ai-catalog.json` y ambos
archivos incluyen cabeceras CORS públicas mediante `.htaccess`.

Todas las peticiones POST al transporte Streamable HTTP deben incluir:

```text
Content-Type: application/json
Accept: application/json, text/event-stream
```

La Server Card no contiene las herramientas. Su función es permitir que
clientes, registries y catálogos descubran la identidad y la URL de conexión
antes de inicializar el protocolo MCP.

## Consultar la Server Card

```powershell
Invoke-RestMethod `
    -Method Get `
    -Uri "https://mcp.juancarlosmacias.es/mcp/server-card" `
    -Headers @{ Accept = "application/mcp-server-card+json" } |
    ConvertTo-Json -Depth 10
```

Con `curl`:

```bash
curl -sS \
  -H 'Accept: application/mcp-server-card+json' \
  https://mcp.juancarlosmacias.es/mcp/server-card
```

Para el catálogo de descubrimiento:

```powershell
Invoke-RestMethod `
    -Method Get `
    -Uri "https://mcp.juancarlosmacias.es/.well-known/ai-catalog.json" `
    -Headers @{ Accept = "application/ai-catalog+json" } |
    ConvertTo-Json -Depth 10
```

También puedes consultar directamente el alias `.well-known`:

```powershell
Invoke-RestMethod `
    -Method Get `
    -Uri "https://mcp.juancarlosmacias.es/.well-known/mcp/server-card.json"
```

## Comprobar la conexión

### PowerShell

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 1
    method = "initialize"
    params = @{
        protocolVersion = "2025-06-18"
        capabilities = @{}
        clientInfo = @{
            name = "consola"
            version = "1.0"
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

## Listar herramientas disponibles

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 2
    method = "tools/list"
    params = @{}
} | ConvertTo-Json -Depth 5 -Compress

Invoke-RestMethod `
    -Method Post `
    -Uri "https://mcp.juancarlosmacias.es/mcp" `
    -Headers @{ Accept = "application/json, text/event-stream" } `
    -ContentType "application/json" `
    -Body $body |
    ConvertTo-Json -Depth 12
```

Las herramientas disponibles son:

- `list_projects`: lista proyectos.
- `get_project`: obtiene un proyecto por identificador numérico.
- `list_articles`: lista artículos publicados.
- `search_articles`: busca artículos.
- `get_article`: obtiene un artículo por ID o slug.

## Recuperar proyectos

### Primera página

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 3
    method = "tools/call"
    params = @{
        name = "list_projects"
        arguments = @{
            page = 1
            page_size = 10
            query = ""
            category = ""
        }
    }
} | ConvertTo-Json -Depth 8 -Compress

Invoke-RestMethod `
    -Method Post `
    -Uri "https://mcp.juancarlosmacias.es/mcp" `
    -Headers @{ Accept = "application/json, text/event-stream" } `
    -ContentType "application/json" `
    -Body $body |
    ConvertTo-Json -Depth 12
```

Los parámetros admitidos por `list_projects` son:

| Parámetro | Tipo | Descripción |
|---|---|---|
| `page` | entero | Página, empezando por 1. |
| `page_size` | entero | Entre 1 y 20 resultados por página. |
| `query` | texto | Búsqueda por texto. Puede estar vacío. |
| `category` | texto | Categoría, por ejemplo `web` o `app`. |

### Buscar proyectos que contengan "React"

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 4
    method = "tools/call"
    params = @{
        name = "list_projects"
        arguments = @{
            query = "React"
            page = 1
            page_size = 10
        }
    }
} | ConvertTo-Json -Depth 8 -Compress

Invoke-RestMethod `
    -Method Post `
    -Uri "https://mcp.juancarlosmacias.es/mcp" `
    -Headers @{ Accept = "application/json, text/event-stream" } `
    -ContentType "application/json" `
    -Body $body |
    ConvertTo-Json -Depth 12
```

### Recuperar el proyecto 16

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 5
    method = "tools/call"
    params = @{
        name = "get_project"
        arguments = @{
            project_id = 16
        }
    }
} | ConvertTo-Json -Depth 8 -Compress

Invoke-RestMethod `
    -Method Post `
    -Uri "https://mcp.juancarlosmacias.es/mcp" `
    -Headers @{ Accept = "application/json, text/event-stream" } `
    -ContentType "application/json" `
    -Body $body |
    ConvertTo-Json -Depth 12
```

## Ejemplo con curl

En PowerShell 7:

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 6
    method = "tools/call"
    params = @{
        name = "list_projects"
        arguments = @{
            page = 1
            page_size = 5
        }
    }
} | ConvertTo-Json -Depth 8 -Compress

curl.exe -sS `
  -X POST "https://mcp.juancarlosmacias.es/mcp" `
  -H "Accept: application/json, text/event-stream" `
  -H "Content-Type: application/json" `
  --data-raw $body
```

En Bash, Linux o macOS:

```bash
curl -sS \
  -X POST https://mcp.juancarlosmacias.es/mcp \
  -H 'Accept: application/json, text/event-stream' \
  -H 'Content-Type: application/json' \
  --data-raw '{
    "jsonrpc": "2.0",
    "id": 6,
    "method": "tools/call",
    "params": {
      "name": "list_projects",
      "arguments": {
        "page": 1,
        "page_size": 5
      }
    }
  }'
```

## Leer solo los proyectos desde PowerShell

La respuesta MCP contiene el resultado serializado en
`result.content[0].text`. Este ejemplo lo convierte al objeto de
PowerShell original:

```powershell
$body = @{
    jsonrpc = "2.0"
    id = 7
    method = "tools/call"
    params = @{
        name = "list_projects"
        arguments = @{
            page = 1
            page_size = 20
        }
    }
} | ConvertTo-Json -Depth 8 -Compress

$response = Invoke-RestMethod `
    -Method Post `
    -Uri "https://mcp.juancarlosmacias.es/mcp" `
    -Headers @{ Accept = "application/json, text/event-stream" } `
    -ContentType "application/json" `
    -Body $body

$projectsResponse = $response.result.content[0].text | ConvertFrom-Json
$projectsResponse.projects |
    Select-Object id, title, category, repository_url, demo_url
```

## Errores habituales

Si aparece:

```json
{
  "error": {
    "code": -32600,
    "message": "Not Acceptable: Client must accept text/event-stream"
  }
}
```

falta este encabezado:

```text
Accept: application/json, text/event-stream
```

Si aparece un error de JSON, comprueba que el cuerpo sea JSON válido y que
`arguments` contenga los tipos esperados. `page`, `page_size` y
`project_id` son enteros, mientras que `query` y `category` son textos.
