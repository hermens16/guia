# Grade oficial de cada praca da Globo (redeglobo.globo.com) e da Band (band.com.br).
# Usado por gerar_epg.py: cada afiliada mostra os telejornais e programas da propria regiao.
import html, json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

BR = timezone(timedelta(hours=-3))
GLOBO = """
redebahia=h-tv-bahia-ba h-tv-oeste-ba h-tv-santa-cruz-ba h-tv-subae-ba h-tv-sao-francisco-ba
al/asa-branca-alagoas=h-tv-gazeta-de-alagoas-al
tvverdesmares=h-tv-verdes-mares-ce
ma/tvmirante=h-tv-mirante-sao-luis-ma
tvcabobranco=h-tv-cabo-branco-pb
pe/tvgranderio=h-tv-grande-rio-pe
globonordeste=h-tv-globo-pernambuco-pe
pi/redeclube=h-globo-tv-clube-pi
se/tvsergipe=h-tv-sergipe-se
globobrasilia=h-tv-globo-brasilia-df
tvanhanguera/goias=h-tv-anhanguera-go h-tv-anhanguera-catalao-go
tvanhanguera/tocantins=h-tv-anhanguera-palmas-to
tvcentroamerica=h-tv-centro-america-mt
tvmorena=h-tv-morena-ms
redeamazonica/acre=h-rede-amazonica-rio-branco-ac
redeamazonica/amapa=h-rede-amazonica-macapa-ap
redeamazonica/amazonas=h-rede-amazonica-parintins-am
redeamazonica/rondonia=h-rede-amazonica-ariquemes-ro h-rede-amazonica-porto-velho-ro
pa/tvliberal=h-tv-liberal-belem-pa
sao-paulo=h-tv-globo-sp
sp/tvtem/bauru=h-tv-tem-bauru-sp h-tv-fronteira-paulista-sp
sp/tvtem/sorocaba-e-regiao=h-tv-tem-sorocaba-sp
sp/tvtem/sao-jose-do-rio-preto=h-tv-tem-sjrp-sp
sp/tvtribuna=h-tv-tribuna-sp
sp/tvvanguarda=h-tv-vanguarda-taubate-sp
sp/eptv/campinas-e-regiao=h-eptv-campinas-sp
sp/eptv/sao-carlos-regiao=h-eptv-central-sp
sp/eptv/ribeirao-preto-franca=h-eptv-ribeirao-preto-sp
rio=h-tv-globo-rj h-globo
rj/tvriosul=h-tv-rio-sul-rj
rj/intertvrj=h-intertv-alto-litoral-rj
rn/intertvrn/natal=h-intertv-cabugi-rn
mg/intertvmg=h-inter-tv-grande-minas-mg h-inter-tv-dos-vales-mg
globominas=h-tv-globo-minas-mg
mg/tvintegracao/juiz-de-fora=h-tv-integracao-juiz-de-fora-mg
mg/tvintegracao=h-tv-integracao-uberlandia-mg
mg/tvintegracao/araxa=h-tv-integracao-araxa-mg
tvgazetaes=h-tv-gazeta-vitoria-es h-tv-gazeta-sul-es
rpc/ponta-grossa=h-rpc-tv-ponta-grossa-pr
rpc/foz-do-iguacu=h-rpc-foz-do-iguacu-pr
rpc/noroeste=h-rpc-paranavai-pr
rpc=h-rpc-curitiba-pr
sc/nsctv=h-nsc-tv-chapeco-sc h-nsc-tv-florianopolis-sc h-nsc-tv-criciuma-sc h-nsc-tv-blumenau-sc h-nsc-tv-joinville-sc
rs/rbstvrs=h-rbs-tv-porto-alegre-rs
"""
BAND = """
6790065de29d84a86b893aa8=h-band-sp h-band
6790030ce29d84a86b893a7c=h-band-campinas-sp h-band-mais-sp
6734ed3d65652641b01d3938=h-band-vale-sp
67900440e29d84a86b893a8c=h-band-rio-rj
679004fee29d84a86b893a96=h-band-minas-mg
679005c1e29d84a86b893aa2=h-band-bahia-ba
6790057be29d84a86b893a9e=h-band-ceara-ce
679005a4e29d84a86b893aa0=h-band-brasilia-df
6790063fe29d84a86b893aa6=h-band-amazonas-am
67900352e29d84a86b893a7e=h-band-parana-pr
6790046de29d84a86b893a8e=h-band-rs
679004a2e29d84a86b893a91=h-band-natal-rn
"""
# nomes que o site da emissora escreve de um jeito que nao ajuda
TROCAS = [(r"^(Edição Especial|Reapresentação) - (.+)$", r"\2"), (r"^Tem Notícias$", "TEM Notícias"),
          (r"^Jornalístico$", "Telejornal Local"), (r"\s+-\s+[Rr]eapresentação$", ""), (r"^Hora Um$", "Hora 1"),
          ("Regiâo", "Região"), (r"^(?i:PITV) ?1$", "Piauí TV 1"), (r"^Arte1\b", "Arte 1")]


