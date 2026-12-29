# Logos sem fundo quadrado. Percorre a lista principal, trata as logos quadradas e grava pasta/n-nome.png.
#  epg/logos_novas.json e epg/logos_series.json: {canal: endereco oficial}; "@" = so escudo; "!" = limpa sem mexer dentro das letras; "-" = nao mexe
#  ja transparente: so ajusta o tamanho | fundo branco/liso claro: tira o fundo | cor lisa ou foto: vira escudo (redondo ou de cantos curvos)
import io, json, os, re, sys, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"


def baixa(u):
    r = urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%#+,;@!~*'()[]$"), headers={"User-Agent": UA, "Accept": "image/png,image/*;q=0.8"})
    b = urllib.request.urlopen(r, timeout=30).read(9_000_000)
    if b[:400].lstrip().startswith((b"<svg", b"<?xml")):
        import cairosvg
        b = cairosvg.svg2png(bytestring=b, output_width=500)
    im = Image.open(io.BytesIO(b)).convert("RGBA")
    im.thumbnail((500, 500), Image.LANCZOS)
    return im


def borda(a):
    return np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])


def recorta(im):
    a = np.asarray(im)[..., 3] > 12
    if not a.any():
        return im
    y, x = np.where(a.any(1))[0], np.where(a.any(0))[0]
    return im.crop((x[0], y[0], x[-1] + 1, y[-1] + 1))


def escudo(im, cor=None):
    """Recorta em circulo quando o desenho cabe nele; senao, cantos bem curvos."""
    w, h = im.size
    g = 4
    Y, X = np.mgrid[:h, :w]
    fora = ((X - w / 2 + .5) / (w / 2)) ** 2 + ((Y - h / 2 + .5) / (h / 2)) ** 2 > 0.94
    m = Image.new("L", (w * g, h * g), 0)
    d = ImageDraw.Draw(m)
    rgb = np.asarray(im)[..., :3].astype(int)
    if .85 < w / h < 1.18 and cor is not None and (np.abs(rgb - cor).sum(-1) > 70)[fora].mean() < .01:
        d.ellipse((0, 0, w * g - 1, h * g - 1), fill=255)
    else:
        d.rounded_rectangle((0, 0, w * g - 1, h * g - 1), radius=int(min(w, h) * .2 * g), fill=255)
    m = np.asarray(m.resize((w, h), Image.LANCZOS)).astype(int) * np.asarray(im)[..., 3] // 255
    im = im.copy()
    im.putalpha(Image.fromarray(m.astype("uint8")))
    return im


def trata(im, ordem=""):
    a = np.asarray(im).astype(float)
    b = borda(a)
    if (b[:, 3] > 200).mean() <= .9:
        return recorta(im), "ja"
    b = b[b[:, 3] > 200][:, :3]
    cor = np.median(b, 0)
    lisa = (np.abs(b - cor).sum(1) < 60).mean()
    if ordem != "@" and lisa > .8 and cor.min() > 222:
        dist = np.abs(a[..., :3] - cor).max(-1)
        fundo = dist < 26
        rot, n = ndimage.label(fundo)
        ids = set(np.concatenate([rot[0], rot[-1], rot[:, 0], rot[:, -1]])) - {0}
        fora = np.isin(rot, list(ids))
        # miolo de letras (O, A, P...): buraco claro pequeno separado do fundo so por um traco fino
        d = ndimage.distance_transform_edt(~fora)
        lim = max(4, .06 * min(dist.shape))
        for i, f in enumerate(ndimage.find_objects(rot), 1):
            if i in ids or f is None or ordem == "!":
                continue
            c = rot[f] == i
            if c.sum() < .015 * dist.size:
                beira = c & ~ndimage.binary_erosion(c)
                if np.percentile(d[f][beira], 60) <= lim + np.sqrt(c.sum()) * .35:
                    fora[f] |= c
        # sujeira clara solta em volta do desenho
        rs, m = ndimage.label(~fora)
        if m > 1:
            area = ndimage.sum(np.ones_like(rs), rs, range(1, m + 1))
            forte = ndimage.maximum(dist, rs, range(1, m + 1))
            for i in range(m):
                if area[i] < .0012 * dist.size and forte[i] < 75 or area[i] < 4:
                    fora[rs == i + 1] = True
        perto = ndimage.binary_dilation(fora, iterations=3)
        alfa = np.ones(dist.shape)
        faixa = perto & ~fora
        # borda suave: mistura com o fundo vira transparencia
        viz = ndimage.maximum_filter(np.where(fora, 0, dist), 5)
        alfa[faixa] = np.clip(dist[faixa] / np.maximum(viz[faixa], 1), 0, 1)
        alfa[fora] = 0
        c = a[..., :3].copy()
        k = alfa > .02
        c[k] = np.clip((c[k] - cor * (1 - alfa[k])[:, None]) / alfa[k][:, None], 0, 255)
        o = np.dstack([c, alfa * a[..., 3]]).round().astype("uint8")
        vis = (alfa > .5).mean()
        # sobrou desenho escuro/colorido suficiente?
        if vis > .03 and dist[alfa > .5].mean() > 40:
            o = recorta(Image.fromarray(o))
            # so havia uma moldura branca em volta de uma figura quadrada
            if (borda(np.asarray(o))[:, 3] > 200).mean() > .8:
                return escudo(o), "escudo"
            return o, "limpa"
    return escudo(im, cor if lisa > .8 else None), "escudo"


