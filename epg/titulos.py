# Limpa os titulos do guia: tira numero de temporada/episodio e acerta o que veio todo em maiusculas.
import re, unicodedata

_EP = r"(?:epis[oó]d(?:io|e|ios|es)?|[eé]pisode|episode|folge|avsnitt|afsnit|puntata|odcinek|tập|ep\s?\.?|e\s?\.?)"
_EPL = r"(?:epis[oó]d(?:io|e|ios|es)?|[eé]pisode|episode|folge|avsnitt|afsnit|puntata|odcinek|tập|ep\s?\.?)"  # so palavras claras
_TP = r"(?:temporada|season|saison|staffel|stagione|stag\.|temp\.)"
_N = r"\s*\d{1,6}(?:\s*/\s*\d+)?(?!\d)(?:\s(?:e|&|y)\s\d{1,3}\b)?"
_FIM = r"(?=\s*(?:$|[-–—:|,.()\[\]·]))"
CODIGOS = [re.compile(p, re.I) for p in (
    r"\b[TS]\d{1,6}\s*[:.,|-]?\s*" + _EP + _N + r"(?:\s*[-&,]?\s*E\d+)*\b",                      # T08E359, S2 E6, S1 Ep8
    r"\b(?:" + _TP + r"|series?)\s*\d{1,3}\s*[:.,|-]?\s*" + _EPL + _N,                            # Temporada 1. Episodio 16
    r"(?<!\d)\d{1,2}\s?[ªº]\s*temporada\b(?:\s*[:.,|-]?\s*" + _EPL + _N + ")?",                    # 4a Temporada
    r"\b" + _TP + r"\s*\d{1,2}(?!\s*[/–-]?\d)",                                                   # Season 1
    r"\b" + _EPL + _N,                                                                            # Episode 7, Ep. 449
    r"\b\d{1,5}\s*(?:серия|серії|серія)\b\.?",
    r"(?:(?<=^)|(?<=[-–:|.]\s))cap[ií]tulo\s*\d{1,4}\b",
    r"(?:(?<=^)|(?<=[-–—:|]\s))E\d{1,5}\b" + _FIM,                                                # - E127
    r"(?<=[-–—:|]\s)[TS]\d{1,2}\b(?=\s*$)",                                                       # - T03
)]
_ESQ, _DIR = re.compile(r"[\s\-–—:|,·(\[]+$"), re.compile(r"^[\s\-–—:|,.·)\]]+")


def sem_codigo(t):
    """'A Grande Familia - E127 - Fulano' -> 'A Grande Familia - Fulano'. Vazio se so havia o codigo."""
    if re.search(r"star wars", t, re.I):
        return t
    n = t
    for c in CODIGOS:
        n = c.sub("\0", n)
    if "\0" not in n:
        return t
    partes = re.split(r"(?:\s*[-–—:|,.()\[\]·]*\s*\0)+", n)
    s = ""
    for i, p in enumerate(partes):
        cru, p = p, _DIR.sub("", p) if i else p
        antes = n.split("\0")[i - 1] if i and i - 1 < n.count("\0") else ""
        p = _ESQ.sub("", p) if i < len(partes) - 1 else p.strip()
        if p.count("(") < p.count(")"):
            p = p.replace(")", "", 1)
        if p and s:
            if p.lower().startswith(s.lower() + " "):
                p, s = p[len(s):].lstrip(), s + " "
                s += p
                continue
            s += (" " if p[0] == "(" else ": " if antes.rstrip().endswith(":") else " - ") + p
        else:
            s = s or p
    if s.count("(") > s.count(")"):
        s += ")"
    return re.sub(r"\s{2,}", " ", s).strip()


