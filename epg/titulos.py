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