def contorno(im):
    """Desenho escuro some em fundo preto: ganha um contorno claro."""
    a = np.asarray(im).astype(float)
    v = a[..., 3] > 128
    luz = a[..., :3] @ [.3, .59, .11]
    if not v.any() or (luz[v] < 85).mean() < .4:
        return im
    k = max(3, round(max(im.size) * .014))
    g = Image.new("RGBA", (im.width + 4 * k, im.height + 4 * k), (255, 255, 255, 0))
    g.paste(im, (2 * k, 2 * k))
    d = ndimage.distance_transform_edt(np.asarray(g)[..., 3] < 110)
    h = Image.new("RGBA", g.size, (255, 255, 255, 0))
    h.putalpha(Image.fromarray((np.clip(k + .5 - d, 0, 1) * 255).astype("uint8")))
    h.alpha_composite(g)
    return h


def selo(nome):
    """Radio sem logo: escudo redondo com o nome."""
    from PIL import ImageFont
    fonte = "/tmp/letra.ttf"
    if not os.path.exists(fonte):
        b = urllib.request.urlopen("https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Bold.ttf", timeout=30).read()
        open(fonte, "wb").write(b)
    pal = re.sub(r" - [A-Z]{2}$", "", nome.split(" | ")[0]).split()
    cores = ["#c62828", "#1565c0", "#2e7d32", "#6a1b9a", "#ef6c00", "#00838f", "#ad1457", "#37474f"]
    im = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((8, 8, 791, 791), fill="white")
    d.ellipse((32, 32, 767, 767), fill=cores[sum(map(ord, nome)) % 8])
    melhor = 0, [], None
    for q in range(1, min(len(pal), 4) + 1):
        alvo, lin = len(" ".join(pal)) / q, [""]
        for w in pal:
            if lin[-1] and len(lin) < q and len(lin[-1]) + len(w) / 2 > alvo:
                lin.append("")
            lin[-1] = (lin[-1] + " " + w).strip()
        t = 260
        while t > 40:
            f = ImageFont.truetype(fonte, t)
            if all((d.textlength(x, f) / 2) ** 2 + ((abs(i - (len(lin) - 1) / 2) + .5) * t * 1.05) ** 2 < 335 ** 2 for i, x in enumerate(lin)):
                break
            t -= 6
        if t > melhor[0]:
            melhor = t, lin, f
    t, lin, f = melhor
    for i, x in enumerate(lin):
        d.text((400, 400 + (i - (len(lin) - 1) / 2) * t * 1.05), x, fill="white", font=f, anchor="mm")
    return im.resize((400, 400), Image.LANCZOS)


