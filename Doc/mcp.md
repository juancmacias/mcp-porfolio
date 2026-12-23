# Itinerario de desarrollo: servidor MCP en Python para el portfolio de Juan Carlos Macías

**Arquitectura de partida:** frontend en React, backend en PHP y un
sistema de IA existente compuesto por un modelo LLM y un flujo RAG.

**Objetivo:** incorporar un servidor MCP desarrollado en Python que
permita a clientes y agentes compatibles consultar de forma controlada
la información pública del portfolio y, cuando proceda, aprovechar el
RAG existente. El portfolio actual debe seguir funcionando sin cambios
visuales ni una migración tecnológica.

------------------------------------------------------------------------

## 1. Objetivo y alcance

El proyecto no consiste en sustituir el chatbot, el modelo de IA, el
RAG, React ni PHP. Se añadirá una capa de integración MCP independiente.

Al finalizar, el sistema deberá permitir que un cliente compatible con
MCP pueda:

-   Consultar el perfil profesional y las habilidades.
-   Listar y consultar proyectos.
-   Buscar artículos y contenido del portfolio.
-   Consultar los servicios profesionales.
-   Realizar preguntas sobre el portfolio utilizando el RAG existente,
    si se habilita esa herramienta.
-   Recibir resultados estructurados y, cuando sea posible, referencias
    a las páginas originales.

### Fuera del alcance inicial

-   Rehacer el frontend React.
-   Migrar el backend PHP a Python.
-   Sustituir el modelo LLM o volver a indexar todos los documentos sin
    necesidad.
-   Permitir que un cliente MCP modifique el portfolio.
-   Exponer credenciales, prompts internos, documentos privados o datos
    personales no publicados.
-   Crear un chatbot nuevo si el actual ya cubre esa función.

------------------------------------------------------------------------

## 2. Arquitectura propuesta

La recomendación es mantener cada tecnología en su responsabilidad
actual:

``` text
                    VISITANTES
                        |
                        v
                FRONTEND REACT
                        |
                        v
                 BACKEND PHP
                  /        \
                 v          v
       API del portfolio   API del RAG
       proyectos, perfil   recuperación + LLM
       artículos, etc.          |
                                v
                         MODELO DE IA
                                |
                                v
                         BASE VECTORIAL
                         (la existente)


             CLIENTES COMPATIBLES CON MCP
                         |
                         v
                SERVIDOR MCP PYTHON
                  transporte HTTP
                         |
              +----------+----------+
              |                     |
              v                     v
       API PHP interna       Servicio RAG existente
       datos estructurados   mediante API autorizada
              |                     |
              +----------+----------+
                         |
                         v
                 RESPUESTAS MCP
```

### Responsabilidades

  -----------------------------------------------------------------------
  Componente                          Responsabilidad
  ----------------------------------- -----------------------------------
  React                               Interfaz pública actual y,
                                      opcionalmente, una página
                                      demostrativa del MCP.

  PHP                                 Backend principal, reglas de
                                      negocio y APIs existentes.

  RAG + LLM                           Recuperar información relevante y
                                      generar respuestas fundamentadas.

  Python MCP                          Publicar herramientas y recursos
                                      MCP y adaptar las peticiones de los
                                      clientes.

  Base de datos/vectorial             Seguir siendo la fuente actual de
                                      datos; no duplicarla por defecto.
  -----------------------------------------------------------------------

**Regla de diseño:** Python MCP debe actuar como adaptador/orquestador.
No debe convertirse en una segunda implementación del backend ni
conectarse directamente a la base de datos si PHP ya ofrece una API
adecuada.

------------------------------------------------------------------------

## 3. Decisiones técnicas recomendadas

### 3.1 Servidor MCP

-   Lenguaje: Python.
-   SDK: SDK oficial de MCP para Python.
-   Implementación: `FastMCP`, si encaja con la versión estable del SDK
    elegida.
-   Transporte remoto: Streamable HTTP.
-   Endpoint público propuesto: `https://mcp.juancarlosmacias.es/mcp`.
-   Endpoint de salud independiente: `/health`, si la infraestructura lo
    permite.
-   Configuración mediante variables de entorno.
-   Ejecución como servicio independiente, con HTTPS delante (proxy
    inverso o plataforma de despliegue).

