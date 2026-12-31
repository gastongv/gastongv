<img src="assets/portada.svg" width="100%" alt="Gastón Villagra. Infraestructura, automatización e IA en producción. Salta, Argentina. A las 3 de la mañana se cae un proxy y un watchdog lo levanta solo.">

<p align="center"><a href="https://www.linkedin.com/in/gaston010gv/"><img src="assets/boton-linkedin.svg" height="42" alt="LinkedIn"></a>&nbsp;<a href="https://www.tiktok.com/@codigoyagentes"><img src="assets/boton-tiktok.svg" height="42" alt="TikTok"></a>&nbsp;<a href="https://gastongv.github.io/codigo-y-agentes/"><img src="assets/boton-guia.svg" height="42" alt="Código y Agentes"></a></p>

Opero un stack multi-tenant en producción (n8n, Chatwoot, WhatsApp Business API, Supabase, Redis, Docker) para clientes reales. Lo monitoreo con Prometheus y Grafana, y le sumo IA donde tiene sentido.

<p align="center"><a href="https://github.com/gastongv/ojal"><img src="assets/ojal.svg" width="400" alt="Ojal: tu Android como webcam de Windows, por USB. Rust, MIT."></a><a href="https://github.com/gastongv/codigo-y-agentes"><img src="assets/codigo-y-agentes.svg" width="400" alt="Código y Agentes: recetas para hacer videos con HTML y agentes."></a><a href="#cómo-uso-la-ia"><img src="assets/cache-llm.svg" width="400" alt="LLM Cache Gateway: tres capas para no pagar dos veces lo mismo."></a><a href="#historias-de-producción"><img src="assets/escuadron-nocturno.svg" width="400" alt="Escuadrón Nocturno: tres agentes revisan la infraestructura, solo lectura."></a><a href="#historias-de-producción"><img src="assets/monitoreo.svg" width="400" alt="Monitoreo multi-cliente: paneles aislados y alertas que se leen."></a><a href="#historias-de-producción"><img src="assets/mcp-redmine.svg" width="400" alt="MCP para Redmine: tickets en lenguaje natural."></a></p>

## Cómo uso la IA

```text
Capa 1 → Determinístico   (checks, reglas, SQL, regex)          → siempre corre, barato, auditable
Capa 2 → LLM              (clasificar, correlacionar, redactar) → opcional, cacheado, con límites
Capa 3 → Humano           (decisiones irreversibles)            → la IA propone, no ejecuta
```

<details>
<summary><b>Ver cómo funciona el LLM Cache Gateway por dentro</b></summary>

<br/>

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant G as Gateway (FastAPI)
    participant R as Redis
    participant V as pgvector
    participant L as LLM API

    C->>G: prompt
    G->>R: hash(prompt normalizado)
    alt Hit exacto
        R-->>G: respuesta
        G-->>C: ⚡ ~ms, costo 0
    else Miss
        G->>V: embedding + búsqueda por similitud
        alt Similitud ≥ umbral
            V-->>G: respuesta semántica
            G-->>C: 🧠 costo embedding
        else Miss
            G->>L: prompt con cache_control
            L-->>G: respuesta
            G->>R: guardar
            G->>V: guardar embedding
            G-->>C: ☁️ costo completo (con prefijo cacheado)
        end
    end
```

```python
async def resolve(prompt: str, tenant: str) -> Answer:
    key = cache_key(tenant, normalize(prompt))

    if hit := await redis.get(key):                      # Capa 1: exacta
        return Answer(hit, layer="exact")

    emb = await embed(prompt)
    if hit := await pgvector.nearest(tenant, emb, min_sim=THRESHOLD):  # Capa 2: semántica
        return Answer(hit.text, layer="semantic")

    text = await llm.complete(prompt, cache_system_prompt=True)       # Capa 3: prompt caching
    await asyncio.gather(
        redis.set(key, text, ex=ttl_for(prompt)),
        pgvector.upsert(tenant, emb, text),
    )
    return Answer(text, layer="llm")