def espn(pasta):
    """ESPN a ESPN 6: mesmo desenho oficial, mesma cor, mesma altura de letra e mesmo tamanho de imagem."""
    B = "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/world-latin-america/espn%s-lam.png"
    L = [recorta(Image.open(io.BytesIO(urllib.request.urlopen(B % (i > 1 and "-%d" % i or ""), timeout=30).read())).convert("RGBA")) for i in range(1, 7)]
    for i, im in enumerate(L, 1):
        a = np.asarray(im)
        a = np.dstack([np.full(a.shape[:2] + (3,), (237, 28, 36), "uint8"), a[..., 3]])
        im = Image.fromarray(a, "RGBA")
        # aproxima o numero da palavra, para a logo ficar maior na tela
        vaos = np.where(~(a[..., 3] > 20).any(0))[0]
        if i > 1 and len(vaos):
            x, y = vaos[0], vaos[-1] + 1
            p, n = im.crop((0, 0, x, im.height)), im.crop((y, 0, im.width, im.height))
            im = Image.new("RGBA", (p.width + 14 + n.width, im.height))
            im.paste(p, (0, 0))
            im.paste(n, (p.width + 14, 0))
        im = im.resize((round(im.width * 130 / im.height), 130), Image.LANCZOS)
        q = Image.new("RGBA", (720, 160))
        q.paste(im, ((720 - im.width) // 2, 15))
        q.save(pasta + "/n-espn%s.png" % (i > 1 and "-%d" % i or ""), optimize=True)


def arq(n):
    n = unicodedata.normalize("NFD", n.lower().replace("+", " mais ")).encode("ascii", "ignore").decode()
    return "n-" + re.sub(r"[^a-z0-9]+", "-", n).strip("-") + ".png"


if __name__ == "__main__":
    pasta, aqui = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
    espn(pasta)
    J = {}
    for f in ("logos_series.json", "logos_novas.json"):
        if os.path.exists(aqui + "/" + f):
            J.update(json.load(open(aqui + "/" + f, encoding="utf-8")))
    lista = urllib.request.urlopen("https://raw.githubusercontent.com/hermens16/h/main/h.m3u8", timeout=60).read().decode("utf-8")
    C = {}
    for l in lista.splitlines():
        if l.startswith("#EXTINF") and not re.search('group-title="(EVENTOS|CÂMERAS AO VIVO|ADULTO)"', l):
            u = re.search('tvg-logo="(http[^"]+)"', l)
            if u and "/guia/logos/n-" not in u[1]:
                C.setdefault(l[l.rindex('",') + 2:].strip(), u[1])
    # radios.txt: nome;link;logo ("T" = escudo com o nome). So faz as que ainda nao tem arquivo.
    RAD = {}
    if os.path.exists(aqui + "/radios.txt"):
        for l in open(aqui + "/radios.txt", encoding="utf-8"):
            if l.count(";") >= 2:
                n, u = l.strip().split(";", 1)
                RAD[n] = u.rsplit(";", 1)[1]
    C.update({n: u for n, u in RAD.items() if u == "T" or not os.path.exists(pasta + "/" + arq(n))})

    def um(x):
        n, u = x
        if u == "T":
            selo(n).save(pasta + "/" + arq(n), optimize=True)
            return n, "selo"
        o = J.get(n, "")
        if o == "-":
            return n, "ja"
        oficial = o.startswith("http") or n in RAD
        r = n, "?"
        for t in range(3):
            try:
                im, modo = trata(baixa(o or u if oficial else u), "" if oficial else o)
                if n in RAD and max(im.size) < 60:
                    raise ValueError("pequena")
                if modo == "ja" and not oficial:
                    return n, "ja"
                im.thumbnail((400, 400), Image.LANCZOS)
                if modo != "escudo":
                    im = contorno(im)
                im.save(pasta + "/" + arq(n), optimize=True)
                return n, "oficial" if oficial else modo
            except Exception as e:
                r = n, "FALHOU %s %s" % (type(e).__name__, getattr(e, "code", ""))
        if n in RAD:
            selo(n).save(pasta + "/" + arq(n), optimize=True)
            return n, "selo no lugar: " + r[1]
        return r
    if RAD:
        selo("a")
    with ThreadPoolExecutor(8) as ex:
        R = dict(ex.map(um, C.items()))
    antes = json.load(open(pasta + "/n-registro.json", encoding="utf-8")) if os.path.exists(pasta + "/n-registro.json") else {}
    antes.update({n: [m, arq(n)] for n, m in R.items() if m != "ja"})
    json.dump(antes, open(pasta + "/n-registro.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print({m: sum(v == m for v in R.values()) for m in set(R.values())})
