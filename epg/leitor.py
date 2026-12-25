import re, unicodedata
# nomes dos dias, de segunda a domingo, em varios idiomas (sem acento, minusculos)
DIAS = """monday tuesday wednesday thursday friday saturday sunday|mon tue wed thu fri sat sun|lunedi martedi mercoledi giovedi venerdi sabato domenica|lun mar mer gio ven sab dom
lunes martes miercoles jueves viernes sabado domingo|lun mar mie jue vie sab dom|lundi mardi mercredi jeudi vendredi samedi dimanche|lun mar mer jeu ven sam dim|montag dienstag mittwoch donnerstag freitag samstag sonntag|mo di mi do fr sa so
segunda terca quarta quinta sexta sabado domingo|seg ter qua qui sex sab dom|maandag dinsdag woensdag donderdag vrijdag zaterdag zondag|ma di wo do vr za zo|poniedzialek wtorek sroda czwartek piatek sobota niedziela|pon wt sr czw pt sob ndz|pon wto sro czw pia sob nie
luni marti miercuri joi vineri sambata duminica|lu ma mi jo vi sa du|hetfo kedd szerda csutortok pentek szombat vasarnap|h k sze cs p szo v|pazartesi sali carsamba persembe cuma cumartesi pazar|pzt sal car per cum cmt paz|понедельник вторник среда четверг пятница суббота воскресенье|пн вт ср чт пт сб вс
понеділок вівторок середа четвер пʼятниця субота неділя|пн вт ср чт пт сб нд|δευτερα τριτη τεταρτη πεμπτη παρασκευη σαββατο κυριακη|ponedjeljak utorak srijeda cetvrtak petak subota nedjelja|ponedeljak utorak sreda cetvrtak petak subota nedelja|pondeli utery streda ctvrtek patek sobota nedele|pondelok utorok streda stvrtok piatok sobota nedela
понеделник вторник сряда четвъртък петък събота неделя|понеделник вторник среда четврток петок сабота недела|e-hene e-marte e-merkure e-enjte e-premte e-shtune e-diel|senin selasa rabu kamis jumat sabtu minggu|esmaspaev teisipaev kolmapaev neljapaev reede laupaev puhapaev|maanantai tiistai keskiviikko torstai perjantai lauantai sunnuntai|mandag tirsdag onsdag torsdag fredag lordag sondag|mandag tisdag onsdag torsdag fredag lordag sondag
الاثنين الثلاثاء الاربعاء الخميس الجمعة السبت الاحد|월 화 수 목 금 토 일|월요일 화요일 수요일 목요일 금요일 토요일 일요일|星期一 星期二 星期三 星期四 星期五 星期六 星期日|周一 周二 周三 周四 周五 周六 周日|ორშაბათი სამშაბათი ოთხშაბათი ხუთშაბათი პარასკევი შაბათი კვირა"""
DIA = {}
for grupo in re.split(r"[|\n]", DIAS):
    for i, d in enumerate(grupo.split()):
        DIA.setdefault(d.replace("-", " "), i)
T = r"([01]?\d|2[0-4])\s?[:hH.]\s?([0-5]\d)(?::[0-5]\d)?\s?(?:(a|p)\.?\s?m\b\.?)?"
HORA = re.compile(r"^\W{0,3}(?:dalle\s+|ore\s+)?" + T + r"\s*(?:uur|uhr|hs?|hrs?|ora)?\.?\s*(?:(?:-|–|—|to|a|às|al|alle|bis|tot|~|до)\s*" + T + r"\s*(?:uur|uhr|hs?|hrs?)?)?\s*[|:–—-]*\s*(.*)$", re.I)
LIXO = re.compile(r"^(playlist_play|play_arrow|more_vert|chevron_\w+|live|now|now playing|on air( now)?|in onda( ora)?|en vivo|al aire|ao vivo|en direct|heute|today|ora in onda|agora|en cours|a seguir|jetzt|nu|(\d+ ?(min|m|'|h|hr|mins|minutes|minuti|perc|мин)\.?)|[-–|•·:.+▶►]+|\d+ ?(ч|h|std|u)\.? ?(\d+ ?(м|m|min|мин)\.?)?|dura(ta|ción|tion|cao).{0,12}|διάρκεια.{0,8}|завершено|live ?(tv)?|(nuovo|inédito|rediffusion|repetition|ismétlés|субтитры|vivo|directo|next|n/a|k|z)|\d{1,3}\+?|hd|repeat|replay|(dalle|ore|alle|von|bis|from|to|until|até|de|a))$", re.I)