SIGLAS = set("""UEFA FIFA NCIS NASCAR COPS LEGO EWTN ESPN IMSA INEX IMCA USAC CECC BLAST RLCS NDTV KDKA WCCO DAZN PGA CNBB WWII NIDS
AAWSAP PUBG NATO OTAN NASA MACC BTS EPTV AWSN BBC KBS EBS IURD OSBA DOPS LGBT LGBTQIA CNPJ CNBC NECBL STIHL SUV TOPIK KENO LOTO USA EUA
IVA ONU MPB SUS ENEM INSS CPI STF STJ TCU TCE ALMG ALEGO EBC MTV HBO CSI FBI CIA NBA NFL NHL MLB UFC WWE PFL ONE GMTV SBT TVE AXN AMC
MMA BKFC EFL MLS LNBP WNBA NCAA UCLA UFO UFOS UFOTV COVID AIDS OSCAR ADNOC FIBA ITTF ATP WTA FIVB CBF AFC CAF UNESCO UNICEF USC ICE JKT48 AKB48
CORR ДВРЗ TREASURE SMTOWN KARA AESPA ITZY EXO TAEYONG DOTA2 GETV IFISH FULL""".split()) - {"KENO", "LOTO", "TREASURE", "IFISH", "FULL"}
MINUSC = set("""de da do das dos e o as os em no na nos nas com para por pelo pela ou ao aos à às um uma que se sem of the vs x
and to in on at for from with del della delle di il la le lo los las el y en un una con por al et du des der die das und dem den im mit w z i""".split())
ARRUMA = [(re.compile(a), b) for a, b in ((r"\bEsquadrao a\b", "Esquadrão A"), (r"\bStartrek\b", "Star Trek"), (r"\bFe e Vida\b", "Fé e Vida"))]
_PAL = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


def _sigla(w):
    if w in SIGLAS or re.fullmatch(r"[IVXLC]+", w):
        return True
    base = unicodedata.normalize("NFD", w)
    return len(w) < 6 and w.isascii() and w.isupper() and not re.search(r"[AEIOUY]", base)


def _baixa(trecho, siglas):
    primeira = [True]

    def f(m):
        w = m[0]
        ini, primeira[0] = primeira[0], False
        if w in siglas or _sigla(w) or not w.isupper():
            return w
        b = w.lower()
        return b if b in MINUSC and not ini else re.sub(r"^(\w['’])?(\w)", lambda k: (k[1] or "").capitalize() + k[2].upper(), b)
    return _PAL.sub(f, trecho)


def sem_grito(t, siglas=()):
    """'CULTO DA MANHA - ao vivo' -> 'Culto da Manha - ao vivo'; siglas ficam."""
    fim = []
    for ped in re.split(r"(\s[-–—|/_]\s|:\s|\s?[(|)\[\]]\s?|_)", t):
        ps = [w for w in _PAL.findall(ped) if w.lower() != w.upper()]
        letras = "".join(ps)
        alta = sum(c.isupper() for c in letras)
        grandes = [w for w in ps if len(w) >= 4 and w.isupper() and not (w in siglas or _sigla(w))]
        if grandes and alta > 0.8 * len(letras):
            ped = _baixa(ped, siglas)
        elif grandes:
            # sequencia de duas ou mais palavras gritadas no meio de um texto normal
            U = r"(?:[^\W\d_a-z]+['’]?)"

            def g(m):
                w = _PAL.findall(m[0])
                ok = len(w) > 1 and any(x in grandes for x in w) and sum(map(len, w)) >= 8 and all(x.isupper() for x in w)
                return _baixa(m[0], siglas) if ok else m[0]
            ped = re.sub(r"(?<!\w)" + U + r"(?:\s" + U + r")+(?!\w)", g, ped)
        fim.append(ped)
    return "".join(fim)


def titulo(t, canal="", siglas=()):
    """Titulo pronto para o guia. canal: nome usado quando o titulo era so 'Episodio 5'."""
    t = re.sub(r"\s*/\s*ＮＨＫ.*$|^Play_arrow ", "", t) or t
    n = sem_codigo(t)
    canal = re.sub(r" - [^-]+$", "", canal)
    if n != t:
        if not re.search(r"\w", n):
            n = canal or t
        elif re.match(r"with [A-Z]", n) and canal:
            n = canal + " " + n
        n = re.sub(r"^(.{3,}?): \1(?=$|: )", r"\1", n)  # 'Farscape: Farscape: ...'
    n = sem_grito(n, siglas)
    for a, b in ARRUMA:
        n = a.sub(b, n)
    return n.strip() or t


def subtitulo(t, siglas=()):
    n = sem_codigo(t)
    return sem_grito(n, siglas).strip() if re.search(r"\w", n) else ""


