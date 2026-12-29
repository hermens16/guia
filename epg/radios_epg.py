# Grade das radios. MEC e Nacional: lidas do site da EBC a cada hora. As outras: grade semanal publicada no site de cada emissora (dez/2026).
# Dias: 1 a 5 = segunda a sexta, 6 = sabado, 0 = domingo. "-" = horario que a emissora nao informa.
import json, re, urllib.request
from datetime import timedelta, timezone

BR = timezone(timedelta(hours=-3))
EBC = {"h-mec-fm-99-3-rio-de-janeiro-rj": "radiomec/radio-mec-fm", "h-radio-mec-am-rio-de-janeiro-rj": "radiomec/radio-mec-am",
       "h-radio-nacional-rio-de-janeiro-rj": "radionacional/radio-nacional-do-rio-de-janeiro",
       "h-nacional-fm-96-1-brasilia-df": "radionacional/radio-nacional-fm-de-brasilia",
       "h-radio-nacional-am-brasilia-df": "radionacional/radio-nacional-am-de-brasilia",
       "h-radio-nacional-da-amazonia-df": "radionacional/radio-nacional-da-amazonia"}
CIDADE = {"cbn-90-5-fm-sp": "São Paulo", "cbn-92-5-fm-rio-de-janeiro-rj": "Rio", "cbn-106-1-fm-belo-horizonte-mg": "BH", "cbn-95-3-fm-brasilia-df": "Brasília",
          "cbn-curitiba-pr": "Curitiba", "cbn-florianopolis-sc": "Florianópolis", "cbn-100-7-fm-salvador-ba": "Salvador", "cbn-105-7-fm-recife-pe": "Recife",
          "bandnews-fm-90-3-rio-de-janeiro-rj": "Rio", "bandnews-fm-89-5-belo-horizonte-mg": "BH", "bandnews-fm-porto-alegre-rs": "Porto Alegre",
          "bandnews-fm-99-1-salvador-ba": "Salvador", "bandnews-fm-brasilia-df": "Brasília"}
