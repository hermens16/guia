# Gera as duas listas so com canais gratuitos (sem o painel) a partir da canais.m3u8:
#   gratis.m3u8 = canais internacionais; brasil.m3u8 = canais do Brasil.
# Os estrangeiros sao os que tem o pais no fim do nome ("... - Portugal").
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerar_epg import PAIS

PAINEL = re.compile(r":80/\w+/\w+/\d+")
# fora da lista: retransmissoes de canal pago ou de origem duvidosa
FORA = re.compile(r"^(RS PREMIERE.*|RSSP PREMIERE.*|RS SPORTS.*|RS PLAY.*|RS SÉRIES"
                  r"|TVI REALITY|TVI FICÇÃO|CANAL 29|ANIME TV|OTAKU SIGN TV|XTREME TV)( - PORTUGAL)?$")

linhas = open("canais.m3u8", encoding="utf-8").read().splitlines()
fora, dentro = [linhas[0]], [linhas[0]]
for a, b in zip(linhas, linhas[1:]):
    if not a.startswith("#EXTINF") or not b.startswith("http"):
        continue
    nome = a.split('",')[-1].strip()
    if 'group-title="EVENTOS"' in a or 'group-title="ADULTO"' in a or PAINEL.search(b) or FORA.match(nome.upper()):
        continue
    (fora if PAIS.search(nome) else dentro).extend([a, b.strip()])
for arquivo, saida in ((sys.argv[1], fora), (sys.argv[2], dentro)):
    open(arquivo, "w", encoding="utf-8").write("\n".join(saida) + "\n")
    print(os.path.basename(arquivo), len(saida) // 2, "canais")