def pega(url):
    r = urllib.request.Request(url, headers={"Accept-Language": "pt-BR,pt;q=0.9", "User-Agent":
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"})
    with urllib.request.urlopen(r, timeout=40) as f:
        return f.read(8_000_000).decode("utf-8", "replace")


def nome(t):
    t = re.sub(r"\s+", " ", t).strip()
    for a, b in TROCAS:
        t = re.sub(a, b, t)
    return re.sub(r"(?<=[^\W_] )(Na|No|Da|Do|De|Das|Dos|Com|E)(?= )", lambda m: m[0].lower(), t)


def campo(k, s):
    m = re.search(r'"%s":("(?:\\.|[^"\\])*")' % k, s)
    return json.loads(m[1]) if m else ""


def ler_globo(pagina):
    """{inicio: (fim, titulo, descricao)}"""
    g = {}
    for s in html.unescape(pagina).split('{"contentType":')[1:]:
        ini, tit, dur = campo("scheduledDate", s), campo("showName", s) or campo("name", s), campo("duration", s)
        if not ini or not tit or not re.match(r"\d\d:\d\d", dur):
            continue
        a = datetime.fromisoformat(ini)
        h, m = int(dur[:2]), int(dur[3:5])
        if h or m:
            g[a] = (a + timedelta(hours=h, minutes=m), nome(tit), campo("synopsis", s)[:240])
    return g


def ler_band(semana, agora):
    """semana = {dia da semana (0 = domingo): itens}"""
    g = {}
    hoje = agora.astimezone(BR).replace(hour=0, minute=0, second=0, microsecond=0)
    for d in range(5):
        dia = hoje + timedelta(days=d)
        for i in semana.get((dia.weekday() + 1) % 7, []):
            if not re.match(r"\d\d:\d\d$", i.get("startTime") or "") or not re.match(r"\d\d:\d\d$", i.get("endTime") or ""):
                continue
            a, z = (dia + timedelta(hours=int(i[k][:2]), minutes=int(i[k][3:])) for k in ("startTime", "endTime"))
            g[a] = (z if z > a else z + timedelta(days=1), nome(i["title"]), (i.get("description") or "")[:240])
    return g


def ajusta(g):
    """Sem sobreposicao: um programa termina quando o seguinte comeca."""
    r, o = {}, sorted(g)
    for k, a in enumerate(o):
        z, t, d = g[a]
        if k + 1 < len(o):
            z = min(z, o[k + 1])
        r[a] = (z, [("title", t)] + ([("desc", d)] if d else []))
    return r


def ler(agora):
    """({canal: grade}, avisos)"""
    def globo(l):
        p, ids = l.split("=")
        return ids.split(), ler_globo(pega("https://redeglobo.globo.com/%s/programacao/" % p))

    def band(l):
        r, ids = l.split("=")
        dias = {(agora.astimezone(BR) + timedelta(days=d)).isoweekday() % 7 for d in range(5)}
        return ids.split(), ler_band({d: json.loads(pega("https://www.band.com.br/api/programming?region=%s&weekday=%d&limit=all" % (r, d))).get("items") or []
                                      for d in dias}, agora)

    def um(x):
        f, l = x
        try:
            for vez in (1, 2, 3):
                try:
                    ids, g = f(l)
                    break
                except Exception:
                    if vez == 3:
                        raise
            return ids, ajusta(g) if sum(z > agora for z, _, _ in g.values()) > 15 else {}, l.split("=")[0]
        except Exception as e:
            return [], {}, "%s FALHOU: %s %s" % (l.split("=")[0], type(e).__name__, e)

    r, avisos = {}, []
    with ThreadPoolExecutor(4) as ex:
        for ids, g, a in ex.map(um, [(globo, l) for l in GLOBO.split("\n") if l] + [(band, l) for l in BAND.split("\n") if l]):
            avisos.append("praca %s: %d programas" % (a, len(g)))
            if g:
                r.update({i: g for i in ids})
    return r, avisos
