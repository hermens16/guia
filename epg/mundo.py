# Guia dos canais internacionais que as fontes comuns nao cobrem (lista em epg/mundo.json).
# Uso: python3 epg/mundo.py guias|xml|sites pasta_de_saida
#  guias: coletor aberto iptv-org/epg (pasta ./iptvepg); xml: guias prontos por pais; sites: pagina oficial de cada canal
import gzip, html, json, os, re, socket, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from gerar_epg import baixar, chaves, AGORA

ALVOS = json.load(open(AQUI + "/mundo.json", encoding="utf-8"))
SAIDA = os.path.abspath(sys.argv[2])


def simples(g):
    """{inicio: (fim, campos)} -> [[inicio, fim, titulo, episodio]]"""
    r = []
    for a, (z, c) in sorted(g.items()):
        d = dict(c)
        r.append([int(a.timestamp()), int(z.timestamp()), d["title"], d.get("sub-title", "")])
    return r


def presta(g):
    return any(a <= AGORA + timedelta(hours=8) and z > AGORA for a, (z, _) in g.items()) and len({(dict(c)["title"], dict(c).get("sub-title")) for _, c in g.values()}) >= 3


def grava(nome, d):
    json.dump(d, open(SAIDA + "/" + nome + ".json", "w", encoding="utf-8"), ensure_ascii=False)


def guias():
    porsite, ordem = {}, {}
    for x in ALVOS:
        for n, (s, sid, lang) in enumerate(x["guias"]):
            porsite.setdefault(s, []).append((x["id"], sid, lang, x["nome"]))
            ordem[x["id"], s] = n
    os.makedirs("g", exist_ok=True)

    def um(s):
        e = lambda t: html.escape(t, quote=True)
        c = os.path.abspath("g/%s.channels.xml" % s)
        with open(c, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<channels>\n' + "".join(
                '  <channel site="%s" lang="%s" xmltv_id="%s" site_id="%s">%s</channel>\n' % (s, l, e(i), sid if "&amp;" in sid else e(sid), e(n))
                for i, sid, l, n in porsite[s]) + "</channels>\n")
        z = os.path.abspath("g/%s.xml" % s)
        try:
            p = subprocess.run(["npm", "run", "grab", "---", "--channels=" + c, "--output=" + z, "--days=2", "--maxConnections=5", "--timeout=15000"],
                               cwd="iptvepg", capture_output=True, text=True, timeout=600)
            fim = "" if os.path.exists(z) else (p.stdout + p.stderr)[-300:].replace("\n", " ")
        except subprocess.TimeoutExpired:
            fim = "demorou demais"
        try:
            return s, baixar("file://" + z), fim
        except Exception as x:
            return s, {}, fim + " " + type(x).__name__

    achados = {}
    with ThreadPoolExecutor(6) as ex:
        for s, progs, fim in ex.map(um, porsite):
            ok = [i for i, g in progs.items() if presta(g)]
            print("guia", s, len(porsite[s]), "pedidos,", len(ok), "com grade", fim, flush=True)
            for i in ok:
                k = ordem.get((i, s), 99)
                if i not in achados or k < achados[i][0]:
                    achados[i] = (k, s, simples(progs[i]))
    grava("guias", {i: v[1:] for i, v in achados.items()})
    print("TOTAL guias", len(achados))


def xml():
    paises = {}
    for x in ALVOS:
        if x["iso"]:
            paises.setdefault(x["iso"], []).append(x)
    pasta = {"US": "Usa", "UK": "Unitedkingdom"}
    achados = {}

    def um(iso):
        alvo, r, log = {}, {}, []
        for x in paises[iso]:
            for k in chaves(x["nome"].rsplit(" - ", 1)[0]):
                alvo.setdefault(k, set()).add(x["id"])
        c = {"UK": "gb"}.get(iso, iso.lower())
        nomes = {"IT": "italy", "US": "unitedstates", "CA": "canada", "KR": "southkorea", "IN": "india", "RU": "russia", "UK": "unitedkingdom", "FR": "france", "ES": "spain", "DE": "germany",
                 "RO": "romania", "CL": "chile", "CN": "china", "NL": "netherlands", "PL": "poland", "UA": "ukraine", "HU": "hungary", "TR": "turkey", "DO": "dominicanrepublic", "GR": "greece",
                 "AU": "australia", "AR": "argentina", "FI": "finland", "ID": "indonesia", "MX": "mexico", "CO": "colombia", "AL": "albania", "PE": "peru", "EG": "egypt", "HR": "croatia",
                 "SE": "sweden", "PT": "portugal", "SA": "saudiarabia", "TH": "thailand", "NZ": "newzealand", "IL": "israel", "MK": "macedonia", "PY": "paraguay", "AE": "uae", "BA": "bosnia",
                 "AT": "austria", "CZ": "czech", "SK": "slovakia", "BE": "belgium", "BG": "bulgaria", "PK": "pakistan", "RS": "serbia", "VN": "vietnam", "SG": "singapore", "JP": "japan",
                 "CH": "switzerland", "UY": "uruguay", "HK": "hongkong", "CY": "cyprus", "PH": "philippines", "MY": "malaysia", "ZA": "southafrica", "DK": "denmark", "TW": "taiwan"}
        urls = ["https://iptv-epg.org/files/epg-%s.xml.gz" % c, "https://epg.pw/xmltv/epg_%s.xml.gz" % c.upper()]
        if iso in nomes:
            urls += ["https://www.open-epg.com/files/%s%d.xml.gz" % (nomes[iso], n) for n in range(1, 5)]
            urls += ["https://raw.githubusercontent.com/globetvapp/epg/main/%s/%s%d.xml" % (nomes[iso].capitalize(), nomes[iso], n) for n in range(1, 4)]
        for u in urls:
            try:
                progs, nm = baixar(u, alvo)
            except Exception as e:
                log.append("xml %s %s: %s %s" % (iso, u, type(e).__name__, getattr(e, "code", "")))
                continue
            n = 0
            for fid, ids in sorted(nm.items(), key=lambda t: t[1][0]):
                g = progs.get(fid, {})
                if presta(g):
                    for i in ids[1]:
                        if i not in r:
                            r[i] = (u, simples(g))
                            n += 1
            log.append("xml %s %s: %d casados, +%d" % (iso, u, len(nm), n))
        return r, log

    with ThreadPoolExecutor(4) as ex:
        for r, log in ex.map(um, paises):
            print("\n".join(log), flush=True)
            for i, v in r.items():
                achados.setdefault(i, v)
    grava("xml", achados)
    print("TOTAL xml", len(achados))


