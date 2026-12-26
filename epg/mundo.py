# Guia dos canais internacionais que as fontes comuns nao cobrem (lista em epg/mundo.json).
# Uso: python3 epg/mundo.py guias|xml|sites|junta pasta_de_saida
#  guias: coletor aberto iptv-org/epg (pasta ./iptvepg); xml: guias prontos por pais; sites: paginas oficiais de epg/mundo_sites.txt
import gzip, html, json, os, re, socket, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from gerar_epg import baixar, chaves, AGORA

ALVOS = json.load(open(AQUI + "/mundo.json", encoding="utf-8"))
SAIDA = os.path.abspath(sys.argv[2])
# canais brasileiros da lista: nome -> codigo no guia
DALISTA = {m[2].strip(): m[1] for m in re.finditer(r'(?m)^#EXTINF[^\n]*?tvg-id="([^"]*)"[^\n]*",([^\n]*)$', open(AQUI + "/../canais.m3u8", encoding="utf-8").read())}


porid = {x["id"]: x["nome"] for x in ALVOS}
# casamentos conferidos a mao que estavam errados
ERRADOS = {("France 24 English - França", "tv.sfr.fr"), ("France 24 Arabic - França", "tv.sfr.fr"), ("Telesur English - Venezuela", "reportv.com.ar"),
           ("EWTN Canada - Canadá", "tv2go.t-2.net"), ("N1 Hrvatska - Croácia", "epg.telemach.ba"), ("Canale 10 - Itália", "mediasetinfinity.mediaset.it"),
           ("Kanal D Drama - Turquia", "ipko.tv"), ("NatureTime - Nova Zelândia", "plex.tv"), ("Rodja TV - Indonésia", "maxstream.tv"),
           ("AfroLandTV - EUA", "plex.tv"), ("ABC Me - Austrália", "xml"), ("CGTN - França", "startimestv.com")}


def simples(g):
    """{inicio: (fim, campos)} -> [[inicio, fim, titulo, episodio]]"""
    r = []
    for a, (z, c) in sorted(g.items()):
        d = dict(c)
        r.append([int(a.timestamp()), int(z.timestamp()), html.unescape(d["title"]), html.unescape(d.get("sub-title", ""))])
    return r


def presta(g):
    g = {a: v for a, v in g.items() if v[0] - a <= timedelta(hours=10)}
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
                if (porid[i], s) not in ERRADOS:
                    achados.setdefault(i, []).append((k, s, simples(progs[i])))
    # a mesma grade em varios canais de nomes diferentes e engano da fonte
    grupos = {}
    for i, v in achados.items():
        for _, s, g in v:
            grupos.setdefault((s, json.dumps([x[0::2] for x in g[-8:]])), set()).add(i)
    for i in list(achados):
        bons = []
        for k, s, g in sorted(achados[i], key=lambda x: x[0]):
            q = grupos[s, json.dumps([x[0::2] for x in g[-8:]])]
            comum = set.intersection(*(set(re.findall(r"\w{3,}", porid[x].rsplit(" - ", 1)[0].lower())) for x in q))
            if len(q) < 3 or comum:
                bons.append((s, g))
        if bons:
            achados[i] = bons[0]
        else:
            del achados[i]
    grava("guias", achados)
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
                        if i not in r and (porid[i], "xml") not in ERRADOS:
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


DIAS = "monday tuesday wednesday thursday friday saturday sunday".split()


