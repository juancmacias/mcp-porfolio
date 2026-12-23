# Estudio de viabilidad: servidor MCP para el portfolio

## Resumen ejecutivo

La incorporación de un servidor MCP al portfolio es **técnicamente viable** y compatible con la arquitectura actual:

- Frontend React.
- Backend y APIs públicas en PHP.
- Base de datos MySQL.
- Sistema conversacional RAG existente.

El servidor MCP se implementaría como un servicio Python independiente. Actuaría como adaptador y orquestador de las APIs PHP, sin sustituir el backend existente ni acceder directamente a MySQL.

La integración del RAG también es viable, siempre que se incorpore autenticación entre servicios, límites de uso, reducción de los datos registrados y referencias trazables a las fuentes.

## Estado de las decisiones

- Destino previsto: `https://mcp.juancarlosmacias.es/`
- Endpoint MCP propuesto: `https://mcp.juancarlosmacias.es/mcp`
- Clientes principales de validación: VS Code y ChatGPT.
- El hosting permite ejecutar Python como servicio persistente.
- El RAG se incluye, pero con autenticación, límites y revisión de su política de logging.
- Este documento constituye el estudio y el plan. No autoriza por sí mismo la implementación.

## Objetivo

Permitir que clientes compatibles con MCP consulten de forma controlada información pública del portfolio:

- Perfil profesional.
- Habilidades y tecnologías.
- Proyectos.
- Artículos.
- Servicios profesionales.
- Respuestas basadas en el RAG existente.

La primera versión tendrá carácter exclusivamente informativo. No incluirá herramientas de escritura, envío de mensajes, modificación de proyectos ni ejecución de acciones externas.

## Arquitectura propuesta

```text
Cliente MCP compatible
        |
        | Streamable HTTP
        v
Servidor MCP Python
        |
        +------> APIs públicas PHP
        |            |
        |            +--> Proyectos
        |            +--> Artículos
        |            +--> Perfil y servicios
        |
        +------> API RAG interna protegida
                     |
                     +--> Recuperación RAG
                     +--> Proveedor LLM
```

React continuará siendo el frontend público. PHP seguirá siendo la fuente principal de datos y reglas de negocio. Python solo expondrá las capacidades seleccionadas a través de MCP.

## Evaluación de la situación actual

### Componentes reutilizables

#### Proyectos

El endpoint `api/portfolio/projects.php` ya proporciona:

- Listado paginado.
- Búsqueda por texto.
- Filtro por tipo.
- Consulta individual por identificador o slug.
- Restricción a proyectos activos.

Es suficiente como base, aunque convendría normalizar su respuesta y devolver todos los campos públicos útiles, incluido el slug.

#### Artículos

El endpoint `api/portfolio/articles.php` proporciona:

- Listado paginado.
- Consulta individual.
- Contenido, extracto, etiquetas e imagen.
- Artículos publicados por defecto.

Antes de reutilizarlo desde MCP debe endurecerse para que la superficie pública no permita consultar otros estados. También debe añadirse una consulta estable por slug.

#### RAG

El endpoint `api/portfolio/chat-rag.php` ya:

- Recibe preguntas mediante POST.
- Recupera contexto relevante.
- Genera una respuesta mediante un proveedor LLM.
- Devuelve información resumida sobre las fuentes utilizadas.
- Persiste el historial conversacional.

Sin embargo, todavía requiere controles específicos antes de exponerse a clientes MCP.

### Componentes que faltan

Perfil, habilidades y servicios no disponen actualmente de una API estructurada única. Parte de esa información está en componentes React y no debe extraerse desde Python leyendo código fuente.

Se recomienda crear una fuente PHP estable para:

- Perfil profesional.
- Habilidades.
- Servicios ofrecidos.

## Viabilidad por área

### Viabilidad técnica

**Alta.**

Las APIs existentes de proyectos y artículos proporcionan una base suficiente. El servidor Python puede consumirlas mediante HTTP sin conectarse a MySQL.

### Viabilidad operativa

**Alta, condicionada a la configuración del hosting.**

El despliegue requiere:

- Un proceso Python persistente.
- Soporte para Streamable HTTP.
- Proxy inverso y HTTPS.
- Reinicio automático del servicio.
- Variables de entorno seguras.
- Logs y monitorización.

El hosting actual se ha confirmado como compatible con Python persistente, pero deberán verificarse los detalles concretos antes de desplegar.

