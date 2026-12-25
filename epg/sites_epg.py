# Grades lidas direto dos sites oficiais das emissoras (usado por gerar_epg.py).
# Cada site tem seu leitor; se um falhar, vale a ultima grade guardada em grades.json (por dia da semana).
import html, json, os, re, unicodedata, urllib.request
from datetime import datetime, timedelta, timezone

BR = timezone(timedelta(hours=-3))
DIAS = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
HORA = re.compile(r"^(\d{1,2})\s?[:hH]\s?(\d{2})?\s?h?$")
AGORA = re.compile(r"^(agora )?no ar( agora)?$", re.I)
FAIXA = re.compile(r"^(\d{1,2})[:hH](\d{2})?\s*(?:-|–|às|as|)\s*(\d{1,2})[:hH](\d{2})?$")


def pega(url):
    r = urllib.request.Request(url, headers={"Accept-Language": "pt-BR,pt;q=0.9", "User-Agent":
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"})
    with urllib.request.urlopen(r, timeout=25) as f:
        return f.read(4_000_000).decode(f.headers.get_content_charset() or "utf-8", "replace")


def linhas(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>|<!--.*?-->", " ", h)
    h = re.sub(r"(?i)<(br|/p|/div|/li|/tr|/h\d|/td|/th|/span|/a)[^>]*>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in t.split("\n")) if x and x != "-->" and not AGORA.match(x)]


def sem(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()


def dia(s):
    """'Segunda-feira' -> 0; None se a linha nao for so o nome de um dia."""
    s = re.sub(r"[- ]?feira", "", sem(s)).strip(" :")
    return DIAS.index(s) if s in DIAS else None


def minutos(l):
    m = HORA.match(l)
    return int(m[1]) * 60 + int(m[2] or 0) if m and int(m[1]) < 25 else None


def horarios(L):
    """Junta 'HH:MM' / 'HH:MM - HH:MM' / 'HH:MM','HH:MM' com o titulo que vem depois. Devolve [(ini, fim, titulo, indice)]."""
    r, i = [], 0
    while i < len(L):
        f = FAIXA.match(L[i])
        ini = int(f[1]) * 60 + int(f[2] or 0) if f else minutos(L[i])
        fim = int(f[3]) * 60 + int(f[4] or 0) if f else None
        if ini is None:
            i += 1
            continue
        k, i = i, i + 1
        while i < len(L) and L[i] in ("–", "-"):
            i += 1
        if fim is None and i < len(L) and minutos(L[i]) is not None:
            fim, i = minutos(L[i]), i + 1
        if i < len(L) and minutos(L[i]) is None and not FAIXA.match(L[i]) and dia(L[i]) is None:
            r.append((ini, fim, L[i], k))
    return r


def semana(L, primeiro, a=None, z=None):
    """Grade em sequencia de dias: quando o horario volta para tras, comeca o dia seguinte. Devolve {dia: [...]}."""
    a = next((i for i, l in enumerate(L) if a and re.search(a, l)), 0)
    z = next((i for i in range(a, len(L)) if z and re.search(z, L[i])), len(L))
    d, ant, n, r = primeiro, -1, 0, {}
    for ini, fim, t, _ in horarios(L[a:z]):
        if ini < ant:
            d, n = (d + 1) % 7, n + 1
            if n > 6:
                break
        ant = ini
        r.setdefault(d, []).append([ini, fim, t])
    return r


def com_dias(L, a=None):
    """Grade com o nome do dia (ou varios dias) antes dos horarios."""
    r, atual, x = {}, [], []
    ini = next((i for i, l in enumerate(L) if a and re.search(a, l)), 0)
    for l in L[ini:] + ["Domingo"]:
        g = re.sub(r"^[^\w]+", "", sem(l)).split(", ")
        ds = [[y[:3] for y in DIAS].index(q) for q in g] if len(g) > 1 and all(q in [y[:3] for y in DIAS] for q in g) else [dia(l)] if dia(l) is not None else None
        if ds:
            for d in atual:
                h = [[p, f, t] for p, f, t, _ in horarios(x)]
                if h:
                    r[d] = h
            atual, x = ds, []
        else:
            x += re.sub(r"^(\d\d:\d\d)(?=\D)", r"\1\n", l).split("\n")
    return r


# ---- leitores: devolvem {dia da semana: [[inicio, fim, titulo]]} ou {"2026-12-25": [...]} ----
def gazeta(_):
    return semana(linhas(pega("https://www.tvgazeta.com.br/grade/")), 0, r"^Dom$")


def tbc(_):
    r, d = {}, None
    for l in linhas(pega("https://goias.gov.br/abc/grade-de-programacao-tbc/")):
        m = re.search(r"(\d\d)/(\d\d)/(\d{4})", l)
        if m:
            d = "%s-%s-%s" % (m[3], m[2], m[1])
        m = re.match(r"(\d\d)h(\d\d)\s*[–-]\s*(.+)", l)
        if m and d:
            h = int(m[1]) * 60 + int(m[2])
            v = r.setdefault(d, [])
            if v and h < v[-1][0]:
                d = (datetime.strptime(d, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
                v = r.setdefault(d, [])
            v.append([h, None, re.sub(r"\s*[–-]\s*(ao vivo|reprise)$", "", m[3], flags=re.I)])
    return {k: sorted(v, key=lambda x: x[0]) for k, v in r.items()}


def beltrao(hoje):
    L = linhas(pega("https://www.tvbeltrao.com.br/programacao"))
    i = next(i for i, l in enumerate(L) if re.search(r"^\w+ \d\d/\d\d$", l))
    m = re.search(r"(\d\d)/(\d\d)", L[i])
    d = min((hoje.replace(day=1) + timedelta(days=31 * k) for k in (-1, 0, 1)), key=lambda x: abs((x.month - int(m[2])) % 12))
    d = d.replace(day=int(m[1]))
    r = {}
    for k, (_, v) in enumerate(semana(L, 0, r"^\w+ \d\d/\d\d$").items()):
        r[(d + timedelta(days=k)).strftime("%Y-%m-%d")] = v
    return r


def xsports(hoje):
    r, d, L = {}, None, linhas(pega("https://xsports.com.br"))
    for i, l in enumerate(L):
        m = re.match(r"^[A-Za-zçáÇÁ]+ - (\d\d)/(\d\d)$", l)
        if m:
            d = "%d-%s-%s" % (hoje.year + (int(m[2]) < hoje.month - 6) - (int(m[2]) > hoje.month + 6), m[2], m[1])
            r.setdefault(d, [])
        elif d and minutos(l) is not None and re.match(r"\d\d:\d\d$", l) and i + 1 < len(L) and minutos(L[i + 1]) is None:
            v = L[i + 2] if i + 2 < len(L) and minutos(L[i + 2]) is None and not re.match(r"^[^\d]+ - \d\d/\d\d$|in[ée]dito|ao vivo", L[i + 2], re.I) and len(L[i + 2]) < 90 else ""
            if len(r[d]) < 40 and (not r[d] or r[d][-1][0] <= minutos(l)):
                r[d].append([minutos(l), None, L[i + 1] + (": " + v if v else "")])
    return r


def a12(caminho):
    def f(hoje):
        r = {}
        for k in range(5):
            d = (hoje + timedelta(days=k)).strftime("%Y-%m-%d")
            L = linhas(pega("https://a12.com/%s/programacao/?data=%s" % (caminho, d)))
            v = []
            for i, l in enumerate(L):
                m = re.match(r"^(\d\d):(\d\d) (\d\d):(\d\d)$", l)
                if m and i + 1 < len(L):
                    v.append([int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4]), L[i + 1]])
            if v:
                r[d] = v
        return r
    return f


def imaculada(hoje):
    L = linhas(pega("https://www.miliciadaimaculada.org.br/tv-imaculada/programas/programacao"))
    L = [l for l in L if l != "Agora"]
    m = next(re.match(r"(\d+) de (\w+)", l) for l in L if re.match(r"\d+ de \w+$", l))
    if int(m[1]) != hoje.day:
        return {}
    return {hoje.strftime("%Y-%m-%d"): [x[:3] for x in horarios(L)]}


def anjo(hoje):
    r = {}
    for k in range(3):
        d = (hoje + timedelta(days=k)).strftime("%Y-%m-%d")
        for x in json.loads(pega("https://streaming.terceiroanjo.com/schedule/date/" + d)).get("data", []):
            if x["duration_seconds"] >= 420:
                a, z = x["scheduled_at_local"][11:16], x["end_time_local"][11:16]
                t = re.sub(r"(?i)[-_ ]*(tv-)?cinegy|\.(mp4|mov|mxf)$", "", x["name"]).strip(" -_")
                r.setdefault(d, []).append([int(a[:2]) * 60 + int(a[3:]), int(z[:2]) * 60 + int(z[3:]), t])
    return r


def goat(hoje):
    r, L = {}, linhas(pega("https://canalgoat.com.br"))
    for i, l in enumerate(L):
        m = re.search(r"· (\d\d)/(\d\d) (\d\d):(\d\d)$", l)
        if m and i:
            d = "%d-%s-%s" % (hoje.year + (int(m[2]) < hoje.month - 6), m[2], m[1])
            p = int(m[3]) * 60 + int(m[4])
            r.setdefault(d, []).append([p, (p + 120) % 1440, L[i - 1].split(" | ")[0]])
    return {d: sorted(v) for d, v in r.items()}


def reisen(_):
    v = semana(linhas(pega("https://reisenclubetv.com.br")), 0, r"^PROGRAMA$")[0]
    return {d: v for d in range(7)}


def bandnews(_):
    v = []
    for l in linhas(pega("https://www.band.com.br/nacional/brasil/programacao")):
        m = re.match(r"^(\d{1,2})h(\d\d) às (\d{1,2})h(\d\d) [–-] (.+?)(?:, com .*|, direto .*)?$", l)
        if m:
            v.append([int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4]), m[5]])
    v = [x for i, x in enumerate(v) if i == 0 or all(x[0] > y[0] for y in v[:i])]
    return {d: v for d in range(5)}


def jsid(_):
    r, L = {}, linhas(pega("https://tvjsid.com.br/grade-de-programacao/"))
    for i in range(len(L) - 2):
        if minutos(L[i + 1]) is not None and dia(L[i + 2]) is not None and minutos(L[i]) is None and dia(L[i]) is None:
            r.setdefault(dia(L[i + 2]), []).append([minutos(L[i + 1]), None, L[i]])
    return {d: sorted(v, key=lambda x: x[0]) for d, v in r.items()}


def astral(_):
    r, L, D = {}, linhas(pega("https://www.astraltv.com.br/programas")), [y[:3] for y in DIAS]
    for i, l in enumerate(L):
        m = re.match(r"^((?:Seg|Ter|Qua|Qui|Sex|S[aá]b|Dom)\w*)(?: (e|a|à) (\w+))? \| (\d\d?)h(\d\d)?\b", l)
        if m and i:
            a = D.index(sem(m[1])[:3])
            z = D.index(sem(m[3])[:3]) if m[3] else a
            for d in range(a, z + 1) if m[2] in ("a", "à") else {a, z}:
                r.setdefault(d, []).append([int(m[4]) * 60 + int(m[5] or 0), None, L[i - 1]])
    return {d: sorted(v, key=lambda x: x[0]) for d, v in r.items()}


def boqueirao(_):
    return semana(linhas(pega("https://tvboqueirao.com.br/programacao")), 0, r"^Apresentador$")


def racer(_):
    """O site guarda a semana toda em JSON dentro da pagina."""
    h, r = pega("https://racerbrasil.com/programacao").replace('\\"', '"'), {}
    for d, a, z, t, e in re.findall(r'"date":"([\d-]{10})","start":"(\d\d:\d\d)","end":"(\d\d:\d\d)","series":"([^"]*)","event":"([^"]*)"', h):
        x = [minutos(a), minutos(z), t.strip() + (" - " + e.strip() if e.strip() else "")]
        if x not in r.setdefault(d, []):
            r[d].append(x)
    return r


def impacto(_):
    j = json.loads(pega("https://redeimpactogospel.com/programacao/hoje.json"))
    m = lambda s: (datetime.fromtimestamp(s, BR).hour * 60 + datetime.fromtimestamp(s, BR).minute)
    return {j["data"]: [[m(i["ini"]), m(i["fim"]), i["titulo"]] for i in j["itens"]]}


def xtreme(_):
    r, d = {}, None
    L = linhas(pega("https://xtremetv.com.br/programacao"))
    cortes = [(i, dia(m[1])) for i, l in enumerate(L) for m in [re.search(r"Programação de (\S+)$", l)] if m and dia(m[1]) is not None]
    for (i, d), (j, _x) in zip(cortes, cortes[1:] + [(len(L), None)]):
        r[d] = [[a, z, t] for a, z, t, _y in horarios(L[i:j])]
    return r


def vrt(_):
    L, r, d = linhas(pega("https://vrtchannel.tv.br/")), {}, None
    for i, l in enumerate(L):
        d = dia(l) if dia(l) is not None else d
        m = re.match(r"^Hr: (\d\d:\d\d) - (\d\d:\d\d)$", l)
        if m and d is not None and i:
            a, z = minutos(m[1]), minutos(m[2])
            r.setdefault(d, []).append([a, z if z > a else None, L[i - 1].replace("DoBala", "Do Bala")])
    return r


def conectv(_):
    t = " ".join(linhas(pega("https://conectv.tv/pg/programacao.html")))
    t = t[t.index("Horário"):] if "Horário" in t else t
    p = re.split(r"\b(DOMINGO|SEGUNDA-FEIRA|TERÇA-FEIRA|QUARTA-FEIRA|QUINTA-FEIRA|SEXTA-FEIRA|SÁBADO)\b", t.split("Obs:")[0])
    r = {}
    for d, x in zip(p[1::2], p[2::2]):
        for a, b, n in re.findall(r"(\d{1,2})[hH](\d{0,2}) ?Br ?/ ?[\d,hH]+ ?(?:Pt)? ?- ?(.*?)(?= \d{1,2}[hH]\d{0,2} ?Br|$)", x):
            r.setdefault(dia(d), []).append([int(a) * 60 + int(b or 0), None, n.strip()])
    return r


def catve(_):
    """catve.com recusa robos: grade copiada pelo navegador para epg/catve.txt."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "catve.txt"), encoding="utf-8") as f:
        return fixa(f.read())(_)


def bonito(t):
    """TITULO EM MAIUSCULAS vira Titulo com iniciais maiusculas."""
    t = re.sub(r"\s+", " ", re.sub(r"-?\d{3,4}×\d{3,4}$", "", t).replace("CARLOS-MAGNO", "CARLOS MAGNO")).strip()
    if re.search(r"[a-zà-ÿ]{2}", re.sub(r"\(.*?\)", "", t)) or len(re.findall(r"[^\W\d_]", t)) < 5:
        return t
    x = " ".join(w if w in SIGLAS or re.search(r"\d", w) else w[:1] + w[1:].lower() if w[:1].isalpha() else w[:2] + w[2:].lower() for w in t.split(" "))
    x = x.replace("Conectv", "ConecTV")
    x = re.sub(r"(?<=[^:.!?–-] )(Da|De|Do|Das|Dos|E|Em|No|Na|Nos|Nas|Com|Para|Pra|Por|Pelo|Pela|Ao|A|O|Que)(?= )", lambda m: m[1].lower(), x)
    return re.sub(r"(?<=\w-)([a-zà-ÿ])(?=\w{3})", lambda m: m[1].upper(), x)


SIGLAS = {"TV", "TVA", "VRT", "RJ", "SP", "FM", "ISN", "ISTV", "CBTV", "PJ", "PI", "SBT", "CNN", "PH", "3A", "BWF", "MASH", "G", "X", "II", "IV", "III", "WW", "RB", "SAT", "USP", "ACIT", "JP", "AD", "VT", "DVD", "UFC", "MMA", "NBA", "RSN", "AG", "CJ", "BR", "EUA"}


def simples(url, primeiro, a=None, z=None):
    return lambda _: semana(linhas(pega(url)), primeiro, a, z)


def dias(url, a=None):
    return lambda _: com_dias(linhas(pega(url)), a)


def fixa(txt):
    """Grade transcrita a mao. Linhas 'dias hora[-fim] titulo'; dias: 0=segunda ... 6=domingo."""
    r = {}
    for l in txt.strip().splitlines():
        ds, h, t = l.strip().split(" ", 2)
        for d in ds:
            ini, fim = ([int(x[:2]) * 60 + int(x[3:]) for x in h.split("-")] + [None])[:2]
            r.setdefault(int(d), []).append([ini, fim, t])
    return lambda _: {d: sorted(v, key=lambda x: x[0]) for d, v in r.items()}



def soul(n):
    """grade do dia no guia da Soul TV (www.soultv.com.br/guide), que traz varias emissoras"""
    def f(hoje):
        if datetime.now(BR).hour >= 21:
            raise ValueError("perto da virada do dia")
        if not SOUL:
            for b in re.split(r'href="/channel/(?=\d+")', pega("https://www.soultv.com.br/guide"))[1:]:
                g = re.findall(r'(?s)item-slider-schedule__name[^>]*>(.*?)</h4>.*?(\d\d):(\d\d):\d\d - (\d\d):(\d\d):(\d\d)', b)
                if g:
                    SOUL[int(re.match(r"\d+", b)[0])] = [[int(a) * 60 + int(c), (int(d) * 60 + int(e) + (s == "59")) % 1440, re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()] for t, a, c, d, e, s in g]
        return {hoje.strftime("%Y-%m-%d"): SOUL[n]}
    return f


SOUL = {}
SITES = {
    "h-q-tal-channel": soul(110),
    "h-rede-mais-familia": soul(288),
    "h-tv-marchetti": soul(257),
    "h-tv-nova-nordeste-pe": soul(231),
    "h-adesso-tv-rs": soul(126),
    "h-tv-mais-pet": soul(284),
    "h-tv-grande-natal-rn": soul(61),
    "h-gazeta-sp": gazeta,
    "h-tv-brasil-central-go": tbc,
    "h-tv-beltrao-pr": beltrao,
    "h-xsports": xsports,
    "h-canal-goat": goat,
    "h-reisen-clube-tv-sc": reisen,
    "h-tv-imaculada": imaculada,
    "h-tv-terceiro-anjo": anjo,
    "h-santuario-de-aparecida": a12("santuario"),
    "h-aparecida-104-3-fm-sp": a12("radio"),
    "h-ag-tv-rs": simples("https://agtv.com.br/programacao", 6),
    "h-masper-tv-rs": simples("https://www.maspertv.com.br/programacao/", 0),
    "h-primer-tv-sc": simples("http://primertv.com.br/programacao.php", 0, r"^Programa$"),
    "h-tv-mais-brasil-sp": simples("https://tvmaisbrasil.com.br/programacao/", 0),
    "h-tv-sao-raimundo-pi": simples("https://www.radioetvsrn.com.br/timetable", 6, r"^Programa$"),
    "h-caravana-play": simples("https://www.caravanaplay.com.br/programacao", 0, r"^Programa$"),
    "h-rede-sdp-tv": simples("https://redesdptv.com/programacao", 6),
    "h-cidade-104-9-fm-jequie-ba": simples("https://www.cidadefmjequie.com.br/programacao", 0, r"^Programa$"),
    "h-tv-pantanal-ms": dias("https://www.tvpantanalms.com.br/programacao/"),
    "h-tvcom-maceio-al": dias("https://tvcommaceio.tv.br/programacao/"),
    "h-tv-j-sid-ba": jsid,
    "h-astral-tv-sp": astral,
    "h-bandnews-fm-sp": bandnews,
    "h-tv-boqueirao-ce": boqueirao,
    "65a6818c7bdc8d0008457b21": racer,
    "h-rede-impacto-gospel-tv": impacto,
    "h-xtreme-tv": xtreme,
    "h-vrt-channel-sp": vrt,
    "h-conectv-brasil-sp": conectv,
    "h-tv-marajoara-pa": simples("https://tvmarajoara.com.br/programacao/", 0, r"^Domingo$"),
    "h-tv-mega-brejo": simples("https://megabrejo.com.br/programacao", 6, r"quem está no comando"),
    "h-vv8-tv-sp": simples("https://vv8.tv.br/programacao", 6, r"^Sáb$"),
    "h-tv-ondas-play-rj": simples("https://tvondasplay.com.br/timetable", 6, r"^Apresentador$"),
    # transcritas dos sites em 25/12/2026
    "h-catve-pr": catve,
    "h-tv-aldeia-rj": fixa("0123456 06:00-23:00 Rádio 87,9 FM - Itaocara"),
    "h-cbtv-play": fixa("""
0123456 00:00 Madruga Films
0123456 11:00 Jornal do Boris
0123456 15:30 Ô Filmim Bom!
0123456 16:30 É Show!
0123456 17:30 CBTV Kids
0123456 17:57 Ave Maria
0123456 18:00 Conectividade
0123456 20:00 Área de Box
0123456 23:00 Provocando com Ernesto"""),
    "h-istv": fixa("""
0123456 00:00 Madrugada Cinéfilos
0123456 06:00 Hora Animada
01234 07:00 ISN News
5 08:00 A Super Máquina
6 08:00 Thunderbirds
0 08:30 Alf
1 08:30 A Noviça Voadora
2 08:30 O Besouro Verde
3 08:30 Zorro
4 08:30 MASH
024 09:00 MacGyver
36 09:00 O Incrível Hulk
15 09:00 Viagem ao Fundo do Mar
0 10:00 Esquadrão Classe A
15 10:00 Daniel Boone
2 10:00 O Homem de 6 Milhões de Dólares
3 10:00 Thunderbirds
4 10:00 Magnum PI
6 10:00 Miami Vice
01234 11:00 Batman
5 11:00 O Homem que Veio do Céu
6 11:00 Missão Impossível
01234 11:30 Super Vicky
01234 12:00 ISN na Comunidade
5 12:00 Lois e Clark
6 12:00 Casal 20
01234 13:00 Só no Forró
5 13:00 Mulher Maravilha
6 13:00 Perdidos no Espaço
01234 14:00 Cine Família
5 14:00 O Besouro Verde
6 14:00 Zorro
5 14:30 MASH
6 14:30 Super Boy
56 15:00 Cine ISTV Play
024 16:00 MacGyver
1 16:00 Viagem ao Fundo do Mar
3 16:00 O Incrível Hulk
01234 17:00 Hora Animada
0 18:00 Esquadrão Classe A
1 18:00 Daniel Boone
2 18:00 O Homem de 6 Milhões de Dólares
3 18:00 Thunderbirds
4 18:00 Magnum PI
5 18:00 A Noviça Voadora
6 18:00 Domingo com Cris Lopes
5 18:30 Alf
5 19:00 Chips
6 19:30 Jeannie É um Gênio
01234 20:00 Batman
5 20:00 Magnum PI
6 20:00 O Homem de 6 Milhões de Dólares
0 20:30 A Feiticeira
1 20:30 Os Monstros
2 20:30 Cybercop
3 20:30 Agente 86
4 20:30 Ultraman
0123456 21:00 Cine ISTV Play
0 23:00 Miami Vice
15 23:00 Ilha da Fantasia
2 23:00 A Super Máquina
36 23:00 Kolchak
4 23:00 Twin Peaks"""),
    "h-cnn-brasil-money": fixa("""
01234 06:55 Agro Money
01234 07:00 CNN Morning Call
01234 09:00 CNN Abertura de Mercado
01234 11:00 CNN Money News 1ª Edição
01234 12:25 CNN Infra News
01234 12:30 CNN Agro News
01234 13:00 CNN Money News 2ª Edição
01234 16:55 CNN Infra News
01234 17:00 CNN Fechamento de Mercado
01234 18:55 Agro Money
0 19:00 Valor de Marca
1 19:00 Alta Voltagem
2 19:15 É Negócio
2 19:45 Mapa da Mina
3 19:00 Capital Insights
3 19:45 Conexão Infra
4 19:00 Resenha do Dinheiro
4 19:45 Números Falam / Café com Investidor
01234 23:30 WW"""),
    "h-tv-horizonte-mg": fixa("""
0123456 00:00 Retransmissão da TV Cultura
245 07:00 Olhar Crítico
456 08:00 Papo de Sacristia
0123456 09:00 Missa da Piedade
01234 09:50 Quintal da Cultura
01234 11:00 Tribuna Livre
01234 13:00 Bola na Rede
01234 14:00 Jornal da Tarde
4 14:45 Enfim, Sim!
0123456 15:00 Missa da Piedade
01234 15:50 Falando de Vida
01234 17:00 Rede Notícia
0123456 18:00 Ângelus
0123456 18:05 Mãe Maria
0123456 18:15 Ao Redor da Mãe
01234 18:45 Placar Horizonte
4 19:30 Culturama
012345 20:50 Jornal da Cultura
01234 22:00 Metrópolis
0123456 23:00 Retransmissão da TV Cultura"""),
    "h-cancao-nova-89-1-fm-sp": fixa("""
0123456 01:00 Mensagens e Canções
01234 02:00 Nossa Missão É Evangelizar
0123456 03:00 Hora da Misericórdia
01234 08:00 Sorrindo pra Vida
01234 09:30 Clube do Ouvinte
01234 11:00 O Amor Vencerá
0124 13:00 Conexão Canção Nova
6 13:00 Clássicos Canção Nova
6 14:00 Papo Descolado
01234 15:00 Hora da Misericórdia
0124 16:30 Tarde Especial
3 17:30 Canção Nova e Você
0134 20:00 Panorama Musical
5 20:00 Clássicos Canção Nova
6 21:00 Clássicos Canção Nova
13 22:00 Dai-nos a Bênção"""),
    "h-itapoan-97-5-fm-salvador-ba": fixa("""
01234 16:00 Para Tudo Itapoan FM
01234 18:00 BNews Agora 2ª Edição
01234 19:00 A Voz do Brasil
01234 20:00 Arena Futebol Itapoan FM
01234 22:00 Programação Itapoan FM"""),
    "h-radio-cultura-do-para-pa": fixa("""
012345 06:00-07:00 Baú da Cultura
01234 07:00-08:00 Jornal da Manhã
01234 08:00-11:00 Conexão Cultura
0123 11:00-13:00 Esporte 93
4 11:00-12:00 Esporte 93
4 12:00-14:00 Feira do Som
0123 13:00-14:00 Banzeiro
01234 14:00-15:00 Balaio
01234 15:00-17:00 Estação Musical
0 17:00-18:00 Só Toca Pará
01234 18:00-19:00 As Marcantes
01234 20:00-23:00 Batida Tropical
5 08:00-11:00 Cultura Pai d'Égua
5 11:00-12:00 Curimbó
5 12:00-14:00 Clube do Samba
5 14:00-15:00 Só Toca Pará (Reprise)
5 16:00-17:00 Balanço do Rock
5 18:00-19:00 Alma Reggae
5 19:00-20:00 Palco
5 20:00-21:00 Toque de Classe
5 22:00-24:00 Coletânea
6 06:00-08:00 Cultura Gospel
6 09:00-10:00 Abracadabra
6 10:00-11:00 Brasileiríssimo
6 12:00-13:00 Canta Pará
6 13:00-14:00 Brasil Brasileiro
6 20:00-21:00 Axé Pará
6 21:00-22:00 Raridades
6 22:00-23:00 Sinfonia"""),
    "h-cultura-do-para-pa": fixa("""
01234 12:45-13:15 Jornal Cultura 1ª Edição
01234 13:15 Esporte Cultura
01234 14:00-15:30 Sem Censura Pará
0 15:30 Cozinha Amazônia (Reprise)
2 15:30 Discotoca (Reprise)
4 15:30 Ver-o-Clipe
01234 18:30-19:00 Jornal Cultura 2ª Edição
1 20:00 Discotoca
01234 23:00-24:30 Sem Censura Pará (Reprise)
5 12:30 Cozinha Amazônia
5 13:30 Ver-o-Clipe (Reprise)
6 18:30 Discotoca (Reprise)
6 19:00 Ver-o-Clipe (Reprise)"""),
    "h-band-fm-sp": fixa("""
0123456 00:00 Band Coruja
0123456 05:00 Band Bom Dia
01234 06:00 A Hora do Ronco
01234 09:00 Manhã Show
01234 11:00 Quem Ama Não Esquece
01234 12:15 Minha Música, Minha Vida
01234 13:00 Super 6
01234 14:00 Curte Aí
01234 15:00 Tamo Junto
01234 17:00 Super 6
01234 18:00 Band Ao Vivo
01234 18:30 Estação Band FM
01234 20:00-21:00 A Voz do Brasil
012 21:00 Super 6 + Eu Te Encontrei
01234 22:00 Band Love
5 07:00 Top 5 - A Hora do Ronco
5 09:00 Manhã Show
56 11:00 Super 6
56 11:30 Programação Musical
56 12:00 Festa da Band
5 14:00 Super 6
5 14:30 Programação Musical
5 15:00 Hora Cheia
56 16:00 Dá Play
56 17:00 Hora Cheia
56 18:00 Band Ao Vivo
56 19:00 Super 6
56 19:30 Programação Musical
5 20:00 Hora Cheia
5 21:00 Super 6 + Pista da Band
6 07:00 Estação Band
6 09:00 Band Ao Vivo
6 15:00 As Mais Pedidas da Semana
6 20:00 As Mais Pedidas da Semana
6 21:00 Band Love"""),
}
# duracao maxima quando o site nao diz a hora do fim (minutos)
TETO = {"h-tv-horizonte-mg": 120, "h-cnn-brasil-money": 120, "h-tv-pantanal-ms": 1440, "h-cancao-nova-89-1-fm-sp": 60, "h-astral-tv-sp": 60, "h-cultura-do-para-pa": 60}
# grades que mudam toda semana: se o site cair, nao repetir a da semana passada
SO_DATA = {"h-canal-goat", "h-xsports", "h-tv-brasil-central-go", "h-tv-terceiro-anjo", "65a6818c7bdc8d0008457b21", "h-rede-impacto-gospel-tv"}
# trechos que sao so repetidora: ficam vazios aqui e o gerar_epg.py completa com a rede
REDE = re.compile(r"^(Programação Nacional|Retransmissão da TV Cultura|Repete a Programação)$", re.I)


def ler(antigas, agora=None):
    """antigas: conteudo de grades.json. Devolve ({canal: {inicio: (fim, titulo)}}, novas, avisos)."""
    agora = agora or datetime.now(timezone.utc)
    hoje = agora.astimezone(BR).replace(hour=0, minute=0, second=0, microsecond=0)
    novas, avisos, saida = dict(antigas), [], {}
    for cid, f in SITES.items():
        g = {}
        try:
            g = {str(k): [x for x in v if 0 <= x[0] < 1440 and 1 < len(x[2]) < 160] for k, v in f(hoje).items()}
            g = {k: v for k, v in g.items() if v}
            if not g:
                raise ValueError("grade vazia")
        except Exception as e:
            avisos.append("%s: %s %s" % (cid, type(e).__name__, str(e)[:60]))
        ontem = (hoje - timedelta(days=1)).strftime("%Y-%m-%d")
        guarda = {k: v for k, v in novas.get(cid, {}).items() if len(k) == 1 or k >= ontem}
        for k, v in g.items():
            guarda[k] = v
            if len(k) > 1:
                guarda[str(datetime.strptime(k, "%Y-%m-%d").weekday())] = v
        if not guarda:
            continue
        novas[cid] = guarda
        L = []
        for n in range(-1, 5):
            d = hoje + timedelta(days=n)
            k = d.strftime("%Y-%m-%d")
            v = guarda.get(k) or (None if cid in SO_DATA else guarda.get(str(d.weekday())))
            for ini, fim, t in v or []:
                a = d + timedelta(minutes=ini)
                z = None if fim is None else d + timedelta(minutes=fim if fim > ini else fim + 1440)
                L.append((a, z, t))
        L.sort(key=lambda x: x[0])
        r = {}
        for i, (a, z, t) in enumerate(L):
            prox = next((x[0] for x in L[i + 1:] if x[0] > a), None)
            if z is None:
                z = min(x for x in (prox, a + timedelta(minutes=TETO.get(cid, 480))) if x)
            elif prox and prox - z <= timedelta(minutes=5):
                z = prox
            t = re.sub(r"\bPGM\b", "Programa", re.sub(r"\s*[-–]\s*(in[ée]dito|ao vivo)$", "", t, flags=re.I))
            if z > a and a not in r and not REDE.match(t):
                r[a] = (z, bonito(t))
        saida[cid] = r
    return saida, novas, avisos