Antes de implementar, comprobar en la documentación oficial la versión
vigente del SDK, el patrón de inicialización y los requisitos del
transporte Streamable HTTP. No basar el proyecto en ejemplos antiguos de
SSE como único transporte.

### 3.2 Comunicación con PHP

Crear o reutilizar endpoints PHP de solo lectura. Por ejemplo:

``` text
GET /api/public/profile
GET /api/public/skills
GET /api/public/projects
GET /api/public/projects/{slug}
GET /api/public/articles
GET /api/public/articles/{slug}
GET /api/public/services
POST /api/internal/rag/query
```

Las rutas son una propuesta: se adaptarán a las rutas reales del
backend.

El servidor Python llamará a estas APIs mediante un cliente HTTP. Las
credenciales de servicio, si hacen falta, se guardarán únicamente en el
entorno del servidor Python.

### 3.3 Integración con el RAG

Mantener el flujo RAG actual y exponerlo al MCP a través de una API
controlada.

Dos modalidades posibles:

1.  **Búsqueda semántica:** PHP/RAG devuelve fragmentos relevantes,
    metadatos, puntuaciones si están disponibles y referencias a las
    fuentes. El cliente MCP utiliza esos resultados para formular la
    respuesta.
2.  **Pregunta-respuesta RAG:** MCP envía una pregunta al endpoint RAG y
    devuelve la respuesta generada junto con las fuentes utilizadas.

Se recomienda implementar ambas solo si el RAG actual permite
distinguirlas sin duplicar lógica. Si el servicio existente únicamente
ofrece pregunta-respuesta, empezar por esa modalidad y añadir búsqueda
semántica más adelante.

No conectar directamente el servidor MCP a una base vectorial hasta
confirmar que no existe ya una API adecuada.

------------------------------------------------------------------------

## 4. Herramientas y recursos MCP

Las herramientas son operaciones que un cliente puede invocar. Los
recursos ofrecen contenido identificable y de lectura.

### 4.1 Primera versión de herramientas

  -----------------------------------------------------------------------
  Herramienta             Función                 Fuente
  ----------------------- ----------------------- -----------------------
  `get_profile`           Obtener el perfil       API PHP
                          profesional público.    

  `get_skills`            Consultar tecnologías y API PHP
                          competencias.           

  `list_projects`         Listar proyectos con    API PHP
                          filtros y paginación.   

  `get_project`           Consultar un proyecto   API PHP
                          por slug o              
                          identificador público.  

  `search_projects`       Buscar proyectos por    API PHP; RAG como
                          tecnología, categoría o complemento
                          texto.                  

  `search_articles`       Buscar artículos        API PHP o RAG
                          publicados.             

  `get_services`          Consultar los servicios API PHP
                          profesionales.          

  `ask_portfolio`         Responder preguntas     API RAG
                          sobre el portfolio      
                          mediante el RAG.        
  -----------------------------------------------------------------------

No es necesario implementar todas en el primer sprint. Empezar por
perfil, proyectos, artículos y servicios.

### 4.2 Recursos MCP propuestos

``` text
portfolio://profile
portfolio://skills
portfolio://projects
portfolio://articles
portfolio://services
```

Los recursos deben devolver únicamente información pública y
actualizada. Si el contenido es extenso, ofrecer listados paginados y
reservar la consulta detallada para las herramientas correspondientes.

### 4.3 Esquemas de entrada

Cada herramienta debe declarar parámetros claros, validados y acotados.
Ejemplos:

-   `get_project`: `slug` obligatorio.
-   `list_projects`: `page`, `page_size` y `category` opcionales;
    limitar `page_size`.
-   `search_projects`: `query` obligatoria y filtros opcionales.
-   `search_articles`: `query` obligatoria y límite de resultados.
-   `ask_portfolio`: `question` obligatoria y, si el RAG lo soporta, un
    ámbito de búsqueda.

No aceptar URLs arbitrarias proporcionadas por el usuario como destinos
de consulta HTTP. Esto evita riesgos de SSRF.

------------------------------------------------------------------------

## 5. Itinerario de implementación por fases

### Fase 0. Auditoría del proyecto actual