GRADES = """
@cbn-90-5-fm-sp cbn-92-5-fm-rio-de-janeiro-rj cbn-106-1-fm-belo-horizonte-mg cbn-95-3-fm-brasilia-df cbn-curitiba-pr cbn-florianopolis-sc cbn-100-7-fm-salvador-ba cbn-105-7-fm-recife-pe
1234 0:00 -; 6:00 Jornal da CBN; 10:00 CBN {c}; 12:00 CBN Brasil; 14:00 Estúdio CBN; 17:00 Ponto Final CBN; 20:00 Quatro em Campo; 21:00 CBN Noite Total
5 0:00 -; 6:00 Jornal da CBN; 10:00 CBN {c}; 12:00 CBN Brasil; 14:00 Estúdio CBN; 17:00 Ponto Final CBN; 18:30 Fim de Expediente; 20:00 Quatro em Campo; 21:00 CBN Noite Total
6 0:00 -; 6:00 Jornal da CBN; 10:00 CBN {c}; 12:00 -
0 0:00 -; 6:00 Jornal da CBN; 10:00 -
@bandnews-fm-sp
12345 0:00 Madrugada BandNews FM; 5:00 Expresso São Paulo; 7:00 Jornal BandNews; 9:00 BandNews São Paulo; 11:00 BandNews Station; 12:00 BandNews FM no Meio do Dia; 14:00 Tem Método; 16:00 Entre Nós; 18:00 O É da Coisa; 19:20 Jornal da Band; 20:30 Voz do Brasil; 21:30 BandNews FM Noite; 22:00 BandNews na Área; 23:00 Madrugada BandNews FM
60 0:00 -
@bandnews-fm-90-3-rio-de-janeiro-rj bandnews-fm-89-5-belo-horizonte-mg bandnews-fm-porto-alegre-rs bandnews-fm-99-1-salvador-ba bandnews-fm-brasilia-df
12345 0:00 Madrugada BandNews FM; 5:00 -; 7:00 Jornal BandNews; 9:00 BandNews {c}; 11:00 BandNews Station; 12:00 BandNews FM no Meio do Dia; 14:00 Tem Método; 16:00 Entre Nós; 18:00 O É da Coisa; 19:20 Jornal da Band; 20:30 Voz do Brasil; 21:30 BandNews FM Noite; 22:00 BandNews na Área; 23:00 Madrugada BandNews FM
60 0:00 -
@jovem-pan-fm-100-9-sp jovem-pan-fm-99-1-belo-horizonte-mg jovem-pan-fm-103-9-curitiba-pr jovem-pan-fm-101-7-florianopolis-sc jovem-pan-fm-91-3-salvador-ba jovem-pan-fm-100-9-feira-de-santana-ba jovem-pan-fm-95-9-recife-pe jovem-pan-fm-94-7-fortaleza-ce jovem-pan-fm-100-1-vitoria-es jovem-pan-fm-107-5-belem-pa jovem-pan-fm-102-5-sao-luis-ma jovem-pan-fm-88-7-aracaju-se jovem-pan-fm-102-9-rondonopolis-mt
1234 0:00 -; 12:00 Pânico; 13:50 -; 23:15 Pânico (Reprise)
5 0:00 -; 12:00 Pânico; 13:50 -
6 0:00 -; 23:15 Pânico (Reprise)
0 0:00 -; 1:00 Pânico - Melhores Momentos; 3:00 -
@jovem-pan-news-sp
1 0:00 Match Gastronômico; 0:30 -; 1:00 JP Ponto Final; 1:30 -; 5:00 Jornal da Manhã; 10:00 Morning Show; 12:00 Bate Pronto; 14:00 Tempo Real; 16:00 3 em 1; 18:00 Os Pingos nos Is; 20:15 Jornal Jovem Pan; 21:45 Direto ao Ponto; 23:15 -
2 0:00 -; 2:15 JP Ponto Final; 2:45 -; 5:00 Jornal da Manhã; 10:00 Morning Show; 12:00 Bate Pronto; 14:00 Tempo Real; 16:00 3 em 1; 18:00 Os Pingos nos Is; 20:15 Jornal Jovem Pan; 22:35 Isso Não É um Talk Show; 23:50 -
34 0:00 -; 5:00 Jornal da Manhã; 10:00 Morning Show; 12:00 Bate Pronto; 14:00 Tempo Real; 16:00 3 em 1; 18:00 Os Pingos nos Is; 20:15 Jornal Jovem Pan; 22:35 Isso Não É um Talk Show; 23:50 -
5 0:00 -; 5:00 Jornal da Manhã; 10:00 Morning Show; 12:00 Bate Pronto; 14:00 Tempo Real; 16:00 3 em 1; 18:00 Os Pingos nos Is; 20:15 Jornal Jovem Pan; 22:35 Isso Não É um Talk Show; 23:50 Em Off
6 0:00 Em Off; 0:50 -; 5:00 Documento JP; 6:00 Jornal da Manhã; 10:00 -; 12:00 Fast News; 14:00 Mala Pronta; 15:00 Fast News; 18:00 -; 19:00 Jornal Jovem Pan; 22:00 Em Off; 23:00 -
0 0:00 Em Off (Reprise); 1:00 Match Gastronômico; 1:30 -; 5:00 Mala Pronta; 6:00 Documento JP; 7:00 -; 10:00 Máquinas na Pan; 10:30 Fast News; 13:00 Canelada; 15:00 Fast News; 18:00 JP Futebol Clube; 19:30 Fast News; 22:00 -
@radio-bandeirantes-90-9-fm-sp
12345 0:00 BandNews TV; 5:00 O Pulo do Gato; 7:00 Primeira Hora; 8:00 Jornal Gente; 10:00 -; 21:00 Voz do Brasil; 22:00 Jornal BandNews TV; 23:00 Reapresentações
6 0:00 BandNews TV; 5:00 O Pulo do Gato; 7:00 Primeira Hora; 8:00 -; 20:00 Antenados; 21:00 Brasil com Z; 22:00 Memória; 23:00 Do Bom e do Melhor
0 0:00 BandNews TV; 6:00 Brasil com Z; 7:00 -
@kiss-fm-92-5-sp
1245 0:00 Madrugada Kiss; 5:00 Don't Stop; 7:00 Wake Up; 9:00 Luz, Câmera, Kiss; 10:00 As 10 da Kiss; 11:00 -; 12:00 Bem Que Se Kiss; 13:00 Conexão Rock; 15:00 Kiss RockCast; 17:00 Sequência do Ouvinte; 18:00 Alternativa Kiss; 20:00 Don't Stop{n}; 23:00 Kiss.com
3 0:00 Madrugada Kiss; 5:00 Don't Stop; 7:00 Wake Up; 9:00 Luz, Câmera, Kiss; 10:00 As 10 da Kiss; 11:00 -; 12:00 Bem Que Se Kiss; 13:00 Conexão Rock; 15:00 Kiss RockCast; 17:00 Sequência do Ouvinte; 18:00 Alternativa Kiss; 20:00 Don't Stop; 22:00 Grand Prix; 23:00 Kiss.com
6 0:00 Madrugada Kiss; 5:00 -; 10:00 As 10 da Kiss; 11:00 -; 16:00 BR Kiss; 17:00 -; 21:00 Rock Cine; 22:00 -
0 0:00 Madrugada Kiss; 5:00 -; 20:00 Rock Diversão; 21:00 Nasi e Os Irmãos do Blues; 22:00 Backstage
@melodia-97-5-fm-rio-de-janeiro-rj
12345 0:00 Madrugada com Deus; 5:00 Manhã Melodia; 8:00 Disk M; 11:00 Debate Melodia; 12:00 Tarde Maior; 15:00 Conectados Melodia; 18:00 Top Ten; 19:00 Noite Melodia; 21:00 -; 22:00 Igreja Cristo em Casa; 23:00 Devocional Melodia
6 0:00 Madrugada com Deus; 5:00 Manhã Melodia; 8:00 -; 11:00 Debate Melodia; 12:00 Tarde Maior; 15:00 -; 22:00 Igreja Cristo em Casa; 23:00 Devocional Melodia
0 0:00 Madrugada com Deus; 5:00 -; 22:00 Igreja Cristo em Casa; 23:00 Devocional Melodia
@super-radio-tupi-96-5-fm-rio-de-janeiro-rj
12345 0:00 Programa Alexandre Ferreira; 2:00 Na Companhia do Garcia; 4:00 Show do Heleno Rotay; 6:00 Show do Antônio Carlos; 8:00 Programa Isabele Benito; 10:00 Show do Clóvis Monteiro; 12:00 Patrulha da Cidade; 13:00 Programa Francisco Barbosa; 14:00 Repetaculê; 15:00 Cidinha Livre; 16:00 Programa Roberto Canazio; 17:00 Geraldinos e Arquibaldos; 18:00 Jornal da Tupi; 20:00 Tamo Junto; 21:00 Tupi na Rede; 22:00 Giro Esportivo
6 0:00 Programa Alexandre Ferreira; 3:00 Show do Heleno Rotay; 5:00 Show do Tony Nunes; 8:00 Programa Roberto Canazio; 10:00 Programa Francisco Barbosa; 12:00 Patrulha da Cidade; 13:00 Samba Social Clube; 15:00 Super Futebol Tupi; 19:00 Fala Galera!; 22:00 Botequim do Mister
0 0:00 Baú da Tupi; 3:00 Domingo Show; 6:00 Programa Cristiano Santos; 7:00 Momento de Fé; 8:00 Show do Heleno Rotay; 10:00 Repetaculê; 12:00 Bola em Jogo; 15:00 Super Futebol Tupi; 22:00 Giro Esportivo
@itatiaia-95-7-fm-belo-horizonte-mg
12345 0:00 Itatiaia É a Dona da Noite; 4:00 Café com Notícia; 6:00 Tiro de Meta; 6:30 Jornal da Itatiaia - 1ª Edição; 8:40 Conversa de Redação; 9:00 Programa Acir Antão; 10:00 Rádio Vivo; 11:30 Rádio Esportes; 13:00 Itatiaia Agora; 14:00 Chamada Geral; 16:00 Plantão da Cidade; 17:00 Itatiaia Patrulha; 18:00 Turma do Bate Bola; 20:00 Jornal da Itatiaia Noite; 21:00 Voz do Brasil; 22:00 Noite Livre; 23:00 Apito Final
6 0:00 Itatiaia É a Dona da Noite; 4:00 Café com Notícia; 6:00 Tiro de Meta; 6:30 Jornal da Itatiaia - 1ª Edição; 9:00 Programa Acir Antão; 10:00 Rádio Vivo; 13:00 Itatiaia Agora; 14:00 Sábado Retrô; 16:00 Plantão da Cidade; 17:00 Itatiaia Patrulha; 18:00 Turma do Bate Bola; 20:00 Jornal da Itatiaia Noite; 21:00 -; 23:00 Apito Final
0 0:00 Itatiaia É a Dona da Noite; 6:00 Tiro de Meta; 6:30 Jornal da Itatiaia - 1ª Edição; 9:00 Programa Acir Antão; 10:30 Palavra Aberta; 13:00 Domingão Esportivo; 23:00 Apito Final
@guaiba-101-3-fm-porto-alegre-rs
12345 0:00 IURD; 5:00 Guaíba Agro; 5:30 Agora; 9:00 Acontecendo; 11:00 Ganhando o Jogo; 13:00 Correspondente Guaíba; 13:10 Esfera Pública; 15:00 Guaíba Revista; 17:00 Repórter Esportivo; 18:50 Correspondente Guaíba; 19:00 Guaíba Esportes; 21:00 Voz do Brasil; 22:00 Música na Guaíba
6 0:00 IURD; 4:00 Quadrantes do Sul; 7:00 A Música da Guaíba; 7:30 O Mundo na Guaíba; 8:30 Guaíba Agro; 10:00 Conversa de Carro; 11:00 Economia 4.0; 11:30 Conversa de Sucesso; 12:00 Viver Bem Guaíba; 13:00 Zona do Euro; 14:00 Nocaute Guaíba; 15:00 Guaíba 300 Por Hora; 16:00 Cancheiro; 18:00 Guaíba Futebol Clube; 20:00 Arquivo Guaíba; 21:00 Noturno Guaíba
0 0:00 IURD; 4:00 Quadrantes do Sul; 7:00 A Música da Guaíba; 8:00 A Hora Israelita; 10:00 Concentração; 13:00 Posse de Bola; 14:00 Reunião de Pauta; 16:00 Grande Placar Guaíba; 18:00 Estúdio Guaíba; 20:00 Jornal de Domingo; 22:00 O Mundo na Guaíba (Reprise); 23:00 A Música da Guaíba
@banda-b-curitiba-pr
12345 0:00 Madrugada Banda B; 2:00 O Rádio e a Vida; 2:15 Madrugada Banda B; 4:00 Bom Dia Trabalhador; 4:55 Oração da 5h; 5:00 Jornal da Banda B; 8:00 Manhã da Gente; 11:00 Turma do Rádio; 13:00 Banda B Notícias; 13:10 Turma do Rádio; 14:00 Banda B Notícias; 14:10 Tarde Total; 18:00 Toca Toca Banda B; 21:00 A Voz do Brasil; 22:00 O Som do Coração
6 0:00 Madrugada Banda B; 4:00 Debate Futebol; 4:55 Oração da 5h; 5:00 Jornal da Banda B; 8:00 Manhã da Gente; 11:45 Momento de Oração; 12:00 Banda B Notícias; 12:15 Um Negócio Que Deu Certo; 13:00 Toca Toca Banda B; 22:00 O Som do Coração
0 0:00 Madrugada Banda B; 6:00 Bom Dia Trabalhador; 7:00 Jornal da Banda B; 9:00 Santa Missa de Domingo; 10:00 Galpão Banda B; 13:00 Toca Toca Banda B; 22:00 O Som do Coração
@aparecida-104-3-fm-sp
12345 0:00 Com a Mãe Aparecida; 5:00 Acorda Brasil; 7:00 Notícias em Trinta; 8:00 Bom Dia em Família; 9:00 Missa de Aparecida; 10:00 Mais Vida; 12:00 Os Ponteiros Apontam para o Infinito; 12:15 Fé e Missão; 12:45 Notícias em Quinze; 13:00 Conexão Aparecida; 15:00 Consagração a Nossa Senhora Aparecida; 15:15 Tarde 104; 17:30 Notícias em Trinta; 18:00 Missa de Aparecida; 19:00 A Voz do Brasil; 20:00 -; 20:30 Com a Mãe Aparecida
6 0:00 Com a Mãe Aparecida; 5:00 Acorda Brasil; 7:00 -; 7:30 Bom Dia em Família; 9:00 Missa de Aparecida; 10:00 Mais Vida; 12:00 Os Ponteiros Apontam para o Infinito; 12:15 Fé e Missão; 13:00 Cena do Samba; 14:00 Aparecida Jovem; 15:00 Consagração a Nossa Senhora Aparecida; 15:15 Varandas e Quintais; 17:00 Fortes na Fé; 17:30 -; 18:00 Missa de Aparecida; 19:00 Com a Mãe Aparecida
0 0:00 Com a Mãe Aparecida; 5:00 Acorda Brasil; 7:00 Nossa Missão; 8:00 Missa de Aparecida; 9:00 Domingo no Santuário; 12:00 Os Ponteiros Apontam para o Infinito; 12:15 Fé e Missão; 12:30 Maria, Maria; 13:00 Almanaque 104; 15:00 Consagração a Nossa Senhora Aparecida; 15:15 Varandas e Quintais; 17:00 Nosso Palco; 18:00 Missa de Aparecida; 19:00 Com a Mãe Aparecida
@educadora-107-5-fm-salvador-ba
1234 0:00 -; 5:00 Sonosfera; 6:00 Especial das Seis; 6:30 Giro da Manhã; 7:30 Sonosfera; 12:00 Multicultura; 13:00 #TocaÍ; 14:00 Sonosfera; 18:30 Especial das Seis; 19:00 Voz do Brasil; 20:00 Sonosfera
5 0:00 -; 5:00 Sonosfera; 6:00 Especial das Seis; 6:30 Giro da Manhã; 7:30 Sonosfera; 12:00 Multicultura; 13:00 #TocaÍ; 14:00 Sonosfera; 18:30 Especial das Seis; 19:00 Voz do Brasil; 20:00 Sonosfera; 22:00 Mixtape
6 0:00 Mixtape; 5:00 Sonosfera; 6:30 #TocaÍ; 7:00 Sonosfera; 8:00 Feita na Bahia; 9:00 Suinga; 10:00 Alvorada do Samba; 11:00 Samba; 13:00 Tambores da Liberdade; 14:00 Rádio África; 15:00 Sonosfera; 16:00 No Balanço do Reggae; 17:00 Sonosfera; 18:00 Educa Rap; 19:00 Sonosfera; 20:00 Na Muvuca; 21:00 Outros Baianos; 22:00 Sonosfera
0 0:00 Mixtape; 5:00 Sonosfera; 6:30 #TocaÍ; 7:00 Sonosfera Instrumental; 8:00 Encontro com Chorinho; 9:00 Sinfonia; 10:00 Mulheres na Música; 11:00 Baião de Dois; 12:00 Forró para Todos; 14:00 Axé Music; 15:00 Mais Caribe; 16:00 Soy Loco por Ti; 17:00 Sonosfera; 18:00 Lusofonia; 19:00 Sonosfera; 20:00 Educadora Blues; 21:00 Rock com Dendê; 22:00 Sonosfera
"""