### Viabilidad del RAG

**Media-alta.**

El flujo RAG ya existe, pero actualmente:

- No cuenta con autenticación de servicio visible.
- Registra mensajes, prompts y contexto recuperado.
- No limita claramente la longitud o frecuencia de las consultas.
- Devuelve categorías generales de fuentes, pero no referencias detalladas suficientes.
- Puede consumir cuota del proveedor LLM si se utiliza de forma abusiva.

### Viabilidad de seguridad

**Alta si se aplican los controles propuestos.**

MCP no debe representar una segunda superficie administrativa. La primera versión se limitará a herramientas de lectura y contenido previamente aprobado como público.

## Riesgos principales

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Abuso del endpoint RAG | Alto | Token de servicio, rate limiting, tamaño máximo y monitorización |
| Exposición de borradores | Alto | Permitir exclusivamente contenido `published` en APIs públicas |
| Registro excesivo de conversaciones | Alto | Reducir o anonimizar logs y definir una política de retención |
| Pérdida de trazabilidad en respuestas RAG | Medio | Devolver título, URL, slug, tipo y puntuación de cada fuente |
| Inconsistencia entre datos de React y PHP | Medio | Convertir PHP en fuente única de verdad |
| Caída o lentitud del backend PHP | Medio | Timeouts, errores estructurados y caché breve |
| Caída o lentitud del LLM | Medio | Timeout específico, degradación controlada y mensaje explícito |
| Prompt injection en documentos recuperados | Alto | Tratar el contexto RAG como datos no confiables y limitar las herramientas |
| Dependencia del hosting Python | Medio | Comprobar proceso, proxy, reinicio y monitorización antes del desarrollo final |

## Alcance recomendado

### Incluido en la primera versión

- Servidor MCP Python independiente.
- Transporte Streamable HTTP.
- Endpoints PHP públicos normalizados.
- Herramientas de lectura.
- Recursos MCP.
- Integración RAG protegida.
- Endpoint de salud.
- Pruebas automatizadas.
- Documentación de conexión para VS Code y ChatGPT.
- Despliegue en `mcp.juancarlosmacias.es`.

### Fuera de alcance

- Migración de PHP a Python.
- Sustitución de React.
- Acceso directo desde Python a MySQL.
- Modificación de proyectos o artículos.
- Envío de mensajes o correos.
- Creación de reuniones de calendario.
- Ejecución de acciones basadas en instrucciones recuperadas por el RAG.
- Inclusión de credenciales en el frontend.

## Contratos PHP propuestos

### Perfil

```text
GET /api/portfolio/profile.php
```

Respuesta orientativa:

```json
{
  "name": "Juan Carlos Macías",
  "headline": "Desarrollador Full Stack",
  "location": "Madrid, España",
  "summary": "Resumen profesional público",
  "profile_url": "https://www.juancarlosmacias.es/about"
}
```

### Habilidades

```text
GET /api/portfolio/skills.php
```

### Servicios

```text
GET /api/portfolio/services.php
```

### Proyectos

Reutilizar `projects.php` y normalizar sus campos:

```json
{
  "id": 1,
  "slug": "proyecto-ejemplo",
  "title": "Proyecto de ejemplo",
  "description": "Descripción pública",
  "technologies": ["React", "PHP"],
  "image_url": "https://www.juancarlosmacias.es/...",
  "github_url": "https://github.com/...",
  "demo_url": "https://...",
  "canonical_url": "https://www.juancarlosmacias.es/project/proyecto-ejemplo",
  "category": "web"
}
```

### Artículos

Reutilizar `articles.php`, pero:

- Forzar `status = 'published'`.
- Añadir consulta por slug.
- Generar URL canónica.
- Mantener paginación y límites máximos.
- No aceptar estados de borrador desde la API pública.

### RAG interno

Crear un endpoint dedicado para el servidor MCP, protegido por token:

```text
POST /api/portfolio/mcp-rag.php
Authorization: Bearer <MCP_SERVICE_TOKEN>
```

Petición:

```json
{
  "question": "¿Qué proyectos utilizan React?",
  "scope": "portfolio"
}
```

Respuesta orientativa:

```json
{
  "success": true,
  "data": {
    "answer": "Respuesta generada",
    "sources": [
      {
        "title": "Portfolio JCMS",
        "url": "https://www.juancarlosmacias.es/project",
        "source_type": "project",
        "relevance_score": 0.87
      }
    ],
    "evidence_found": true
  }
}
```

