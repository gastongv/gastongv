"""Genera los SVG animados del README. Sin dependencias: python scripts/generar.py
Con --actividad solo rehace el gráfico de contribuciones (usa GITHUB_TOKEN)."""
import base64, json, os, sys, urllib.request
from pathlib import Path

A = Path(__file__).resolve().parent.parent / "assets"
FUENTE = base64.b64encode((A / "fuente.woff2").read_bytes()).decode()
BG, PANEL, LINEA = "#1a1b27", "#24283b", "#3b4261"
TXT, DIM, AZUL, VERDE, ROJO, AMBAR, VIOLETA = (
    "#c0caf5", "#8b95c0", "#7aa2f7", "#9ece6a", "#f7768e", "#e0af68", "#bb9af7")


def svg(nombre, w, h, titulo, css, cuerpo):
    (A / nombre).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{titulo}">'
        f'<title>{titulo}</title><style>@font-face{{font-family:CM;font-weight:200 700;src:url(data:font/woff2;base64,{FUENTE}) format("woff2")}}'
        f'text{{font-family:CM,ui-monospace,Consolas,monospace;white-space:pre}}{css}'
        f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{cuerpo}</svg>', encoding="utf-8")


def t(x, y, s, tam=13, color=TXT, peso=400, ancla="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{tam}" fill="{color}" font-weight="{peso}" text-anchor="{ancla}" {extra}>{s}</text>'


def caja(x, y, w, h, r=8, fill=PANEL, stroke=LINEA, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'


class Anim:
    """Junta keyframes escritos en segundos sobre un ciclo fijo."""
    def __init__(self, ciclo):
        self.c, self.css, self.n = ciclo, "", 0

    def __call__(self, pasos, curva="linear"):
        self.n += 1
        k = f"k{self.n}"
        cuerpo = "".join(f"{s / self.c * 100:.2f}%{{{p}}}" for s, p in pasos)
        self.css += f"@keyframes {k}{{{cuerpo}}}.{k}{{animation:{k} {self.c}s {curva} infinite}}"
        return k

    def visible(self, a, b):
        """Visible solo entre a y b segundos."""
        p = []
        if a > 0:
            p += [(0, "opacity:0"), (a, "opacity:0")]
        p += [(a + .01, "opacity:1"), (b - .01, "opacity:1")]
        if b < self.c:
            p += [(b, "opacity:0"), (self.c, "opacity:0")]
        return self(p)


# ---------------------------------------------------------------- portada
def hero():
    W, H, C = 846, 440, 16
    an = Anim(C)
    CAE, REINICIA, VUELVE = 4, 7, 10
    o = [f'<defs><clipPath id="m"><rect width="{W}" height="{H}" rx="14"/></clipPath><clipPath id="b"><rect x="33" y="377" width="780" height="38" rx="8"/></clipPath></defs>'
         f'<g clip-path="url(#m)"><rect width="{W}" height="{H}" fill="{BG}"/>']
    for i, (x, y) in enumerate([(470, 40), (520, 96), (566, 30), (612, 74), (655, 118), (440, 122), (820, 132), (700, 24)]):
        o.append(f'<circle class="es" style="animation-delay:-{i * .7:.1f}s" cx="{x}" cy="{y}" r="1.3" fill="{TXT}"/>')
    o += [t(32, 66, "Gastón Villagra", 40, TXT, 700),
          t(32, 98, "Infraestructura, automatización e IA en producción", 15, AZUL),
          t(32, 122, "Salta, Argentina (UTC-3)", 13, DIM)]
    # reloj
    for hora, a, b, op in (("02:59", 0, CAE, 0), ("03:00", CAE, VUELVE, 0), ("03:01", VUELVE, C, 1)):
        o.append(t(814, 66, hora, 40, TXT, 200, "end", f'class="{an.visible(a, b)}" opacity="{op}"'))
    # mapa
    AN, AL = 120, 46
    nodos = {"u": (32, 236, "Usuarios", "WhatsApp, IG"), "p": (196, 236, "Proxy", ""),
             "n": (360, 236, "n8n", "orquesta"), "c": (540, 168, "Chatwoot", "personas"),
             "a": (540, 236, "Agentes", "IA"), "d": (540, 304, "Supabase", "datos"),
             "l": (694, 236, "LLM", "con caché")}
    med = 236 + AL / 2
    for d in (f"M152 {med}H196", f"M316 {med}H360", f"M480 {med}H540", f"M660 {med}H694",
              f"M510 {med}V191H540", f"M510 {med}V327H540"):
        o.append(f'<path d="{d}" fill="none" stroke="{LINEA}" stroke-width="1.5"/>')

    def viaje(pts, t0, color=AZUL, espera=None, vel=190):
        """Un mensaje recorre los puntos; `espera`=(x, segundo) lo frena en la cola del proxy."""
        ps, seg, (x, y) = [(0, f"opacity:0;transform:translate({pts[0][0]}px,{pts[0][1]}px)")], t0, pts[0]
        pos = lambda x, y, op=1: f"opacity:{op};transform:translate({x}px,{y}px)"
        ps += [(seg, pos(x, y, 0)), (seg + .05, pos(x, y))]
        seg += .05
        resto = pts[1:]
        if espera:
            seg += (espera[0] - x) / 70
            x = espera[0]
            ps += [(seg, pos(x, y)), (espera[1], pos(x, y))]
            seg = espera[1]
        for nx, ny in resto:
            seg += max((abs(nx - x) + abs(ny - y)) / vel, .02)
            x, y = nx, ny
            ps.append((seg, pos(x, y)))
        ps += [(seg + .08, pos(x, y, 0)), (C, pos(x, y, 0))]
        assert seg < C, seg
        o.append(f'<circle class="{an(ps)}" r="4" fill="{color}" opacity="0"/>')

    ini = [(152, med), (510, med)]
    rutas = [ini + [(510, 191), (540, 191)], ini + [(694, med)], ini + [(510, 327), (540, 327)]]
    for i, s in enumerate((0, .55, 1.1, 1.65)):
        viaje(rutas[i % 3], s)
    for i, s in enumerate((4.1, 5.0, 6.1, 7.3)):          # hacen cola mientras el proxy está caído
        viaje(rutas[i % 3], s, AMBAR, (189 - i * 10, VUELVE + .1 + i * .28))
    for i, s in enumerate((11.7, 12.2, 12.7)):
        viaje(rutas[(i + 1) % 3], s)
    for k, (x, y, a, b) in nodos.items():
        o.append(caja(x, y, AN, AL))
        o.append(t(x + 12, y + 20, a, 13.5, TXT, 700) + (t(x + 12, y + 36, b, 11.5, DIM) if b else ""))
    px, py = nodos["p"][:2]
    for txt, col, tramos, op in (("en línea", VERDE, [(0, CAE), (VUELVE, C)], 1),
                                 ("caído", ROJO, [(CAE, REINICIA)], 0), ("reiniciando", AMBAR, [(REINICIA, VUELVE)], 0)):
        for j, (a, b) in enumerate(tramos):
            fin = op if j == len(tramos) - 1 else 0
            o.append(f'<g class="{an.visible(a, b)}" opacity="{fin}">{caja(px, py, AN, AL, fill="none", stroke=col, extra="stroke-width=\"2\"")}'
                     f'{t(px + 12, py + 36, txt, 11.5, col)}</g>')
    # watchdog
    o.append(f'<path d="M256 236V214" stroke="{LINEA}" stroke-width="1.5" stroke-dasharray="3 3"/>' + caja(196, 168, AN, AL, fill=BG)
             + t(208, 188, "Watchdog", 13.5, TXT, 700) + t(208, 204, "vigila", 11.5, DIM))
    pulso = an([(0, "opacity:0"), (REINICIA - .5, "opacity:0;transform:translateY(0)"), (REINICIA - .4, "opacity:1;transform:translateY(0)"),
                (REINICIA, "opacity:1;transform:translateY(22px)"), (REINICIA + .1, "opacity:0;transform:translateY(22px)"), (C, "opacity:0")])
    o.append(f'<circle class="{pulso}" cx="256" cy="214" r="5" fill="{VERDE}" opacity="0"/>')
    # registro
    o.append(caja(32, 376, 782, 40, fill=PANEL) + '<g clip-path="url(#b)">')
    cw = 14 * .5859
    for s, col, a, b, op in (("02:59  todo en orden, los mensajes entran y salen", TXT, 0, CAE, 0),
                             ("03:00  el proxy no responde, los mensajes hacen cola", ROJO, CAE, REINICIA, 0),
                             ("03:00  watchdog: reinicia nginx", AMBAR, REINICIA, VUELVE, 0),
                             ("03:01  servicio arriba, cola entregada. Nadie tuvo que despertarse.", VERDE, VUELVE, C, 1)):
        largo, dur = len(s) * cw, min(len(s) * .03, 2)
        tapa = an([(0, "transform:translateX(0)"), (a, f"transform:translateX(0);animation-timing-function:steps({len(s)})"),
                   (a + dur, f"transform:translateX({largo:.0f}px)"), (C, f"transform:translateX({largo:.0f}px)")])
        o.append(f'<g class="{an.visible(a, b)}" opacity="{op}">{t(48, 401, s, 14, col)}'
                 f'<g class="{tapa}" style="transform:translateX({largo:.0f}px)"><rect x="49" y="380" width="780" height="32" fill="{PANEL}"/>'
                 f'<rect class="cu" x="52" y="388" width="8" height="17" fill="{TXT}"/></g></g>')
    o.append("</g></g>")
    svg("portada.svg", W, H, "Gastón Villagra. Infraestructura, automatización e IA en producción. Salta, Argentina. "
        "Animación: a las 3 de la mañana se cae un proxy, los mensajes hacen cola y un watchdog lo levanta solo.",
        an.css + ".es{animation:es 5s ease-in-out infinite}@keyframes es{0%,100%{opacity:.7}50%{opacity:.15}}"
        ".cu{animation:cu 1s steps(1) infinite}@keyframes cu{50%{opacity:0}}", "".join(o))


# ---------------------------------------------------------------- proyectos
def tarjeta(nombre, titulo, bajada, nota, css, arte):
    svg(f"{nombre}.svg", 423, 218, f"{titulo}: {bajada}", css,
        f'<defs><clipPath id="m"><rect x="5" y="5" width="413" height="208" rx="12"/></clipPath></defs><g clip-path="url(#m)">'
        f'<rect width="423" height="218" fill="{BG}"/><rect x="5" y="5" width="413" height="136" fill="{PANEL}"/>{arte}'
        f'<rect y="141" width="423" height="77" fill="{BG}"/>{t(22, 172, titulo, 18, TXT, 700)}'
        f'{t(401, 171, nota, 11.5, AZUL, 400, "end")}{t(22, 195, bajada, 12.5, DIM)}</g>')


def ojal():
    a = Anim(8)
    mueve = lambda d: a([(0, "transform:translateX(0)"), (1.5, f"transform:translateX({d}px)"), (3.5, f"transform:translateX({d}px)"),
                         (5, f"transform:translateX({-d}px)"), (7, f"transform:translateX({-d}px)"), (8, "transform:translateX(0)")], "ease-in-out")
    cara = lambda x, y, e: (f'<g transform="translate({x} {y}) scale({e})"><circle r="11" cy="-7" fill="{AZUL}"/><path d="M-20 27a20 20 0 0 1 40 0z" fill="{AZUL}"/></g>')
    arte = (f'<rect x="38" y="40" width="124" height="66" rx="10" fill="{BG}" stroke="{DIM}" stroke-width="2"/><circle cx="48" cy="73" r="2.5" fill="{DIM}"/>'
            f'<g class="{mueve(20)}">{cara(104, 74, .9)}<path d="M80 62v-9h9M119 53h9v9M128 88v9h-9M89 97h-9v-9" fill="none" stroke="{VERDE}" stroke-width="2"/></g>'
            f'<path d="M162 73H262" stroke="{LINEA}" stroke-width="5"/><path class="ca" d="M162 73H262" stroke="{VERDE}" stroke-width="2" stroke-dasharray="8 12"/>'
            f'<rect x="262" y="26" width="126" height="80" rx="6" fill="{BG}" stroke="{DIM}" stroke-width="2"/><path d="M325 106v14M300 121h50" stroke="{DIM}" stroke-width="3"/>'
            f'{cara(325, 68, 1.35)}')
    tarjeta("ojal", "Ojal", "Tu Android como webcam de Windows, por USB", "Rust, MIT",
            a.css + ".ca{animation:ca .7s linear infinite}@keyframes ca{to{stroke-dashoffset:-20}}", arte)


def codigo():
    a = Anim(7)
    arte, pistas = "", [(AZUL, [(100, 70), (176, 110), (292, 96)]), (VIOLETA, [(100, 130), (240, 60), (306, 82)]), (VERDE, [(100, 288)])]
    for i, (c, cl) in enumerate(pistas):
        y = 40 + i * 30
        arte += t(28, y + 15, ("html", "voz", "música")[i], 12, DIM)
        for x, w in cl:
            seg = (x - 100) / 288 * 6
            k = a([(0, "opacity:.25"), (seg, "opacity:.25"), (seg + .15, "opacity:1"), (6.7, "opacity:1"), (7, "opacity:.25")])
            arte += f'<rect class="{k}" x="{x}" y="{y}" width="{w}" height="22" rx="4" fill="{c}"/>'
    p = a([(0, "transform:translateX(0)"), (6, "transform:translateX(288px)"), (6.99, "transform:translateX(288px)"), (7, "transform:translateX(0)")])
    arte += f'<g class="{p}"><path d="M100 28V130" stroke="{TXT}" stroke-width="2"/><path d="M94 22h12v6l-6 6-6-6z" fill="{TXT}"/></g>'
    tarjeta("codigo-y-agentes", "Código y Agentes", "Recetas para hacer videos con HTML y agentes", "guía abierta", a.css, arte)


def cache():
    a = Anim(6)
    arte, xs = "", (112, 222, 332)
    for x, n, s, c in zip(xs, ("Redis", "pgvector", "LLM"), ("exacta", "parecida", "de pago"), (VERDE, AZUL, AMBAR)):
        arte += caja(x - 42, 34, 84, 80, fill=BG, stroke=c) + t(x, 55, n, 13, TXT, 700, "middle") + t(x, 104, s, 11.5, DIM, 400, "middle")
    for i, (x, c, s) in enumerate(((112, VERDE, 0), (112, VERDE, .9), (222, AZUL, 1.7), (112, VERDE, 3), (332, AMBAR, 3.7))):
        d, ida = x - 20, (x - 20) / 260
        k = a([(0, "opacity:0"), (s, "opacity:0;transform:translateX(0)"), (s + .05, "opacity:1;transform:translateX(0)"),
               (s + ida, f"opacity:1;transform:translateX({d}px)"), (s + ida + .25, f"opacity:1;transform:translateX({d}px)"),
               (min(s + 2 * ida + .25, 5.9), "opacity:1;transform:translateX(0)"), (min(s + 2 * ida + .3, 5.95), "opacity:0;transform:translateX(0)"), (6, "opacity:0")])
        arte += f'<circle class="{k}" cx="20" cy="78" r="6" fill="{c}" opacity="0"/>'
    tarjeta("cache-llm", "LLM Cache Gateway", "Tres capas para no pagar dos veces lo mismo", "FastAPI", a.css, arte)


def nocturno():
    a = Anim(9)
    arte = f'<path d="M376 28a17 17 0 1 0 14 26 14 14 0 0 1-14-26z" fill="{AMBAR}"/>'
    for f, (n, c) in enumerate((("infra", AZUL), ("containers", VERDE), ("código", VIOLETA))):
        y = 32 + f * 32
        arte += t(26, y + 15, n, 12, DIM)
        for j in range(10):
            seg = .4 + f * .5 + j * .55
            mal = (f, j) == (1, 6)
            col = ROJO if mal else c
            k = a([(0, f"fill:{LINEA}"), (seg, f"fill:{LINEA}"), (seg + .12, f"fill:{TXT}"), (seg + .5, f"fill:{col}"), (8.5, f"fill:{col}"), (9, f"fill:{LINEA}")])
            arte += f'<rect class="{k}" x="{112 + j * 24}" y="{y}" width="18" height="20" rx="4" fill="{col}"/>'
    tarjeta("escuadron-nocturno", "Escuadrón Nocturno", "Tres agentes revisan la infra, solo lectura", "Claude Code", a.css, arte)


def monitoreo():
    a = Anim(8)
    pts = [(24, 100), (56, 92), (88, 98), (120, 84), (152, 92), (184, 80), (216, 88), (244, 34), (272, 38), (300, 82), (332, 90), (364, 78), (400, 86)]
    d = "M" + "L".join(f"{x} {y}" for x, y in pts)
    k = a([(0, "stroke-dashoffset:1"), (5, "stroke-dashoffset:0"), (7.6, "stroke-dashoffset:0;opacity:1"), (8, "stroke-dashoffset:0;opacity:0")])
    al = a([(0, "opacity:0"), (3, "opacity:0"), (3.1, "opacity:1"), (7.6, "opacity:1"), (8, "opacity:0")])
    arte = "".join(f'<path d="M24 {y}H400" stroke="{LINEA}"/>' for y in (28, 78, 103, 128))
    arte += (f'<path d="M24 53H400" stroke="{ROJO}" stroke-dasharray="5 5"/><path class="{k}" d="{d}" pathLength="1" stroke-dasharray="1" fill="none" stroke="{VERDE}" stroke-width="2.5" stroke-linejoin="round"/>'
             f'<g class="{al}"><circle cx="244" cy="34" r="6" fill="{ROJO}"/>{t(286, 44, "una alerta", 12, ROJO, 700)}</g>')
    tarjeta("monitoreo", "Monitoreo multi-cliente", "Paneles aislados y alertas que se leen", "Grafana", a.css, arte)


def mcp():
    a = Anim(8)
    s = "cerrá el ticket 1042"
    w = len(s) * 13 * .5859
    tapa = a([(0, "transform:translateX(0)"), (.5, f"transform:translateX(0);animation-timing-function:steps({len(s)})"),
              (2.3, f"transform:translateX({w:.0f}px)"), (8, f"transform:translateX({w:.0f}px)")])
    arte = (caja(24, 26, 196, 36, 10, BG, AZUL) + t(36, 49, s, 13)
            + f'<rect class="{tapa}" x="35" y="32" width="{w + 6:.0f}" height="24" fill="{BG}" style="transform:translateX(600px)"/>'
            + f'<rect x="221" y="27" width="200" height="34" fill="{PANEL}"/>'
            + caja(24, 26, 196, 36, 10, "none", AZUL)
            + f'<path d="M122 62V98H236" fill="none" stroke="{LINEA}" stroke-width="1.5"/>'
            + caja(236, 70, 162, 56, 8, BG) + t(250, 92, "Ticket 1042", 13, TXT, 700))
    k = a([(0, "opacity:0;transform:translate(122px,62px)"), (2.5, "opacity:0;transform:translate(122px,62px)"), (2.55, "opacity:1;transform:translate(122px,62px)"),
           (2.9, "opacity:1;transform:translate(122px,98px)"), (3.5, "opacity:1;transform:translate(236px,98px)"), (3.55, "opacity:0;transform:translate(236px,98px)"), (8, "opacity:0")])
    arte += f'<circle class="{k}" r="5" fill="{AZUL}" opacity="0"/>'
    arte += f'<g class="{a.visible(0, 3.6)}" opacity="0">{t(250, 113, "abierto", 12, AMBAR)}</g><g class="{a.visible(3.6, 8)}">{t(250, 113, "cerrado", 12, VERDE)}</g>'
    tarjeta("mcp-redmine", "MCP para Redmine", "Tickets en lenguaje natural", "Node.js", a.css, arte)


def botones():
    for n, s in (("linkedin", "LinkedIn"), ("tiktok", "TikTok"), ("guia", "Código y Agentes")):
        w = round(len(s) * 14 * .5859) + 36
        svg(f"boton-{n}.svg", w, 42, s, "", caja(1, 1, w - 2, 40, 10, BG, AZUL) + t(w / 2, 26, s, 14, TXT, 700, "middle"))


# ---------------------------------------------------------------- actividad
def actividad():
    token = os.environ.get("GITHUB_TOKEN")
    q = '{user(login:"gastongv"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionLevel}}}}}}'
    if token:
        r = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q}).encode(), {"Authorization": f"Bearer {token}"})
        datos = json.load(urllib.request.urlopen(r))
    else:
        datos = json.loads(Path(sys.argv[-1]).read_text())
    cal = datos["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    niv = {"NONE": PANEL, "FIRST_QUARTILE": "#2f4478", "SECOND_QUARTILE": "#4869b3", "THIRD_QUARTILE": AZUL, "FOURTH_QUARTILE": TXT}
    sem, C = cal["weeks"], 9
    o = [f'<rect width="846" height="176" rx="14" fill="{BG}"/>', t(26, 34, f'{cal["totalContributions"]} contribuciones en el último año', 13.5, TXT)]
    for i, s in enumerate(sem):
        desde = 7 - len(s["contributionDays"]) if i == 0 else 0
        cel = "".join(f'<rect x="{26 + i * 15}" y="{52 + (j + desde) * 15}" width="12" height="12" rx="3" fill="{niv[d["contributionLevel"]]}"/>'
                      for j, d in enumerate(s["contributionDays"]))
        o.append(f'<g class="on" style="animation-delay:{i / len(sem) * 5:.2f}s">{cel}</g>')
    svg("actividad.svg", 846, 176, "Contribuciones en GitHub durante el último año",
        f".on{{animation:on {C}s ease-out infinite}}@keyframes on{{0%{{transform:translateY(0);filter:none}}3%{{transform:translateY(-5px);filter:brightness(1.6)}}10%,100%{{transform:translateY(0);filter:none}}}}", "".join(o))


if "--actividad" not in sys.argv:
    for f in (hero, ojal, codigo, cache, nocturno, monitoreo, mcp, botones):
        f()
if os.environ.get("GITHUB_TOKEN") or sys.argv[-1].endswith(".json"):
    actividad()
