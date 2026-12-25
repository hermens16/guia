# Testa os canais com transmissao propria (sem o painel) e escreve um relatorio.
# Nao altera a lista. Publicado no ramo "relatorio".
import json, os, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

PAINEL = re.compile(r":80/\w+/\w+/\d+")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/130 Mobile Safari/537.36"}


def abrir(url, n):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20)
    with r:
        return r.geturl(), r.headers.get("Content-Type", ""), r.read(n)


def testar(url, nivel=0):
    fim, tipo, b = abrir(url, 300000 if nivel < 2 else 2000)
    if nivel == 2 or (tipo.startswith("audio/") and "url" not in tipo):
        return None if b else "vazio"
    t = b.decode("utf-8", "ignore")
    if "#EXTM3U" not in t:
        return "nao e uma transmissao"
    itens = [x.strip() for x in t.splitlines() if x.strip() and not x.startswith("#")]
    if not itens:
        return None if "pluto.tv" in fim else "sem video"
    mestre = "STREAM-INF" in t
    return testar(urljoin(fim, itens[0] if mestre else itens[-1]), 1 if mestre else 2)


def tentar(canal):
    erro = ""
    for i in range(3):
        try:
            erro = testar(canal[2])
        except urllib.error.HTTPError as e:
            erro = "erro %d" % e.code
        except Exception as e:
            erro = type(e).__name__
        if not erro:
            return canal, None
        time.sleep(5 * (i + 1))
    return canal, erro


def tabela(itens):
    return "\n".join(["| Grupo | Canal | Motivo |", "|---|---|---|"] +
                     ["| %s | %s | %s |" % (g, n.replace("|", "/"), m) for g, n, m in itens])


pasta = sys.argv[1]
linhas = open("canais.m3u8", encoding="utf-8").read().splitlines()
canais = []
for a, b in zip(linhas, linhas[1:]):
    if a.startswith("#EXTINF") and b.startswith("http") and not PAINEL.search(b) and '"EVENTOS"' not in a:
        canais.append((re.search(r'group-title="([^"]*)"', a)[1], a.split('",')[-1].strip(), b.strip()))
with ThreadPoolExecutor(20) as ex:
    res = list(ex.map(tentar, canais))
ruins = [(g, n, m) for (g, n, _), m in res if m]

arq = os.path.join(pasta, "estado.json")
antes = set(json.load(open(arq, encoding="utf-8"))) if os.path.exists(arq) else None
agora = {n for _, n, _ in ruins}
json.dump(sorted(agora), open(arq, "w", encoding="utf-8"), ensure_ascii=False)

data = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
md = ["# Verificação dos links", "", "Atualizado em %s." % data, "",
      "**%d** canais testados: **%d** funcionando e **%d** com problema." % (
          len(canais), len(canais) - len(ruins), len(ruins)), "",
      "O teste roda fora do Brasil. **Erro 403** ou **451** pode ser só bloqueio por país: confira no player.", ""]
if antes is not None:
    nomes = {n for _, n, _ in canais}
    md += ["## Mudou desde a última vez", "",
           "- Pararam: " + (", ".join(sorted(agora - antes)) or "nenhum"),
           "- Voltaram: " + (", ".join(sorted((antes - agora) & nomes)) or "nenhum"), ""]
bloq = [x for x in ruins if x[2] in ("erro 403", "erro 451")]
md += ["## Fora do ar", "", tabela([x for x in ruins if x not in bloq]), "",
       "## Bloqueados no teste (podem funcionar no Brasil)", "", tabela(bloq), ""]
open(os.path.join(pasta, "README.md"), "w", encoding="utf-8").write("\n".join(md))
print(md[4])

# ---- painel: confere se cada codigo da lista ainda existe la (nao abre video) ----
def simples(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\b(fhd|uhd|hd|sd|4k|h265|alt)\b|[^a-z0-9]+", " ", s).split()


def painel():
    base = "https://raw.githubusercontent.com/hermens16/h/main/"
    script = abrir(base + "script.py", 10 ** 6)[2].decode()
    lista = abrir(base + "h.m3u8", 10 ** 8)[2].decode("utf-8").splitlines()
    endereco = re.search(r'URL_ORIGINAL = "([^"]+)"', script)[1]
    la, nome, grupo, rel = {}, "", "", []
    for x in abrir(endereco, 10 ** 9)[2].decode("utf-8", "ignore").splitlines():
        if x.startswith("#EXTINF"):
            nome = x.rsplit('",', 1)[-1].strip()
            grupo = (re.findall(r'group-title="([^"]*)"', x) or [""])[0]
        else:
            m = re.search(r"/(\d+)(?:\.\w+)?$", x.strip())
            if m and "/movie/" not in x and "/series/" not in x:
                la[m[1]] = nome
                rel.append("%s|%s|%s" % (m[1], grupo, nome))
    # relacao para comparar com a lista: codigo, grupo e nome (sem endereco nem senha)
    open(os.path.join(pasta, "canais_painel.txt"), "w", encoding="utf-8").write("\n".join(rel) + "\n")
    itens = []
    for a, b in zip(lista, lista[1:]):
        m = PAINEL.search(b)
        if a.startswith("#EXTINF") and m and '"EVENTOS"' not in a:
            itens.append((a.split('",')[-1].strip(), re.search(r"/(\d+)(?:\.\w+)?$", b.strip())[1]))
    vezes = {}
    for _, c in itens:
        vezes[c] = vezes.get(c, 0) + 1
    md = ["# Canais do painel", "", "Atualizado em %s." % data, "",
          "**%d** canais da lista usam o painel, que tem **%d** canais hoje." % (len(itens), len(la)), "",
          "| Canal | Codigo | Situacao | No painel | Parecidos no painel |", "|---|---|---|---|---|"]
    for n, c in itens:
        if c in la and vezes[c] == 1:
            continue
        chave = set(simples(n.split(" - ")[0]))
        par = [(k, v) for k, v in la.items() if chave and chave <= set(simples(v))][:6]
        md.append("| %s | %s | %s | %s | %s |" % (
            n.replace("|", "/"), c, "nao existe mais" if c not in la else "codigo repetido",
            la.get(c, "").replace("|", "/"), "; ".join("%s=%s" % (k, v.replace("|", "/")) for k, v in par)))
    # linhas "procurar:nome" de candidatos.txt: canais que faltam na lista e podem existir no painel
    for x in open("epg/candidatos.txt", encoding="utf-8").read().splitlines():
        if x.startswith("procurar:"):
            p = set(simples(x[9:]))
            r = ["%s=%s" % (k, v) for k, v in la.items() if any(w.startswith(q) for q in p for w in simples(v))]
            md += ["", "Procura por %s: %s" % (x[9:], "; ".join(r[:20]) or "nada")]
    return "\n".join(md) + "\n"


if len(sys.argv) > 1:
    try:
        texto = painel()
    except Exception as e:  # nunca mostra o endereco do painel
        texto = "# Canais do painel\n\nNao foi possivel consultar: %s\n" % type(e).__name__
    open(os.path.join(pasta, "painel.md"), "w", encoding="utf-8").write(texto)
    if os.path.exists("epg/candidatos.txt"):
        cand = [("", *l.split("|", 1)) for l in open("epg/candidatos.txt", encoding="utf-8").read().splitlines() if "|" in l]
        with ThreadPoolExecutor(10) as ex:
            r = list(ex.map(tentar, cand))
        open(os.path.join(pasta, "candidatos.md"), "w", encoding="utf-8").write(
            "\n".join("%s | %s | %s" % (n, u, m or "OK") for (_, n, u), m in r) + "\n")