def semana():
    """{id: {dia: [(minutos, titulo)]}}"""
    S, ids = {}, []
    for l in GRADES.strip().splitlines():
        if l[0] == "@":
            ids = l[1:].split()
            continue
        dias, resto = l.split(" ", 1)
        for i in ids:
            for d in dias:
                r = resto.replace("{c}", CIDADE.get(i, "")).replace("{n}", {"4": "; 20:00 Kiss Me Thunder; 21:00 Don't Stop", "5": "; 22:00 Kiss Club"}.get(d, ""))
                g = {}
                for x in re.split(r"; (?=\d)", r):
                    h, t = x.split(" ", 1)
                    g[int(h.split(":")[0]) * 60 + int(h.split(":")[1])] = t
                S.setdefault("h-" + i, {})[int(d)] = sorted(g.items())
    return S


def ebc(alvo):
    site, emissora = alvo.split("/")
    S = {}
    pede = lambda x: json.loads(urllib.request.urlopen(urllib.request.Request("https://%s.ebc.com.br/++api++/%s" % (site, x), headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"}), timeout=30).read())
    nomes = {x["token"]: x["title"] for x in pede("@programs-schedule")}
    nome = lambda x: (x.get("titleOverride") or x.get("programTitle") or nomes.get(x.get("programId")) or (x.get("programId") or "-").replace("-", " ").title()).strip() or "-"
    for d in range(7):
        S[d] = sorted({int(x["startTime"][:2]) * 60 + int(x["startTime"][3:5]): nome(x) for x in pede("@schedule?broadcaster=%s&week_day=%d" % (emissora, d))["schedule_data"]}.items())
    return S if all(S.values()) else {}


def ler(agora):
    """({id: {inicio: (fim, [("title", nome)])}}, avisos). Titulo None = horario que a emissora nao informa."""
    todas, avisos = semana(), []
    for cid, alvo in EBC.items():
        try:
            s = ebc(alvo)
            if s:
                todas[cid] = s
            avisos.append("radio %s: %s" % (cid, "ok" if s else "vazia"))
        except Exception as e:
            avisos.append("radio %s FALHOU: %s %s" % (cid, type(e).__name__, e))
    ini = agora.astimezone(BR).replace(hour=0, minute=0, second=0, microsecond=0)
    R = {}
    for cid, s in todas.items():
        g = []
        for n in range(-1, 5):
            dia = ini + timedelta(days=n)
            g += [(dia + timedelta(minutes=m), t) for m, t in s[(dia.weekday() + 1) % 7]]
        fim = ini + timedelta(days=5)
        junto = []
        for a, t in g:
            if not junto or junto[-1][1] != t:
                junto.append((a, t))
        R[cid] = {a.astimezone(timezone.utc): (z.astimezone(timezone.utc), [("title", None if t == "-" else t)])
                  for (a, t), (z, _) in zip(junto, junto[1:] + [(fim, "")])}
    return R, avisos