HORA = re.compile(r"(?<![\d:.])(?:[01]?\d|2[0-4])\s?[:hH.]\s?[0-5]\d(?![\d.])")
LINK = re.compile(r"progr|grade|sched|sheduler|guia|guide|epg|palinsest|parrilla|horari|grille|sendeplan|ramowk|musor|műsor|yayin|yayın|akis|akış|jadwal|rooster|gids|ohjelma|tabla|tv-?plan|"
                  r"emisi|antena|spored|raspored|сетк|програм|передач|эфир|розклад|πρόγραμμα|προγραμμα|الجدول|برامج|شبكة|לוח|节目|節目|편성|番組|รายการ|ผัง|პროგრამ|хөтөлбөр", re.I)
RUIM = re.compile(r"\.(jpe?g|png|gif|webp|mp4|mp3|zip|css|js|pdf|docx?|xlsx?)(\?|$)|mailto:|whatsapp|facebook|instagram|twitter|youtube|tiktok|/privacy|/tag/", re.I)


def pega(url):
    r = urllib.request.Request(url, headers={"Accept-Language": "en,*;q=0.8", "User-Agent":
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"})
    with urllib.request.urlopen(r, timeout=15) as f:
        b = f.read(3_000_000)
        m = re.search(rb"charset=[\"']?([\w-]+)", b[:4000])
        cs = f.headers.get_content_charset() or (m and m[1].decode()) or "utf-8"
        try:
            return f.geturl(), b.decode(cs, "replace")
        except LookupError:
            return f.geturl(), b.decode("utf-8", "replace")


def linhas(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>|<!--.*?-->", " ", h)
    h = re.sub(r"(?i)<(br|/p|/div|/li|/tr|/h\d|/td|/th|/span|/a|/time|/strong|/b|/dt|/dd)\b[^>]*>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in t.split("\n")) if x]


def visita(x):
    notas, achados, vistas, fila = [], [], set(), [(x["site"], 0)]
    while fila and len(vistas) < 9:
        fila.sort(key=lambda t: t[1])
        u, _ = fila.pop(0)
        if u.rstrip("/") in vistas:
            continue
        vistas.add(u.rstrip("/"))
        try:
            fim, h = pega(u)
        except Exception as e:
            notas.append("X %s %s %s" % (u, type(e).__name__, getattr(e, "code", "") or str(getattr(e, "reason", ""))[:60]))
            continue
        L = linhas(h)
        n = sum(len(HORA.findall(l)) for l in L)
        notas.append("ok %s %d" % (fim, n))
        if n >= 8:
            achados.append((n, fim, L))
        base = ".".join(urllib.parse.urlparse(fim).netloc.split(".")[-2:])
        for m in re.finditer(r'(?is)<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h):
            try:
                alvo = urllib.parse.urljoin(fim, html.unescape(m[1].strip()))
                p = urllib.parse.unquote(urllib.parse.urlparse(alvo).path)
            except ValueError:
                continue
            rot = re.sub(r"<[^>]+>", " ", m[2])[:50]
            if alvo.startswith("http") and base in alvo and not RUIM.search(alvo):
                nota = bool(LINK.search(rot)) * 2 + bool(LINK.search(p)) - p.count("/") * .3 - (len(p) > 60)
                if LINK.search(rot) or LINK.search(p):
                    fila.append((alvo, 2 - nota))
    return x, notas, achados


def sites():
    al = [x for x in ALVOS if x["site"].startswith("http")]
    with open(SAIDA + "/sites.txt", "w", encoding="utf-8") as f, ThreadPoolExecutor(40) as ex:
        n = 0
        for x, notas, ach in ex.map(visita, al):
            f.write("\n@@@ %s|%s|%s\n%s\n" % (x["id"], x["nome"], x["iso"], "\n".join("  - " + t for t in notas)))
            for q, u, L in sorted(ach, key=lambda t: -t[0])[:3]:
                f.write("=== %s (%d)\n%s\n" % (u, q, "\n".join(L)[:16000]))
            n += bool(ach)
    print("TOTAL sites", len(al), "com horarios", n)


if __name__ == "__main__":
    os.makedirs(SAIDA, exist_ok=True)
    socket.setdefaulttimeout(20)
    {"guias": guias, "xml": xml, "sites": sites}[sys.argv[1]]()