```

</details>

## Historias de producción

Qué se rompió, por qué y cómo se arregló.

<details>
<summary><b>Meta empezó a rechazar webhooks… y el problema no era mi código</b></summary>

<br/>

| | |
|---|---|
| **Síntoma** | Webhooks de WhatsApp fallando de forma intermitente. El código y los certificados estaban bien. |
| **Causa raíz** | Rate-limiting de Meta aplicado **por ASN del proveedor de VPS**, no por IP ni por app. |
| **Fix** | Reverse proxy dedicado en otro proveedor, con Nginx configurado para **resolución DNS dinámica** (Nginx cachea el DNS del upstream al arrancar) + script watchdog en cron que verifica y levanta el servicio. |
| **Aprendizaje** | Cuando todo "está bien" y falla igual, bajá de capa: red, ASN, DNS. |

</details>

<details>
<summary><b>La plataforma de alertas me alertaba… de todo, todo el tiempo</b></summary>

<br/>

| | |
|---|---|
| **Síntoma** | Spam de alertas. Nadie las leía, que es lo mismo que no tener alertas. |
| **Causa raíz** | Reglas con `for: 0m`: cualquier pico de un scrape disparaba, se resolvía y volvía a disparar (flapping). |
| **Fix** | Ventanas `for:` razonables por severidad + workflow en n8n con **deduplicación por estado** y filtro de horario hábil para alertas no críticas. |
| **Aprendizaje** | Una alerta tiene que ser accionable. Si no, es ruido con formato. |

</details>

<details>
<summary><b>El MCP server dejó de funcionar sin que yo tocara nada</b></summary>

<br/>

| | |
|---|---|
| **Síntoma** | La integración de Redmine con Claude Desktop dejó de responder de un día para otro. |
| **Causa raíz** | Breaking change en una versión mayor del SDK de MCP, instalada automáticamente por no tener versión fijada. |
| **Fix** | Pinear la versión del SDK en la configuración del cliente y reparar el entorno Python (`uv`) corrupto. |
| **Aprendizaje** | En tooling de IA, que se mueve rápido, **pinear versiones no es opcional.** |

</details>

<details>
<summary><b>¿Y si la infraestructura se auditara sola de noche?</b></summary>

<br/>

```mermaid
flowchart TB
    CRON[⏰ cron] --> ORQ[Orquestador Bash]
    ORQ --> A1[🖥️ Sub-agente Infra<br/>disco · memoria · servicios]
    ORQ --> A2[🐳 Sub-agente Containers<br/>estado · restarts · logs]
    ORQ --> A3[📝 Sub-agente Código<br/>cambios · config drift]
    A1 & A2 & A3 --> REP[📋 Reporte consolidado]
    ORQ --> COST[💰 Tracking de tokens y costo real]
    SEC{{🔒 Boundaries a nivel OS<br/>usuario sin privilegios · solo lectura}} -.-> A1 & A2 & A3
```

**La clave no fue el prompt, fue el sandbox:** cada sub-agente corre con un usuario del sistema sin privilegios y acceso de solo lectura. Aunque el modelo "quiera" hacer algo, el sistema operativo no lo deja.

</details>

<details>
<summary><b>Backups de Supabase multi-tenant sin depender de nadie</b></summary>

<br/>

| | |
|---|---|
| **Problema** | Varios tenants en Supabase, sin un backup completo propio (esquema + datos) y versionado. |
| **Solución** | Función PL/pgSQL `export_full_backup()` que genera DDL + data, orquestada desde n8n, versionada en GitHub y con reporte automático por email. |
| **Resultado** | Cada backup es un commit: se puede ver qué cambió en el esquema entre dos días con un `git diff`. |

</details>

<details>
<summary><b>Migrar todo el stack sin que los clientes se enteren</b></summary>

<br/>

Migración de VPS legado a nueva infraestructura con Coolify + Nginx: TTL de DNS bajado días antes, servicios levantados en paralelo, sincronización de datos, validación de SSL y corte por DNS. **Sin downtime perceptible** para clientes en producción.

</details>

## Con qué trabajo

| | |
|---|---|
| **Infraestructura** | Linux, Docker, Nginx, Traefik, Coolify, GitHub Actions |
| **Automatización** | n8n, WhatsApp Business API, Meta Graph API, Chatwoot, Evolution API |
| **IA** | Claude API, Claude Code, MCP, LangGraph, pgvector |
| **Código y datos** | Python, FastAPI, Flask, Django, Node.js, Rust, PostgreSQL, Supabase, Redis |
| **Observabilidad** | Prometheus, Grafana, Loki |

<details>
<summary><b>Formación y background</b></summary>

<br/>

- 🎓 **Tecnicatura en Gestión de Infraestructura Cloud y DevOps** — UPATecO *(en curso)*
- 🎓 **Tecnicatura en Desarrollo de Software** — completa
- 🏢 **SAP Basis / Security** — roles y usuarios (PFCG, SU01), RFC (SM59), certificados (STRUST), SSO con SAML2 / Azure AD, migraciones ALE/IDoc, Fiori Launchpad

</details>

<img src="assets/actividad.svg" width="100%" alt="Contribuciones en GitHub durante el último año">