def navegador(L):
    """abre num navegador as paginas que so montam a grade com javascript -> {canal: linhas}"""
    r = {}
    if not L:
        return r
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for nome, url, _, fuso in (c[:4] for c in L):
            for vez in range(2):
                c = b.new_context(locale="pt-BR", timezone_id=fuso, ignore_https_errors=True, viewport={"width": 1400, "height": 3000},
                                  user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36")
                try:
                    pg = c.new_page()
                    pg.goto(url, timeout=30000, wait_until="domcontentloaded")
                    t = ""
                    for espera in range(8):
                        pg.wait_for_timeout(2500)
                        t = pg.evaluate("document.body.innerText")
                        if espera and len(re.findall(r"\b\d?\d[:.h]\d\d\b", t)) >= 8:
                            break
                    print("tela", nome, len(t), len(re.findall(r"\b\d?\d[:.h]\d\d\b", t)), flush=True)
                    r[nome] = [x for x in (re.sub(r"\s+", " ", l).strip() for l in t.split("\n")) if x]
                    break
                except Exception as e:
                    print("navegador", nome, type(e).__name__, flush=True)
                finally:
                    c.close()
        b.close()
    return r


def sites():
    from leitor import grade_modo
    from sites_epg import fixa
    ids = dict(DALISTA, **{x["nome"]: x["id"] for x in ALVOS})
    L = [l.strip().split("|") for l in open(AQUI + "/mundo_sites.txt", encoding="utf-8") if "|" in l and l[0] != "#"]

    telas = navegador([c for c in L if c[2].startswith("js+")])

    def um(c):
        nome, url, modo, fuso = c[:4]
        tz = ZoneInfo(fuso)
        hoje = AGORA.astimezone(tz).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
        try:
            if modo == "copia":
                g = fixa(open(AQUI + "/" + url, encoding="utf-8").read())(None)
            else:
                dow = DIAS[hoje.weekday()]
                L = telas.get(nome) if modo.startswith("js+") else linhas(pega(url.format(Y=hoje.year, m="%02d" % hoje.month, d="%02d" % hoje.day, y="%02d" % (hoje.year % 100), dia=dow, dow=dow[:3]))[1])
                if not L:
                    raise ValueError("pagina nao abriu")
                modo = modo.replace("js+", "")
                if len(c) > 4:
                    fora, so = c[4].replace("¦", "|"), []
                    for l in L:
                        if not re.search(fora.lstrip("&"), l):
                            so.append(l)
                        elif fora[0] == "&" and so and re.match(r"^\d\d:\d\d$", so[-1]):
                            so.pop()  # o horario do item descartado sai junto
                    L = so
                g = grade_modo(L, modo.replace(",", "|"), hoje.weekday())
                # paginas com muita coisa depois da grade: tenta so o comeco
                for corte in (16000, 12000, 9000, 5000):
                    g = g or grade_modo("\n".join(L)[:corte].split("\n"), modo.replace(",", "|"), hoje.weekday())
        except Exception as e:
            return nome, [], "%s %s" % (type(e).__name__, str(e)[:60])
        P = []
        for n in range(-1, 4):
            d = hoje + timedelta(days=n)
            for a, z, t in (g.get("hoje") if n == 0 else None) or g.get(d.weekday()) or []:
                t = html.unescape(t).strip(" ·–—-|•*\t")
                # tira horarios e classificacao grudados no titulo
                t = re.sub(r"\s*(\(?\d{1,2}\+\)?|[–-]\s*\d{1,2}[:.]\d\d(:\d\d)?)$", "", t).strip()
                t = re.sub(r"^WIB\s+", "", t)
                if len(t) > 1 and re.search(r"[^\W\d_]", t):
                    P.append((d + timedelta(minutes=a), None if z is None else d + timedelta(minutes=z), t))
        P.sort(key=lambda x: x[0])
        r = []
        for i, (a, z, t) in enumerate(P):
            prox = next((x[0] for x in P[i + 1:] if x[0] > a), None)
            if z is not None and z <= a:
                z += timedelta(days=1)
            if z is None or z - a > timedelta(hours=9) or (prox and prox - z <= timedelta(minutes=5)):
                z = min(x for x in (prox, a + timedelta(hours=4)) if x)
            if r and r[-1][2] == t and 0 <= int(a.replace(tzinfo=tz).timestamp()) - r[-1][1] <= 600:
                r[-1][1] = max(r[-1][1], int(z.replace(tzinfo=tz).timestamp()))
                continue
            if z > a and (not r or r[-1][0] != int(a.replace(tzinfo=tz).timestamp())):
                r.append([int(a.replace(tzinfo=tz).timestamp()), int(z.replace(tzinfo=tz).timestamp()), t, ""])
        return nome, r, "%s dias" % len(g)

    achados = {}
    with ThreadPoolExecutor(10) as ex:
        for nome, r, nota in ex.map(um, L):
            ok = nome in ids and len({x[2] for x in r}) >= 3 and any(x[1] > AGORA.timestamp() for x in r)
            print("site", nome, len(r), nota, "" if ok else "SEM GRADE", flush=True)
            if ok:
                achados[ids[nome]] = ("site", r)
    achados.update(ewtn())
    grava("sites", achados)
    print("TOTAL sites", len(achados), "de", len(L))


def ewtn():
    """EWTN: a pagina oficial traz a semana inteira, com o horario exato de cada programa."""
    r = {}
    for nome, reg in (("EWTN Latinoamérica - EUA", "es-latam"), ("EWTN África - EUA", "africa-asia"), ("EWTN Ásia-Pacífico - EUA", "asia-pacific"),
                      ("EWTN Adoração - EUA", "adoration"), ("EWTN Ukraine - Ucrânia", "ukraine")):
        g = {}
        for n in (0, 7):
            try:
                h = pega("https://www.ewtn.com/tv/schedule/%s/%s" % (reg, (AGORA + timedelta(days=n)).strftime("%Y-%m-%d")))[1]
            except Exception as e:
                print("ewtn", reg, type(e).__name__, e)
                continue
            for b in h.split('class="schedule__entry')[1:]:
                m = re.search(r'data-datetime="([^"]+)"\s+data-endtime="([^"]+)"', b)
                t, s = (re.search(r'class="schedule__%s"[^>]*>(.*?)</' % c, b, re.S) for c in ("title", "sub-title"))
                if m and t:
                    a, z = (int(datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()) for x in m.groups())
                    t, s = (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x[1]))).strip() if x else "" for x in (t, s))
                    if t and a < z and z > AGORA.timestamp() - 21600:
                        g[a] = [a, z, t, s]
        print("ewtn", reg, len(g))
        if nome in DALISTA and len(g) > 3:
            r[DALISTA[nome]] = ("site", [g[a] for a in sorted(g)])
    return r


