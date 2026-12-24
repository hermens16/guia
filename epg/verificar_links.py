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