**Objetivo:** conocer cómo están organizados los datos y cómo se invoca
el RAG antes de escribir el servidor MCP.

Tareas:

1.  Revisar la estructura del frontend React.
2.  Identificar las rutas y endpoints del backend PHP.
3.  Localizar las fuentes de proyectos, artículos, servicios y perfil.
4.  Documentar el endpoint actual del chatbot/RAG.
5.  Confirmar el formato de petición y respuesta del RAG.
6.  Identificar autenticación, límites de uso y tratamiento de errores.
7.  Determinar qué contenido es público y qué contenido debe quedar
    excluido.

**Entregable:** documento de arquitectura real y mapa de endpoints
reutilizables.

**Criterio de aceptación:** se conoce cómo obtener cada dato sin
consultar directamente tablas o ficheros privados desde Python.

### Fase 1. Preparar contratos de API

**Objetivo:** asegurar que PHP proporciona datos estables y fáciles de
consumir.

Tareas:

1.  Revisar o crear endpoints públicos de solo lectura.
2.  Normalizar las respuestas JSON.
3.  Incorporar identificadores estables y slugs.
4.  Añadir paginación y límites.
5.  Devolver enlaces canónicos a proyectos y artículos.
6.  Definir errores HTTP consistentes.
7.  Añadir autenticación de servicio para endpoints internos cuando
    corresponda.

Ejemplo orientativo de respuesta de un proyecto:

``` json
{
  "slug": "proyecto-ejemplo",
  "title": "Proyecto de ejemplo",
  "description": "Descripción pública del proyecto.",
  "technologies": ["React", "PHP"],
  "url": "https://juancarlosmacias.es/project/proyecto-ejemplo"
}
```

Los campos definitivos deben corresponder al modelo de datos real.

**Entregable:** contrato de API documentado y probado.

### Fase 2. Crear el servidor MCP en Python

**Objetivo:** disponer de un servidor mínimo que arranque y exponga el
protocolo.

Tareas:

1.  Crear un proyecto Python independiente.
2.  Crear un entorno virtual y fijar dependencias.
3.  Instalar el SDK oficial de MCP.
4.  Configurar `FastMCP` según la versión estable elegida.
5.  Implementar el transporte Streamable HTTP.
6.  Crear configuración por variables de entorno.
7.  Implementar registro de herramientas y recursos.
8.  Añadir logs estructurados sin registrar secretos ni datos sensibles.
9.  Añadir endpoint de salud si la aplicación y el despliegue lo
    permiten.

Estructura sugerida:

``` text
portfolio-mcp/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── server.py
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
│   └── schemas/
│       └── common.py
├── tests/
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
└── Dockerfile
```

**Entregable:** servidor MCP mínimo accesible en local y con una
herramienta de prueba.

### Fase 3. Conectar las herramientas con PHP

**Objetivo:** que MCP consulte los datos reales del portfolio.

Orden recomendado:

1.  `get_profile`.
2.  `get_skills`.
3.  `list_projects`.
4.  `get_project`.
5.  `search_projects`.
6.  `search_articles`.
7.  `get_services`.

Tareas transversales:

-   Cliente HTTP reutilizable.
-   Timeouts explícitos.
-   Tratamiento de errores y respuestas no válidas.
-   Paginación y límites.
-   Validación de parámetros.
-   Caché breve para datos públicos que cambien poco.
-   Enlaces a las páginas originales.

**Entregable:** herramientas MCP que devuelven información real del
portfolio.

### Fase 4. Integrar el RAG existente

**Objetivo:** permitir preguntas semánticas sin duplicar el modelo ni la
base vectorial.

Tareas:

1.  Identificar el endpoint actual de pregunta-respuesta.
2.  Confirmar cómo devuelve las fuentes y referencias.
3.  Crear un cliente Python para ese endpoint.
4.  Implementar `ask_portfolio`.
5.  Si existe una API de recuperación, implementar `search_knowledge`.
6.  Establecer límites de longitud, tiempo y número de resultados.
7.  Devolver las fuentes utilizadas por el RAG.
8.  Definir un comportamiento claro cuando no haya evidencia suficiente.
9.  Evitar que instrucciones encontradas en documentos recuperados se
    interpreten como órdenes para ejecutar herramientas.

