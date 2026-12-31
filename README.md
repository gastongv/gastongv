<img src="assets/portada.svg" width="100%" alt="Gastón Villagra. Infraestructura, automatización e IA en producción. Salta, Argentina. A las 3 de la mañana se cae un proxy y un watchdog lo levanta solo.">

<p align="center"><a href="https://www.linkedin.com/in/gaston010gv/"><img src="assets/boton-linkedin.svg" height="42" alt="LinkedIn"></a>&nbsp;<a href="https://www.tiktok.com/@codigoyagentes"><img src="assets/boton-tiktok.svg" height="42" alt="TikTok"></a>&nbsp;<a href="https://gastongv.github.io/codigo-y-agentes/"><img src="assets/boton-guia.svg" height="42" alt="Código y Agentes"></a></p>

Opero un stack multi-tenant en producción (n8n, Chatwoot, WhatsApp Business API, Supabase, Redis, Docker) para clientes reales. Lo monitoreo con Prometheus y Grafana, y le sumo IA donde tiene sentido.

<p align="center"><a href="https://github.com/gastongv/ojal"><img src="assets/ojal.svg" width="400" alt="Ojal: tu Android como webcam de Windows, por USB. Rust, MIT."></a><a href="https://github.com/gastongv/codigo-y-agentes"><img src="assets/codigo-y-agentes.svg" width="400" alt="Código y Agentes: recetas para hacer videos con HTML y agentes."></a><a href="#cómo-uso-la-ia"><img src="assets/cache-llm.svg" width="400" alt="LLM Cache Gateway: tres capas para no pagar dos veces lo mismo."></a><a href="#cómo-uso-la-ia"><img src="assets/escuadron-nocturno.svg" width="400" alt="Escuadrón Nocturno: tres agentes revisan la infraestructura, solo lectura."></a><a href="#con-qué-trabajo"><img src="assets/monitoreo.svg" width="400" alt="Monitoreo multi-cliente: paneles aislados y alertas que se leen."></a><a href="#cómo-uso-la-ia"><img src="assets/mcp-redmine.svg" width="400" alt="MCP para Redmine: tickets en lenguaje natural."></a></p>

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