def norma(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFD", s.lower().replace("ł", "l").replace("ı", "i").replace("ø", "o").replace("أ", "ا")).encode("utf-8").decode()
                  if False else "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("ł", "l").replace("ı", "i").replace("ø", "o").replace("أ", "ا")) if not unicodedata.combining(c))).strip()


def dia(l):
    if len(l) > 40:
        return None
    n = norma(l)
    n = re.sub(r"[-–]?(feira)\b", "", n)
    n = re.sub(r"[\d.,/|():ºª°-]+", " ", n)
    n = re.sub(r"\b(st|nd|rd|th|de|di|of|dia)\b", " ", n)
    p = n.split()
    if not p or len(p) > 3:
        return None
    c = " ".join(p)
    if c in DIA:
        return DIA[c]
    return DIA.get(p[0]) if p[0] in DIA and re.search(r"\d", l) and len(p) <= 2 else DIA[p[-1]] if p[-1] in DIA and re.search(r"\d", l) and len(p) == 2 and len(p[-1]) > 3 else None


def mins(h, m, ap):
    h, m = int(h), int(m)
    if ap:
        h = h % 12 + (12 if ap.lower() == "p" else 0)
    return h * 60 + m


def itens(L):
    """-> lista de ('d', dia) e ('h', inicio, fim, titulo)"""
    r, i = [], 0
    while i < len(L):
        d = dia(L[i])
        m = HORA.match(L[i])
        if d is not None and not m:
            r.append(("d", d)); i += 1; continue
        if not m:
            i += 1; continue
        a = mins(m[1], m[2], m[3]); z = mins(m[4], m[5], m[6]) if m[4] else None
        if m[4] and m[6] and not m[3]:
            a = mins(m[1], m[2], m[6])
        t = m[7].strip(" |-–—:•….").strip(); i += 1
        k = 0
        while not t and i < len(L) and k < 5:
            n = HORA.match(L[i])
            if n:
                if z is None and not n[7].strip(" |-–—:•"):
                    z = mins(n[1], n[2], n[3]); i += 1; k += 1; continue
                if z is None:
                    z = mins(n[1], n[2], n[3]); t = n[7].strip(" |-–—:•"); i += 1
                break
            if LIXO.match(L[i]) or dia(L[i]) is not None or len(L[i]) < 2:
                i += 1; k += 1; continue
            t = L[i]; i += 1
        if t and a < 1500:
            r.append(("h", a % 1440, z, re.sub(r"\s+", " ", t)[:120]))
    return r


def titulos_bons(b):
    t = [x[2] for x in b]
    lon = sum(len(x) > 100 for x in t) / len(t)
    letras = sum(bool(re.search(r"[^\W\d_]{2}", x)) for x in t) / len(t)
    return len(set(t)) >= 3 and lon < .3 and letras > .9


def segmentos(H):
    s, ant = [[]], -1
    for a, z, t in H:
        if a < ant:
            s.append([])
        ant = a
        s[-1].append([a, z, t])
    return s


def bom(s):
    """um dia de grade plausivel"""
    if len(s) < 4:
        return False
    v = [x[0] for x in s]
    return v[-1] - v[0] >= 300 and max(b - a for a, b in zip(v, v[1:])) <= 600


def grade(L, hoje):
    """-> {dia da semana ou 'hoje': [[ini, fim, titulo]]} ou {}"""
    I = itens(L)
    H = [x[1:] for x in I if x[0] == "h"]
    if len(H) < 6 or not titulos_bons(H):
        return {}, "poucos"
    # dias no meio dos horarios?
    blocos, atual = {}, None
    ordem = [x[1] for x in I if x[0] == "d"]
    seq, prev = [], None
    for x in I:
        if x[0] == "d":
            atual = x[1]; prev = "d"
        elif atual is not None:
            blocos.setdefault(atual, []).append(list(x[1:]))
    if len([d for d in blocos if len(blocos[d]) >= 2]) >= 4:
        r = {}
        for d, b in blocos.items():
            s = segmentos(b)
            # madrugada listada no fim do dia continua no dia seguinte
            x = s[0] + [[a + 1440, z, t] for a, z, t in (s[1] if len(s) > 1 and s[1][-1][0] < 420 else [])]
            r[d] = x
        if sum(len(v) for v in r.values()) >= 10:
            return r, "dias"
    s = segmentos(H)
    # madrugada listada no fim do dia continua no dia anterior
    j = []
    for x in s:
        if j and x[-1][0] < 420 and len(x) < 12 and j[-1][-1][0] < 1440:
            j[-1] = j[-1] + [[a + 1440, z, t] for a, z, t in x]
        else:
            j.append(x)
    s = j
    # pagina repetida (celular e computador)
    while len(s) > 1 and len(s) % 2 == 0 and s[:len(s) // 2] == s[len(s) // 2:]:
        s = s[:len(s) // 2]
    abas = []
    for x in I:
        if x[0] == "h":
            break
        abas.append(x[1])
    g = [x for x in s if bom(x)]
    if len(s) > 1 and len(g) >= .7 * len(s) and len(abas) >= len(s):
        for i in range(len(abas) - len(s) + 1):
            o = abas[i:i + len(s)]
            if all((o[k] + 1) % 7 == o[k + 1] for k in range(len(o) - 1)):
                r = {}
                for d, x in zip(o, s):
                    r.setdefault(d, x)
                return r, "abas"
    if len(g) < .6 * len(s) or not g:
        # madrugada no fim: [dia, madrugada]
        if len(s) == 2 and bom(s[0]) and s[1][-1][0] < 420:
            return {"hoje": s[0] + [[a + 1440, z, t] for a, z, t in s[1]]}, "hoje"
        return {}, "confuso %d/%d" % (len(g), len(s))
    if len(s) == 7 and len(ordem) >= 7:
        o = ordem[:7]
        if len(set(o)) == 7:
            return {o[i]: s[i] for i in range(7)}, "abas"
    if len(s) == 1:
        return {"hoje": s[0]}, "hoje"
    return {}, "dias? %d" % len(s)


def juntos(H):
    """segmentos de um dia cada, colando madrugada e pedacos soltos"""
    j = []
    for x in segmentos(H):
        if j and (x[-1][0] < 420 and len(x) < 12 and j[-1][-1][0] < 1440 or len(x) == 1 or x[0][0] > 800):
            j[-1] = j[-1] + ([[a + 1440, z, t] for a, z, t in x] if x[-1][0] < 420 else x)
        else:
            j.append(x)
    return j


def grade_modo(L, modo, hoje):
    """modos: auto; semana:D (dias em sequencia a partir do dia D); desde (dias em sequencia a partir de hoje);
    hoje (o maior bloco); primeiro (o primeiro bloco); datas (nome do dia antes de cada bloco); blocos:01234|5|6"""
    if modo.startswith("antes+"):
        # o titulo vem na linha anterior ao horario
        N = []
        for l in L:
            m = HORA.match(l)
            t = m[7].strip(" |-–—:•·") if m else ""
            if m and (not t or LIXO.match(t)) and N and not HORA.match(N[-1]) and dia(N[-1]) is None:
                N[-1] = l[:m.start(7)].rstrip(" -–—|:") + " " + N[-1]
            else:
                N.append(l)
        return grade_modo(N, modo[6:], hoje)
    if modo == "tabela7":
        # linha "hh:mm hh:mm" seguida de sete titulos, de segunda a domingo
        r = {}
        for i, l in enumerate(L):
            m = re.match(r"^(\d\d):(\d\d) (\d\d):(\d\d)$", l)
            if m and i + 7 < len(L):
                a, z = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
                for d in range(7):
                    r.setdefault(d, []).append([a, z, L[i + 1 + d]])
        return r
    if modo == "auto":
        return grade(L, hoje)[0]
    I = itens(L)
    H = [list(x[1:]) for x in I if x[0] == "h"]
    if modo == "datas":
        r, d = {}, None
        for x in I:
            if x[0] == "d":
                d = x[1]
            elif d is not None:
                r.setdefault(d, []).append(list(x[1:]))
        return {k: juntos(v)[0] for k, v in r.items()}
    s = [x for x in juntos(H) if len(x) >= 4]
    if not s:
        return {}
    if modo == "hoje":
        return {"hoje": max(s, key=len)}
    if modo == "primeiro":
        return {"hoje": s[0]}
    if modo == "desde":
        return {(hoje + i) % 7: x for i, x in list(enumerate(s))[:7]}
    if modo.startswith("semana:"):
        return {(int(modo[7:]) + i) % 7: x for i, x in enumerate(s[:7])} if len(s) >= 7 else {}
    b = modo[7:].split("|")
    return {int(d): x for g, x in zip(b, s) for d in g} if len(s) >= len(b) else {}
