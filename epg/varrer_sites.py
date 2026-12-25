# Visita os sites oficiais listados em epg/sites.txt e guarda as paginas que trazem grade de horarios.
# Uso: python3 epg/varrer_sites.py pasta_de_saida
import html, re, socket, ssl, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HORA = re.compile(r"(?<![\d:])(?:[01]?\d|2[0-3])\s?(?:[:hH.]\s?[0-5]\d|h\b)(?!\d)")
LINK = re.compile(r"program|grade|schedule|guia|agenda|palinsest|horario|parrilla|guide|grille|ramow|musor|yayin|emis|raspored|gids|tabla|epg", re.I)
RUIM = re.compile(r"\.(jpg|jpeg|png|gif|webp|mp4|mp3|zip|css|js)(\?|$)|mailto:|whatsapp|facebook|instagram|twitter|youtube", re.I)
CTX = ssl.create_default_context()


def pega(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36",
                                             "Accept-Language": "pt-BR,pt;q=0.9"})
    with urllib.request.urlopen(r, timeout=20, context=CTX) as f:
        b = f.read(3_000_000)
        cs = f.headers.get_content_charset() or (b"iso-8859-1" in b[:3000].lower() and "latin-1") or "utf-8"
        return f.geturl(), f.headers.get("Content-Type", ""), b.decode(cs, "replace")


def texto(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", h)
    h = re.sub(r"(?i)<(br|/p|/div|/li|/tr|/h\d|/td|/th|/span|/a)[^>]*>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\r\xa0]+", " ", t)).strip()


def existe(h):
    try:
        socket.getaddrinfo(h, 443)
        return True
    except OSError:
        return False


def enderecos(s):
    """'tvfulana' vira os enderecos possiveis que existem de verdade; os que ja sao URL ficam como estao."""
    r = []
    for x in s.split():
        if x.startswith("http"):
            r.append(x)
            continue
        if "." in x:
            for p in ("www.", ""):
                if existe(p + x):
                    r += ["https://" + p + x, "http://" + p + x]
                    break
            continue
        for f in (".com.br", ".tv.br", ".com", ".tv", ".net.br", ".net", ".org.br"):
            for p in ("www.", ""):
                if existe(p + x + f):
                    r += ["https://" + p + x + f, "http://" + p + x + f]
                    break
    for u in [x for x in r if x.startswith("https")][:3]:
        r += [u + "/" + c for c in ("palinsesto", "programacion", "program", "programacao", "schedule", "guida-tv")]
    return r


def canal(l):
    nome, urls = l.split("|", 1)
    urls = " ".join(enderecos(urls))
    vistas, achados, notas = set(), [], []
    fila = [(u, 0) for u in urls.split()]
    while fila and len(vistas) < 40:
        u, nivel = fila.pop(0)
        if u.rstrip("/") in vistas:
            continue
        vistas.add(u.rstrip("/"))
        try:
            fim, tipo, h = pega(u)
        except Exception as e:
            notas.append("%s: %s" % (u, getattr(e, "code", "") or type(e).__name__))
            continue
        if "html" not in tipo and "json" not in tipo:
            notas.append("%s: %s" % (u, tipo[:30]))
            continue
        t = texto(h)
        n = len(HORA.findall(t))
        ti = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
        notas.append("%s: ok, %d horarios [%s] {%d}" % (fim, n, html.unescape(re.sub(r"\s+", " ", ti[1]).strip())[:70] if ti else "", len(t)))
        if n >= 8:
            achados.append((n, fim, t))
        if nivel < 2:
            for m in re.finditer(r'(?is)<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h):
                alvo = urllib.parse.urljoin(fim, html.unescape(m[1].strip()))
                rot = re.sub(r"<[^>]+>", " ", m[2])
                if alvo.startswith("http") and not RUIM.search(alvo) and (LINK.search(urllib.parse.urlparse(alvo).path) or LINK.search(rot[:60])):
                    if urllib.parse.urlparse(alvo).netloc.split(".")[-3:] == urllib.parse.urlparse(fim).netloc.split(".")[-3:] and len(fila) < 12:
                        fila.append((alvo, nivel + 1))
    return nome, achados, notas


linhas = [x for x in open("epg/sites3.txt", encoding="utf-8").read().splitlines() if "|" in x]
with ThreadPoolExecutor(24) as ex:
    res = list(ex.map(canal, linhas))
with open(sys.argv[1] + "/sites.txt", "w", encoding="utf-8") as f:
    for nome, ach, notas in res:
        f.write("\n@@@ %s\n" % nome + "".join("  - %s\n" % x for x in notas))
        for n, u, t in sorted(ach, reverse=True)[:4]:
            f.write("=== %s (%d)\n%s\n" % (u, n, t[:9000]))
print(len(res), "canais;", sum(bool(a) for _, a, _ in res), "com horarios")
