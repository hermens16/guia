# Jogos de futebol de hoje e amanha por servico (Disney+, HBO Max, Prime Video...), da agenda do site futebolnatv.com.br.
# O site nao diz em qual canal numerado o jogo passa: os canais do mesmo servico mostram os mesmos jogos.
import html, re, urllib.request
from datetime import datetime, timedelta, timezone

BR = timezone(timedelta(hours=-3))
CANAIS = {"disney+": ["h-disneyplus-0%d" % i for i in range(1, 5)],
          "hbo max": ["h-hbo-max-star-mais-0%d" % i for i in range(1, 5)],
          "prime video": ["h-prime-video-%d" % i for i in range(1, 5)],
          "cazetv": ["h-caze-tv-%d" % i for i in range(1, 4)],
          "paramount+": ["PARAMOUNTPLUS%d" % i for i in range(1, 5)],
          "nosso futebol": ["h-nosso-futebol-%d" % i for i in range(1, 5)],
          "premiere 8": ["h-premiere-8"], "sportynet": ["68ee7a1c177d2e7dd453b5fa"]}
DURA = timedelta(minutes=120)


def servico(n):
    n = html.unescape(n).lower().replace("é", "e").strip()
    n = re.sub(r"\s*\(.*\)|\s+premium$", "", n)
    n = {"caze tv": "cazetv", "amazon prime video": "prime video", "max": "hbo max", "nosso futebol+": "nosso futebol", "sportynet+": "sportynet"}.get(n, n)
    return n if n in CANAIS else ""


def agenda(t):
    """html -> {servico: {(inicio, 'A x B', campeonato)}}"""
    S = {}
    for a in re.findall(r'<article class="match.*?</article>', t, re.S):
        ts, nome = re.search(r'data-ts="(\d+)"', a), re.search(r'class="m-link" aria-label="([^"]+)"', a)
        if not ts or not nome:
            continue
        liga = re.search(r'class="m-head">.*?<b>([^<]*)', a, re.S)
        for c in re.findall(r"<b>([^<]*)</b>", a.split('class="m-channels', 1)[-1]):
            if servico(c):
                S.setdefault(servico(c), set()).add((datetime.fromtimestamp(int(ts[1]), timezone.utc), html.unescape(nome[1]).strip(), html.unescape(liga[1]).strip() if liga else ""))
    return S


def grade(jogos, ini, fim, resto):
    marcas = sorted({ini, fim} | {m for j in jogos for m in (j[0], j[0] + DURA) if ini < m < fim})
    g, ult = {}, None
    for a, z in zip(marcas, marcas[1:]):
        agora = sorted(j for j in jogos if j[0] <= a < j[0] + DURA)
        prox = sorted(j for j in jogos if j[0] >= z)
        if agora:
            t = " | ".join(j[1] for j in agora[:3]) + (" e mais %d" % (len(agora) - 3) if len(agora) > 3 else "")
            d = "; ".join("%s (%s)" % (j[1], j[2]) for j in agora) + "."
            if len(agora) > 1:
                d += " Cada jogo passa em um dos canais deste serviço."
        elif prox:
            juntos = [j for j in prox if j[0] == prox[0][0]]
            h = prox[0][0].astimezone(BR)
            t = "Próximo Jogo: %s%s às %s" % (juntos[0][1], " e mais %d" % (len(juntos) - 1) if len(juntos) > 1 else "", h.strftime("%Hh%M").replace("h00", "h"))
            d = h.strftime("%d/%m") + ": " + "; ".join("%s (%s)" % (j[1], j[2]) for j in juntos) + "."
        else:
            t, d = resto, "Sem jogo confirmado na agenda."
        if ult and g[ult][1][0][1] == t:
            g[ult] = (z, g[ult][1])
        else:
            g[a], ult = (z, [("title", t), ("desc", d)]), a
    return g


def ler(agora, nomes):
    """nomes: {id: nome}. Devolve ({id: grade}, avisos); so os canais que tem jogo hoje ou amanha."""
    S, avisos = {}, []
    for p in ("jogos-hoje", "jogos-amanha"):
        try:
            r = urllib.request.Request("https://www.futebolnatv.com.br/%s/" % p, headers={"Accept-Language": "pt-BR,pt;q=0.9", "User-Agent":
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"})
            s = agenda(urllib.request.urlopen(r, timeout=30).read().decode("utf-8", "replace"))
            for k, v in s.items():
                S.setdefault(k, set()).update(v)
            avisos.append("jogos %s: %s" % (p, {k: len(v) for k, v in s.items()}))
        except Exception as e:
            avisos.append("jogos %s FALHOU: %s %s" % (p, type(e).__name__, e))
    ini = agora.astimezone(BR).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    return {c: grade(v, ini, ini + timedelta(days=3), "Programação " + nomes[c]) for k, v in S.items() for c in CANAIS[k] if c in nomes}, avisos