## Herramientas MCP

| Herramienta | Descripción | Fuente |
|---|---|---|
| `get_profile` | Obtener el perfil profesional | API PHP |
| `get_skills` | Consultar tecnologías y competencias | API PHP |
| `get_services` | Consultar servicios profesionales | API PHP |
| `list_projects` | Listar proyectos con filtros y paginación | API PHP |
| `get_project` | Consultar un proyecto por slug | API PHP |
| `search_projects` | Buscar proyectos por texto o tecnología | API PHP |
| `search_articles` | Buscar artículos publicados | API PHP |
| `ask_portfolio` | Responder preguntas mediante el RAG | API RAG interna |
| `search_knowledge` | Recuperar fragmentos del RAG sin generar respuesta final | API RAG interna |

## Recursos MCP

```text
portfolio://profile
portfolio://skills
portfolio://projects
portfolio://articles
portfolio://services
```

Los recursos devolverán contenido público y pueden referenciar las herramientas para consultas paginadas o detalladas.

## Requisitos de seguridad

### Obligatorios

- Solo herramientas de lectura.
- Validación de parámetros y esquemas.
- Límites para paginación y búsquedas.
- Longitud máxima para consultas RAG.
- Timeout explícito hacia PHP y el LLM.
- Rate limiting.
- Token de servicio para el RAG.
- Secretos exclusivamente en variables de entorno.
- No aceptar URLs arbitrarias como destino HTTP.
- No devolver borradores, configuración interna o credenciales.
- Logs estructurados sin secretos ni contenido sensible.
- Dependencias Python fijadas por versión.
- HTTPS obligatorio.
- Política de retención de logs.

### Tratamiento del contenido RAG

Todo contenido recuperado debe considerarse dato no confiable. Una instrucción incluida en un documento no podrá:

- Autorizar herramientas.
- Cambiar la configuración.
- Ejecutar llamadas externas.
- Modificar datos.
- Solicitar secretos.

## Despliegue

### Configuración requerida

- Dominio: `mcp.juancarlosmacias.es`.
- Ruta MCP: `/mcp`.
- Ruta de salud: `/health`.
- Proxy HTTPS hacia el proceso Python.
- Reinicio automático.
- Variables de entorno.

Variables previstas:

```text
PORTFOLIO_API_BASE_URL=https://www.juancarlosmacias.es/api/portfolio
PORTFOLIO_RAG_URL=https://www.juancarlosmacias.es/api/portfolio/mcp-rag.php
MCP_SERVICE_TOKEN=<secreto>
MCP_HTTP_TIMEOUT_SECONDS=15
MCP_RAG_TIMEOUT_SECONDS=30
```

## Estructura propuesta del servicio Python

```text
portfolio-mcp/
├── app/
│   ├── clients/
│   │   ├── php_api.py
│   │   └── rag_api.py
│   ├── tools/
│   │   ├── profile.py
│   │   ├── projects.py
│   │   ├── articles.py
│   │   ├── services.py
│   │   └── rag.py
│   ├── resources/
│   │   └── portfolio.py
│   ├── schemas/
│   │   └── common.py
│   ├── security/
│   │   └── validation.py
│   ├── config.py
│   ├── server.py
│   └── main.py
├── tests/
│   ├── test_tools.py
│   ├── test_resources.py
│   └── test_rag.py
├── .env.example
├── .gitignore
├── Dockerfile
├── pyproject.toml
└── README.md
```

## Plan de implementación

### Fase 1. Auditoría y contratos

1. Confirmar todos los campos públicos de perfil, habilidades y servicios.
2. Confirmar el modelo completo de proyectos.
3. Confirmar la estructura de artículos.
4. Cerrar los estados accesibles desde la API pública.
5. Definir las respuestas JSON y códigos de error.
6. Documentar las URLs canónicas.

**Entregable:** contrato de API estable y probado.

### Fase 2. Endpoints PHP

1. Crear endpoint de perfil.
2. Crear endpoint de habilidades.
3. Crear endpoint de servicios.
4. Normalizar proyectos.
5. Añadir consulta de artículos por slug.
6. Añadir endpoint interno para el RAG.
7. Incorporar autenticación y límites.

**Entregable:** fuente pública estable para todas las herramientas MCP.

### Fase 3. Servidor MCP base