# ---- series mantem temporada e episodio; programas de TV nao ----
_GRUPOS = {"SÉRIES", "NOVELAS E DORAMAS", "DESENHOS 24H", "ANIME & TOKUSATSU", "INFANTIL"}
_CANAIS = re.compile(r"^(AXN|Canal Sony|Film & Arts|HBO.*|Space|Studio Universal|TNT.*|TCM|Cinemax|Universal Channel|Warner Channel|Prime Video.*|AWTV - SP)$")
_CANAIS_NAO = re.compile(r"^(Prime Box Brazil|MTV (?!Classic).*|Mais MasterChef.*|MasterChef.*|Vida Real|O Reino Infantil|El Reino Infantil.*|Baby Shark TV.*|All Babies.*|Weekly Idol.*|Comedia a lo bestia.*|Kwai|Shore.*|Negócio Fechado)$")
_NOVELA = re.compile(r"novel", re.I)
# reality, entrevista, competicao, bastidores e documentario que passam em canais de serie
_PROGRAMAS = re.compile(r"""tnt buzz|hollywood (?:one|em)|graham norton|master ?chef|drag race|judge judy|topa ou n|deal or no|are you the one|com o ex\b|\bshore\b
|cheaters|paradise|luksusf|lyxf|skönhet|skjønn|forsidefruer|hollywoodfruar|unga mammor|charterfeber|cheerleader|love island|hardcore pawn|wipeout|escape perfecto
|hell's kitchen|negócio fechado|mestres da restau|acumuladores|weekly idol|i am solo|plastikmareridt|fra bryggen|krimsaker|funk\.doc|carlinhos brown|viva o cinema
|^matches|coisa de menino|entre fãs|um tanto familiar|operação (?:fronteira|transplante)|legends of the fork|o artista e o amor|nua na rede|bateau mouche|só acontece na
|music box|morte e mistério na|oobah|x-factor|enchufe|beyond belief|vaya semanita|de olho na liga|survivor|big brother|gran hermano|american idol|got talent|shark tank|minuto para|8 out of 10|super humanos|hell’s kitchen|fboy island|fristet|next top model|project runway|fear factor|robinson ekspe|lækker til love|udebane|basketball wives|whose line|dry bar|tosh\.0|osbournes|les anges|nabilla|tahiti quest|friends trip|ieuvs|eva dans|sosies|show must go home|undercover boss|tattoo fixers|case pazzesche|gigolos|ce soir avec|passaporte feminino|buzum|west end|como a magia|minha vida é um circo""".replace("\n", ""), re.I)
_SERIES = re.compile(r"""^(?:vai que cola|tô de graça|a grande família|chapolin|chaves|a vila$|os suburbanos|o dono do lar|o verão que mudou|tapas & beijos|toma lá, dá cá|cosme e damião quase
|choque de cultura - a série|notícias populares$|homens sem lei|angeli - the killer|beavis|mike judge's beavis|yu-gi-oh|tainá e os guardiões|contos do iéti|tuiga|mytikah|pj masks|jacarelvis|recreio do jacarelvis|o diário de mika|os chocolix|tubarão martelo|júlio e verne|iuri & udi|histórias atrás da porta|tuca, o mestre|queimamufa|a caverna de petra
|megalo box|os cavaleiros do zod|kenichi|madan senki|sonic x|pokémon|digimon|naruto|dragon ball|bluey|peppa pig|irmão do jorel|turma da mônica|meu amigãozão|o show da luna|shaun, o carneiro
|edmond and lucy|pac-man|street football|sombras do passado|os outros$|ela era bonita|viola e tambor
|heaven official|phim truyện|телесериал|художественный)""".replace("\n", ""), re.I)
_NUM_T = re.compile(r"\b[TS](\d{1,4})\s*[:.,|-]?\s*(?:e|ep)|\b(?:temporada|season|saison|staffel|stagione|stag\.|temp\.|series?)\s*(\d{1,3})|(\d{1,2})\s?[ªº]\s*temporada|[-–—:|]\s[TS](\d{1,2})$", re.I)
_NUM_E = re.compile(r"\b[TS]\d{1,4}\s*[:.,|-]?\s*(?:ep?\s?\.?|epis\w+)\s*(\d{1,5})(?:\s*E(\d+))?|" + _EPL + r"\s*(\d{1,5})|(?:^|[-–—:|]\s)E(\d{1,5})\b|\b(\d{1,5})\s*сери", re.I)


def codigo(t):
    """'S2 E6' -> 'T02E06'; 'Episode 7' -> 'E07'; '4a Temporada' -> 'T04'."""
    if sem_codigo(t) == t:
        return ""
    a, b = _NUM_T.search(t), _NUM_E.search(t)
    a = next((x for x in a.groups() if x), "") if a else ""
    b = [x for x in b.groups() if x] if b else []
    return ("T%02d" % int(a) if a else "") + "".join("E%02d" % int(x) for x in b)


