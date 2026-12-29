# Evita que um canal com grade real caia no aviso fixo. Usado por gerar_epg.py.
#  plex(): grade oficial do Plex, 3 dias a frente
#  ciclo(): canais do catalogo LG que repetem a programacao em ciclo exato (medido no historico dos ultimos 21 dias)
#  tapa(): usa uma grade reserva so nos buracos
import gzip, html, json, os, re, subprocess, tempfile, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

UTC = timezone.utc
REPO = "https://github.com/BuddyChewChew/lg-playlist-generator"
ARQ = "LG_Channels_EPG_output/LG_Channels_%s.xml"
PAIS = dict(L="BR", K="KR", I="IN", J="JP", S="SG", G="GB", U="US", N="AU", D="MX")


def plex(chaves, agora):
    """{codigo: grade}"""
    def um(k):
        g = {}
        for d in range(-1, 4):
            r = urllib.request.Request("https://epg.provider.plex.tv/grid?channelGridKey=%s&date=%s" % (k, (agora + timedelta(days=d)).strftime("%Y-%m-%d")),
                                       headers={"x-plex-provider-version": "7.2", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
            for vez in (1, 2, 3):
                try:
                    j = json.loads(urllib.request.urlopen(r, timeout=25).read())
                    break
                except Exception as e:
                    j = {}
                    if vez == 3:
                        print("plex", k, d, type(e).__name__, e)
            for i in j.get("MediaContainer", {}).get("Metadata") or []:
                tit = i.get("grandparentTitle") or i.get("title")
                if not tit:
                    continue
                c = [("title", tit)]
                if i.get("grandparentTitle") and i.get("title") != tit:
                    c.append(("sub-title", i["title"]))
                if i.get("summary"):
                    c.append(("desc", i["summary"][:300]))
                for m in i.get("Media") or []:
                    if m.get("beginsAt") and m.get("endsAt"):
                        a, z = (datetime.fromtimestamp(m[x], UTC) for x in ("beginsAt", "endsAt"))
                        g[a] = (max(z, g[a][0]) if a in g else z, c)
        # o mesmo programa vem partido nos intervalos: junta os pedacos
        r = {}
        for a in sorted(g):
            z, c = g[a]
            u = max(r) if r else None
            if u and r[u][1] == c and a <= r[u][0] + timedelta(minutes=1):
                r[u] = (max(z, r[u][0]), c)
            elif z > agora - timedelta(hours=6):
                r[a] = (z, c)
        return r
    with ThreadPoolExecutor(4) as ex:
        return dict(zip(chaves, ex.map(um, chaves)))


def tapa(g, reserva, agora, fim=None):
    """Poe em g os programas da reserva que caem em buracos de 5 minutos ou mais. Devolve quantos entraram."""
    n, fim = 0, fim or agora + timedelta(days=4)
    ocup = sorted((a, v[0]) for a, v in g.items())
    for a in sorted(reserva):
        z, c = reserva[a]
        if z <= agora or a >= fim:
            continue
        ini = a
        for x, y in ocup:
            if x <= ini < y:
                ini = y
            elif ini < x < z:
                z = x
                break
        if z - ini >= timedelta(minutes=5) and ini not in g:
            g[ini] = (z, c)
            ocup = sorted(ocup + [(ini, z)])
            n += 1
    return n


def semente(ids):
    """Primeira vez: reconstroi o historico pelas versoes antigas dos arquivos da LG."""
    h = {}
    with tempfile.TemporaryDirectory() as p:
        git = lambda *a: subprocess.run(["git", "-C", p, *a], capture_output=True, timeout=420).stdout
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "300", REPO, p], timeout=200, capture_output=True)
        for k in sorted({i[0] for i in ids}):
            for c in reversed(git("log", "--since=21 days ago", "--format=%H", "--", ARQ % PAIS[k]).decode().split()):
                soma(h, k, git("show", c + ":" + ARQ % PAIS[k]).decode("utf-8", "ignore"), ids)
    return h