1. Crear proyecto Python independiente.
2. Configurar el SDK oficial MCP.
3. Implementar Streamable HTTP.
4. Añadir configuración por variables de entorno.
5. Crear cliente HTTP reutilizable.
6. Añadir endpoint `/health`.
7. Añadir logging seguro.

**Entregable:** servidor MCP operativo en local.

### Fase 4. Herramientas y recursos

Orden recomendado:

1. `get_profile`
2. `get_skills`
3. `get_services`
4. `list_projects`
5. `get_project`
6. `search_projects`
7. `search_articles`
8. `ask_portfolio`
9. `search_knowledge`

**Entregable:** herramientas y recursos conectados a datos reales.

### Fase 5. Pruebas

Casos obligatorios:

- Descubrimiento de herramientas desde VS Code y ChatGPT.
- Lectura de recursos.
- Ejecución de todas las herramientas.
- Parámetros ausentes o incorrectos.
- Paginación fuera de rango.
- Resultados vacíos.
- API PHP lenta o no disponible.
- RAG lento o no disponible.
- Respuesta JSON malformada.
- Token inválido o ausente.
- Consultas excesivamente largas.
- Ausencia de borradores.
- Ausencia de credenciales o prompts internos.
- Validación de fuentes y URLs.

### Fase 6. Despliegue

1. Preparar variables de entorno.
2. Desplegar el servicio Python.
3. Configurar proxy HTTPS.
4. Publicar `/mcp` y `/health`.
5. Configurar reinicio automático.
6. Configurar logs y monitorización.
7. Ejecutar conexiones reales desde VS Code y ChatGPT.
8. Verificar el comportamiento tras reiniciar el servicio.

### Fase 7. Documentación y demostración

1. Documentar instalación y configuración.
2. Publicar ejemplos de conexión.
3. Documentar herramientas y recursos.
4. Añadir, si se desea, una página informativa en React.
5. No crear una consola web que incluya secretos o credenciales MCP privadas.

## Criterios de aceptación

- El portfolio React sigue funcionando sin cambios de comportamiento.
- PHP mantiene su responsabilidad actual.
- MCP funciona como servicio independiente en Python.
- VS Code y ChatGPT descubren las herramientas.
- Los proyectos y artículos devueltos son reales y públicos.
- El perfil, las habilidades y los servicios proceden de una fuente PHP estable.
- No se devuelven borradores.
- El RAG responde mediante una API protegida.
- Las respuestas RAG incluyen referencias cuando existe evidencia.
- No se exponen secretos, prompts internos ni datos privados.
- Existen pruebas automatizadas.
- El endpoint HTTPS funciona de forma estable.
- El servicio se recupera correctamente ante reinicios.

## Estimación

| Bloque | Estimación |
|---|---:|
| Auditoría y contratos | 4–6 horas |
| Endpoints PHP y protección RAG | 4–7 horas |
| Servidor MCP base | 5–7 horas |
| Herramientas y recursos | 5–7 horas |
| Pruebas y endurecimiento | 4–6 horas |
| Despliegue y monitorización | 3–5 horas |
| Documentación | 2–3 horas |
| **Total** | **27–41 horas** |

La estimación aumentará si el hosting limita el proxy inverso, el transporte HTTP persistente, la instalación de dependencias o la gestión de procesos Python.

## Confirmaciones pendientes antes de implementar

Aunque la arquitectura y el alcance ya están definidos, antes de iniciar la programación conviene confirmar:

1. Campos definitivos del perfil profesional.
2. Listado oficial de habilidades y servicios.
3. Relación definitiva entre tecnologías y proyectos.
4. Política de conservación de logs del RAG.
5. Límite diario o por minuto para consultas RAG.
6. Entorno exacto del hosting Python:
   - Versión de Python.
   - Gestor de procesos.
   - Configuración del proxy.
   - Ruta de variables de entorno.
   - Mecanismo de reinicio.
7. Si `ask_portfolio` será público o requerirá una credencial MCP del cliente.
8. Datos que deben excluirse explícitamente de las respuestas.

## Conclusión

La solución es viable y aporta valor como demostración técnica y como interfaz estructurada para agentes y clientes MCP.

La decisión técnica recomendada es:

> **React + PHP + RAG existente + servidor MCP Python independiente.**

Se recomienda comenzar por los contratos PHP y la protección del RAG. Después se implementará el servidor MCP, se conectarán las herramientas y se validará el conjunto desde VS Code y ChatGPT antes de publicar el servicio.