def _serie(nome):
    """Nome da serie sem o titulo do episodio, para comparar entre canais."""
    n = unicodedata.normalize("NFD", re.split(r": | - ", nome)[0].lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", n).strip()


def canal_de_serie(canal, grupo):
    return not _CANAIS_NAO.match(canal) and (grupo in _GRUPOS or bool(_CANAIS.match(canal)))


def aprende(canal, grupo, titulos):
    """Nomes de series vistos nos canais de serie; valem tambem nos canais de programacao mista."""
    if not canal_de_serie(canal, grupo) or _NOVELA.search(canal):
        return set()
    return {_serie(sem_codigo(t)) for t in titulos if codigo(t) and not _PROGRAMAS.search(t)} - {""}


def com_codigo(novo, original, sub, canal, grupo, conhecidas, dia):
    """Devolve o titulo limpo com ' - T01E02' no fim quando for serie. dia: dia do ano do programa."""
    c = codigo(original) or codigo(sub or "")
    if not c or _PROGRAMAS.search(original) or _PROGRAMAS.search(canal):
        return novo
    e = re.search(r"E(\d+)", c)
    n = int(e[1]) if e else 0
    # programas diarios usam o dia do ano como numero do episodio
    if grupo != "ANIME & TOKUSATSU" and n >= 100 and abs(n - dia) <= 5:
        return novo
    if canal_de_serie(canal, grupo) or (n < 300 and (_SERIES.search(novo) or len(_serie(novo)) > 4 and _serie(novo) in conhecidas)):
        return novo + " - " + c
    return novo


# ---- o nome do canal nao se repete no titulo ----
_COD = re.compile(r"^(?:(.*?)\s*[-–:]\s*)?((?:T\d+)?(?:E\d+)+|T\d+)$")


# o que sobra sem dizer nada sozinho: nesses casos o nome do canal fica
_VAGO = re.compile(r"(?i)^(?:(?:.* - )?24 horas|\W*\d+\W*|(?:ao vivo|live|livestream|en vivo|en directo|directo|news|new|not[ií]cias|noticias|reprise|replay|especial|specials?|show|the series"
                   r"|a s[ée]rie|la serie|best of|hd|highlights|maratona|marathon|compilation|extra|classics?|pluto tv|lt|us|uk|usa|br)\b.{0,3}|[^\w].*|.{1,2})$|^(?-i:[a-zà-ú])")


def _raso(t):
    return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())


def _base(canal):
    base = re.sub(r" - [^-]+$", "", canal) if not re.search(r" - [A-Z]{2}$", canal) else canal[:-5]
    return re.sub(r"(?: \d{1,2}| \(\d{4}\)| Fast)$", "", base, flags=re.I)


def nome_antes(t, canal):
    """'T07E12: Poção Mágica' -> 'Poção Mágica - T07E12'; so o numero -> nome da serie antes dele."""
    m = re.match(r"((?:T\d+)?(?:E\d+)+|T\d+)(?:\s*[:–—-]\s*(.+))?$", t)
    if m:
        return (m[2] or _base(canal)) + " - " + m[1]
    m = re.match(r"(?:Episode|Epis[óo]dio):?\s*(\d+)$", t, re.I)
    if m:
        return "%s - E%02d" % (_base(canal), int(m[1]))
    m = re.match(r"S(\d{1,2}) (\S.+)$", t)
    return "%s - T%02d" % (m[2], int(m[1])) if m else t


def sem_canal(tit, sub, canal):
    """('A Feiticeira - T07E12', 'Poção Mágica', 'A Feiticeira') -> ('Poção Mágica - T07E12', ''). Sem mais nada no titulo, o nome fica."""
    alvo = _raso(_base(canal))
    if len(alvo) < 3:
        return tit, sub
    # corta logo depois do nome do canal, se ali o titulo acaba ou tem um separador
    resto = None
    for m in re.finditer(r"$|\s*[:|]\s+|\s+[-–—|]\s+", tit):
        ini = tit[:m.start()]
        if alvo in (_raso(ini), _raso(re.sub(r"\s+(?:LT|BR|UK|USA|HD)$", "", ini))):
            resto = tit[m.end():].strip()
            break
    if resto is None:
        return tit, sub
    if _raso(sub) == alvo:
        sub = ""
    m = _COD.match(resto)
    nome, cod = (m[1] or "", m[2]) if m else (resto, "")
    if sub and _raso(sub) == _raso(nome):
        nome = ""
    if cod:
        ep = sub or nome
        novo = (nome + ": " if nome and sub else "") + (ep + " - " if ep else "") + cod
    else:
        novo = ": ".join(x for x in (nome, sub) if x)
        if _VAGO.match(novo):
            return tit, sub
    return (novo, "") if re.search(r"\w", novo) else (tit, sub)
