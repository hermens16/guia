# Gera a lista so com canais gratuitos (sem o painel) a partir da canais.m3u8.
import re, sys

PAINEL = re.compile(r":80/\w+/\w+/\d+")
# fora da lista: retransmissoes de canal pago ou de origem duvidosa
FORA = re.compile(r"^(RS PREMIERE.*|RSSP PREMIERE.*|RS SPORTS.*|RS PLAY.*|RS SÉRIES"
                  r"|TVI REALITY|TVI FICÇÃO|CANAL 29|ANIME TV|OTAKU SIGN TV|XTREME TV)( - PORTUGAL)?$")

linhas = open("canais.m3u8", encoding="utf-8").read().splitlines()
saida, n = [linhas[0]], 0
for a, b in zip(linhas, linhas[1:]):
    if not a.startswith("#EXTINF") or not b.startswith("http"):
        continue
    nome = a.split('",')[-1].strip()
    if 'group-title="EVENTOS"' in a or 'group-title="ADULTO"' in a or PAINEL.search(b) or FORA.match(nome.upper()):
        continue
    saida += [a, b.strip()]
    n += 1
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(saida) + "\n")
print("lista gratuita:", n, "canais")