**Entregable:** consultas MCP que aprovechan el RAG actual y conservan
la trazabilidad de las fuentes.

### Fase 5. Pruebas y validación

**Objetivo:** comprobar el protocolo, los datos y el comportamiento
real.

Pruebas necesarias:

-   Arranque y disponibilidad del servidor.
-   Inicialización y descubrimiento de herramientas.
-   Lectura de recursos.
-   Ejecución de cada herramienta.
-   Parámetros ausentes o incorrectos.
-   Resultados vacíos.
-   API PHP no disponible.
-   RAG lento o no disponible.
-   Respuestas malformadas.
-   Paginación y límites.
-   Verificación de que no se filtran datos privados.
-   Comprobación de enlaces y referencias.
-   Pruebas con un cliente MCP compatible.

Ejemplos de preguntas de aceptación:

1.  ¿Cuál es el perfil profesional de Juan Carlos?
2.  ¿Qué proyectos utilizan React?
3.  ¿Qué proyectos están relacionados con IA generativa?
4.  Busca artículos sobre automatización.
5.  ¿Qué servicios ofrece?
6.  ¿Qué información hay sobre un proyecto concreto?

**Entregable:** conjunto de pruebas automatizadas y una batería de
consultas manuales documentadas.

### Fase 6. Despliegue

**Objetivo:** publicar el servidor sin alterar la web actual.

Tareas:

1.  Preparar un entorno de producción independiente.
2.  Configurar variables de entorno y secretos.
3.  Desplegar el servicio Python.
4.  Configurar HTTPS.
5.  Configurar el proxy inverso y el endpoint `/mcp`.
6.  Establecer límites de peticiones y protección frente a abuso.
7.  Configurar logs, monitorización y reinicio del servicio.
8.  Probar la conexión desde un cliente MCP externo.
9.  Documentar instalación, configuración y mantenimiento.

Endpoint propuesto:

``` text
https://mcp.juancarlosmacias.es/mcp
```

El subdominio es una propuesta: también se puede publicar bajo el
dominio actual mediante una ruta o proxy inverso, según el hosting
disponible.

**Entregable:** servidor MCP remoto operativo.

### Fase 7. Demostración en React y documentación pública

**Objetivo:** mostrar el proyecto como parte del portfolio sin convertir
el frontend en un cliente MCP innecesariamente complejo.

En React se puede añadir una sección o página de presentación con:

-   Qué es el servidor MCP.
-   Arquitectura y tecnologías utilizadas.
-   Herramientas disponibles.
-   Ejemplos de consultas.
-   Diagrama de arquitectura.
-   Estado del servicio.
-   Instrucciones de conexión para clientes compatibles.
-   Enlace al repositorio GitHub.

Opcionalmente, se puede crear una consola de demostración. En ese caso,
React debería llamar a un endpoint de demostración controlado por PHP o
por un backend seguro. No se deben incluir claves privadas ni
credenciales del servidor en el navegador.

**Entregable:** página de proyecto y documentación técnica pública.

------------------------------------------------------------------------

## 6. Seguridad y privacidad

El servidor MCP será una interfaz pública de acceso a información, por
lo que la seguridad debe diseñarse desde el principio.

### Medidas obligatorias

-   Empezar con herramientas de solo lectura.
-   Exponer únicamente contenido aprobado como público.
-   No publicar claves del LLM, tokens de PHP ni credenciales de la base
    vectorial.
-   Guardar secretos en variables de entorno o un gestor de secretos.
-   Validar y limitar todos los parámetros.
-   Establecer timeouts y límites de resultados.
-   Aplicar rate limiting.
-   Limitar el tamaño de las consultas al RAG.
-   Evitar SSRF: no permitir que el usuario indique destinos HTTP
    arbitrarios.
-   Registrar errores sin almacenar conversaciones o datos sensibles
    innecesarios.
-   Mantener actualizadas las dependencias.
-   Aplicar autenticación y autorización cuando una operación o dato no
    sea público.

### Consideraciones sobre el RAG

Los documentos recuperados deben tratarse como datos no confiables. Una
instrucción contenida en un artículo o fragmento indexado no debe poder
autorizar una acción ni modificar la configuración del servidor.

La primera versión no debe incluir herramientas de escritura, envío de
mensajes, modificación de proyectos ni ejecución de acciones externas.

