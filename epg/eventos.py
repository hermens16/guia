# Copia para o guia o nome dos canais do grupo EVENTOS da lista (o jogo e o horario).
# So regrava o arquivo quando algum nome mudou. Com "sempre", regrava de qualquer jeito.
import gzip, html, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

LISTA = "https://raw.githubusercontent.com/hermens16/h/main/h.m3u8"
BR = timezone(timedelta(hours=-3))

arq = sys.argv[1]
r = urllib.request.Request(LISTA, headers={"User-Agent": "epg-h", "Cache-Control": "no-cache"})
lista = urllib.request.urlopen(r, timeout=60).read().decode("utf-8")
novos = {}
for l in lista.splitlines():
    if l.startswith("#EXTINF") and 'group-title="EVENTOS"' in l:
        m = re.search(r'tvg-id="(h-evento-\d+)"', l)
        if m:
            novos[m[1]] = re.split(r'",', l)[-1].strip()
if not novos:
    sys.exit("Nenhum evento na lista: guia mantido.")

guia = gzip.open(arq, "rt", encoding="utf-8").read()
atuais = {i: html.unescape(n) for i, n in
          re.findall(r'<channel id="(h-evento-\d+)"><display-name>([^<]*)</display-name></channel>', guia)}
if len(sys.argv) < 3 and all(atuais.get(i) == n for i, n in novos.items()):
    print("eventos: nada mudou")
    sys.exit()

agora = datetime.now(BR)
dia = agora.replace(hour=0, minute=0, second=0, microsecond=0)
# o nome do jogo vale por 18 horas; depois volta o texto geral, para nao mostrar jogo velho
troca = (agora + timedelta(hours=18)).replace(minute=0, second=0, microsecond=0)
f = "%Y%m%d%H%M%S %z"


def prog(cid, a, z, titulo, desc):
    return ('<programme start="%s" stop="%s" channel="%s"><title lang="pt">%s</title><desc lang="pt">%s</desc></programme>'
            % (a.strftime(f), z.strftime(f), cid, html.escape(titulo, False), desc))


canais, progs = [], []
for cid, nome in novos.items():
    canais.append('<channel id="%s"><display-name>%s</display-name></channel>' % (cid, html.escape(nome, False)))
    progs.append(prog(cid, dia, troca, nome, "Transmissão ao vivo do grupo Eventos."))
    a = troca
    while a < dia + timedelta(days=4):
        progs.append(prog(cid, a, a + timedelta(hours=6), "Evento ao Vivo", "O jogo e o horário estão no nome do canal."))
        a += timedelta(hours=6)
ids = "|".join(map(re.escape, novos))
guia = re.sub(r'<channel id="(?:%s)">.*?</channel>' % ids, "", guia, flags=re.S)
guia = re.sub(r'<programme [^>]*channel="(?:%s)"[^>]*>.*?</programme>' % ids, "", guia, flags=re.S)
i = guia.index("<channel ")
guia = guia[:i] + "".join(canais) + guia[i:]
i = guia.index("<programme ")
guia = guia[:i] + "".join(progs) + guia[i:]
with gzip.open(arq, "wt", encoding="utf-8") as s:
    s.write(guia)
print("eventos: %d nomes atualizados" % len(novos))