def junta():
    """Une tudo em grade.json.gz; quem falhou agora continua com o que ainda vale da ultima vez."""
    try:
        velha = json.loads(gzip.decompress(urllib.request.urlopen("https://raw.githubusercontent.com/hermens16/guia/mundo/grade.json.gz", timeout=30).read()))
    except Exception:
        velha = {}
    fim = {}
    for n in ("sites", "guias", "xml"):
        try:
            for i, (_, g) in json.load(open(SAIDA + "/" + n + ".json", encoding="utf-8")).items():
                fim.setdefault(i, [x for x in g if x[1] - x[0] <= 36000 and x[1] > AGORA.timestamp() - 21600])
        except OSError:
            print("faltou", n)
    novas = len(fim)
    vale = {x["id"] for x in ALVOS} | set(DALISTA.values())
    for i, g in velha.items():
        g = [x for x in g if x[1] > AGORA.timestamp()]
        if i not in fim and i in vale and len(g) >= 3:
            fim[i] = g
    with gzip.open(SAIDA + "/grade.json.gz", "wt", encoding="utf-8") as f:
        json.dump(fim, f, ensure_ascii=False)
    print("TOTAL", len(fim), "canais;", novas, "lidos agora")


if __name__ == "__main__":
    os.makedirs(SAIDA, exist_ok=True)
    socket.setdefaulttimeout(20)
    {"guias": guias, "xml": xml, "sites": sites, "junta": junta}[sys.argv[1]]()