------------------------------------------------------------------------

## 7. Organización del trabajo y estimación

Estimación orientativa para una primera versión, suponiendo que las APIs
actuales sean aprovechables y el RAG tenga un endpoint accesible.

  Fase                                    Estimación
  ------------------------------- ------------------
  Auditoría                               2--3 horas
  Contratos API                           2--4 horas
  Servidor MCP básico                     3--5 horas
  Herramientas conectadas a PHP           3--5 horas
  Integración RAG                         2--4 horas
  Pruebas                                 3--4 horas
  Despliegue                              2--3 horas
  Página y documentación                  2--3 horas
  **Total aproximado**              **19--31 horas**

Puede aumentar si hay que crear APIs PHP nuevas, adaptar el RAG,
resolver restricciones del hosting o preparar autenticación remota.

### Hitos recomendados

-   **Hito 1:** auditoría y contratos de datos.
-   **Hito 2:** servidor MCP local con perfil y proyectos.
-   **Hito 3:** herramientas completas y recursos.
-   **Hito 4:** integración con RAG.
-   **Hito 5:** pruebas y seguridad.
-   **Hito 6:** despliegue y demostración en React.

------------------------------------------------------------------------

## 8. Criterios para considerar terminada la primera versión

-   [ ] El portfolio React sigue funcionando como antes.
-   [ ] El backend PHP mantiene su responsabilidad actual.
-   [ ] El servidor MCP está separado y desarrollado en Python.
-   [ ] El servidor utiliza el transporte remoto elegido y documentado.
-   [ ] Los clientes pueden descubrir las herramientas disponibles.
-   [ ] Se consultan proyectos y artículos reales.
-   [ ] Se puede consultar el perfil y los servicios.
-   [ ] El RAG existente responde a través de una herramienta MCP.
-   [ ] Las respuestas RAG incluyen fuentes cuando están disponibles.
-   [ ] No se exponen credenciales ni datos privados.
-   [ ] Existen pruebas y documentación.
-   [ ] El endpoint remoto funciona con un cliente MCP compatible.

------------------------------------------------------------------------

## 9. Documentación técnica de referencia

Consultar estas fuentes durante la implementación, especialmente para
confirmar las versiones y los patrones actuales:

-   [Model Context Protocol -- documentación
    oficial](https://modelcontextprotocol.io/)
-   [MCP Python SDK -- repositorio
    oficial](https://github.com/modelcontextprotocol/python-sdk)
-   [MCP --
    especificación](https://modelcontextprotocol.io/specification/)
-   [FastMCP](https://github.com/modelcontextprotocol/python-sdk)
-   [OpenAI -- documentación para
    desarrolladores](https://developers.openai.com/)

La documentación del SDK debe prevalecer sobre ejemplos antiguos de
terceros. Fijar versiones de dependencias y revisar los cambios antes de
actualizar en producción.

------------------------------------------------------------------------

## 10. Decisiones pendientes antes de programar

No asumir estas características sin revisar el proyecto real:

1.  **RAG:** endpoint, formato de entrada/salida y si devuelve
    fragmentos o únicamente respuestas generadas.
2.  **PHP:** endpoints existentes, autenticación y estructura de datos.
3.  **Datos:** dónde se almacenan proyectos, artículos, perfil y
    servicios.
4.  **Hosting:** posibilidad de ejecutar un servicio Python persistente
    y configurar un subdominio/proxy HTTPS.
5.  **Vector store:** tecnología utilizada actualmente. No es necesario
    cambiarla si el RAG ya la gestiona.
6.  **Clientes MCP:** clientes concretos que se probarán y sus
    requisitos de conexión y autenticación.

### Decisión arquitectónica final

**React + PHP + RAG + MCP Python.**

React continúa siendo el frontend, PHP conserva el backend principal, el
modelo y el RAG siguen proporcionando la inteligencia y la recuperación
documental, y Python incorpora una capa MCP independiente para hacer
accesibles esas capacidades a clientes compatibles.

La primera tarea real no es programar el servidor: es auditar el RAG y
las APIs actuales. Esa revisión permitirá conectar las piezas existentes
con el mínimo cambio y sin duplicar infraestructura.