def soma(h, k, xml, ids):
    d = lambda s: int(datetime.strptime(s[:14], "%Y%m%d%H%M%S").replace(tzinfo=UTC).timestamp())
    for m in re.finditer(r"<programme ([^>]*)>(.*?)</programme>", xml, re.S):
        at = dict(re.findall(r'(\w+)="([^"]*)"', m[1]))
        i = k + ":" + html.unescape(at.get("channel", ""))
        t, s = (re.search(r"<%s[^>]*>([^<]*)" % x, m[2]) for x in ("title", "sub-title"))
        if i in ids and t:
            h.setdefault(i, {})[d(at["start"])] = [d(at["stop"]), html.unescape(t[1]), html.unescape(s[1]) if s else ""]


def historico(ids, dados, agora, saida):
    """{ 'L:codigo': {inicio: [fim, titulo, episodio]} }"""
    try:
        h = json.loads(gzip.decompress(urllib.request.urlopen("https://raw.githubusercontent.com/hermens16/guia/epg/historico.json.gz", timeout=30).read()))
        h = {i: {int(a): v for a, v in g.items()} for i, g in h.items() if i in ids}
    except Exception as e:
        print("historico: comecando do zero", type(e).__name__)
        h = semente(ids)
    for i in ids:
        for a, (z, c) in dados.get(i[0], {}).get(i[2:], {}).items():
            c = dict(c)
            h.setdefault(i, {})[int(a.timestamp())] = [int(z.timestamp()), c["title"], c.get("sub-title", "")]
    corte = agora.timestamp() - 21 * 86400
    h = {i: {a: v for a, v in sorted(g.items()) if v[0] > corte} for i, g in h.items()}
    with gzip.open(saida, "wt", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False)
    return h


def periodo(g):
    """(horas do ciclo, episodio tambem repete?) ou None. Exige 60 h comparadas com 97% iguais."""
    P, T, nomes = 600, {}, {}
    for a, (z, t, s) in g.items():
        v = (nomes.setdefault(t, len(nomes)), nomes.setdefault((t, s), len(nomes)))
        for x in range(-(-a // P), -(-z // P)):
            T[x] = v
    if len(T) < 400 or Counter(t for t, _ in T.values()).most_common(1)[0][1] > .9 * len(T):
        return None  # pouco historico, ou canal de um titulo so (outro tratamento)
    X = sorted(T)
    amostra = X[::max(1, len(X) // 150)]
    for h in range(12, 24 * 14 + 1):
        d = h * 6
        q = [T[x][0] == T[x - d][0] for x in amostra if x - d in T]
        if len(q) >= 20 and sum(q) < .85 * len(q):
            continue
        p = [(x, T[x], T[x - d]) for x in X if x - d in T]
        novo = [a[0] == b[0] for x, a, b in p if x > X[-1] - 576]
        if len(p) >= 360 and len(novo) >= 60 and sum(novo) >= .97 * len(novo) and sum(a[0] == b[0] for _, a, b in p) >= .97 * len(p):
            return h, sum(a[1] == b[1] for _, a, b in p) >= .97 * len(p)
    return None


def ciclo(g, agora, horas=72):
    """grade prevista para as proximas horas, ou {}"""
    per = periodo(g)
    r = {}
    if per:
        for v in range(1, 60):
            passo = v * per[0] * 3600
            if min(g) + passo > agora.timestamp() + horas * 3600:
                break
            p = {}
            for a, (z, t, s) in g.items():
                if z + passo > agora.timestamp() and a + passo < agora.timestamp() + horas * 3600:
                    p[datetime.fromtimestamp(a + passo, UTC)] = (datetime.fromtimestamp(z + passo, UTC), [("title", t)] + ([("sub-title", s)] if s and per[1] else []))
            tapa(r, p, agora)
    return r


def unico(g):
    """titulo do canal que so passa um programa, ou None"""
    if len(g) < 6:
        return None
    c = Counter()
    for a, (z, x) in g.items():
        if ("ok", "1") in x:  # do guia anterior: o titulo ja vem sem o nome do canal
            continue
        c[re.sub(r"\s*[-–:|]?\s*\b(T\d+[ :]*)?(E|(?i:ep\.?|episode|episódio|capítulo)) ?\d+\b.*$", "", dict(x)["title"])] += (z - a).total_seconds()
    t, n = c.most_common(1)[0] if c else ("", 0)
    return t if t and n >= .9 * sum(c.values()) and not t.startswith("Programação ") else None
