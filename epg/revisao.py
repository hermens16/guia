# Revisao geral: logos, links e grades de sites que so aparecem com navegador. Uso: revisao.py logos|links|sites N TOTAL pasta
import collections, io, json, os, re, sys, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36", "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"}
modo, pasta = sys.argv[1], sys.argv[-1]
REV = json.load(open(AQUI + "/revisao.json", encoding="utf-8"))
T = open("canais.m3u8", encoding="utf-8").read().split("\n")
CAN = []
for a, b in zip(T, T[1:]):
    if a.startswith("#EXTINF"):
        CAN.append((a[a.rindex('",') + 2:].strip(), re.search('group-title="([^"]*)"', a)[1], (re.search('tvg-logo="([^"]*)"', a) or ["", ""])[1], b.strip()))


def pega(u, n=6000000):
    r = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%#+,;@!~*'()[]$"), headers=UA), timeout=20)
    with r:
        return r.geturl(), r.headers.get("Content-Type", ""), r.read(n)


def cor(b):
    from PIL import Image
    im = Image.open(io.BytesIO(b)).convert("RGBA")
    c = collections.Counter(im.resize((48, 48)).getdata()).most_common(1)[0]
    return im.size, c[0], round(c[1] / 2304, 2)


def logos():
    L = collections.defaultdict(list)
    for n, g, l, _ in CAN:
        L[l].append(n)

    def um(l):
        e = ""
        for _ in range(2):
            try:
                _, t, b = pega(l)
                if b[:300].lstrip().startswith((b"<svg", b"<?xml")):
                    return l, "ok", "svg"
                return l, "ok", str(cor(b))
            except Exception as x:
                e = "%s %s" % (type(x).__name__, getattr(x, "code", ""))
        return l, "ERRO", e
    with ThreadPoolExecutor(24) as ex, open(pasta + "/logos.txt", "w", encoding="utf-8") as f:
        for l, s, e in ex.map(um, L):
            f.write("%s\t%s\t%s\t%s\n" % (s, e, l, " | ".join(L[l][:6])))
    # figuras candidatas nos sites oficiais dos canais sem logo
    os.makedirs(pasta + "/img", exist_ok=True)

    def ic(x):
        nome, urls = x
        r = []
        for u in urls:
            if re.search(r"\.(png|jpe?g|webp|svg)(\?|$)", u):
                r.append(u)
                continue
            for p in ("https://www.", "https://"):
                try:
                    fim, _, b = pega(u if u.startswith("http") else p + u)
                except Exception:
                    continue
                h = b.decode("utf-8", "replace")
                a = re.findall(r'(?i)<link[^>]*rel="[^"]*apple-touch-icon[^"]*"[^>]*href="([^"]+)"', h) + re.findall(r'(?i)<meta[^>]*property="og:image"[^>]*content="([^"]+)"', h)
                a += [m for m in re.findall(r'(?i)<img[^>]*?src="([^"]+)"', h) if re.search("logo", m, re.I)][:3]
                a += re.findall(r'(?i)<link[^>]*href="([^"]+)"[^>]*rel="[^"]*icon[^"]*"', h)[:2] + re.findall(r'(?i)<link[^>]*rel="[^"]*icon[^"]*"[^>]*href="([^"]+)"', h)[:2]
                r += [urllib.parse.urljoin(fim, m.replace("&amp;", "&")) for m in a]
                break
        o = []
        for k, u in enumerate(dict.fromkeys(r)):
            try:
                _, t, b = pega(u)
                s = cor(b)
                fn = re.sub(r"\W+", "_", nome) + "_%d" % k
                from PIL import Image
                im = Image.open(io.BytesIO(b)).convert("RGBA")
                im.thumbnail((200, 200))
                im.save(pasta + "/img/" + fn + ".png")
                o.append((u, s[0], fn))
            except Exception as e:
                o.append((u, type(e).__name__, ""))
        return nome, o
    with ThreadPoolExecutor(12) as ex:
        json.dump(list(ex.map(ic, REV["icones"].items())), open(pasta + "/icones.json", "w"), ensure_ascii=False, indent=0)


def links():
    import subprocess
    sys.argv = ["x", pasta]
    src = open(AQUI + "/verificar_links.py", encoding="utf-8").read()
    ns = {"__name__": "v"}
    exec(src[:src.index("pasta = sys.argv[1]")], ns)
    PAINEL = ns["PAINEL"]
    c = [(g, n, u) for n, g, _, u in CAN if u.startswith("http") and not PAINEL.search(u) and g != "EVENTOS"]
    with ThreadPoolExecutor(30) as ex:
        res = list(ex.map(ns["tentar"], c))
    ruins = [(x, m) for x, m in res if m]
    subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/iptv-org/iptv", "/tmp/iptv"])
    sm = lambda x: re.sub(r"[^a-z0-9+]", "", unicodedata.normalize("NFD", x.lower()).encode("ascii", "ignore").decode())
    A = collections.defaultdict(list)
    for fn in os.listdir("/tmp/iptv/streams"):
        L = open("/tmp/iptv/streams/" + fn, encoding="utf-8").read().split("\n")
        i = 0
        while i < len(L):
            if L[i].startswith("#EXTINF"):
                k = i + 1
                op = []
                while k < len(L) and L[k].startswith("#"):
                    op.append(L[k]); k += 1
                n = re.sub(r"\s*[\[(].*$", "", L[i].rsplit(",", 1)[1])
                if k < len(L) and not op:
                    A[sm(n)].append((fn, L[i].rsplit(",", 1)[1], L[k].strip()))
                i = k
            i += 1

    def alt(x):
        (g, n, u), m = x
        b = sm(re.sub(r" - ([A-Z]{2})$", "", n.rsplit(" - ", 1)[0]))
        o = []
        for fn, nn, uu in A.get(b, [])[:8]:
            if uu != u:
                try:
                    e = ns["testar"](uu)
                except Exception as z:
                    e = "%s %s" % (type(z).__name__, getattr(z, "code", ""))
                o.append([fn, nn, uu, e or "ok"])
        return [g, n, u, m, o]
    with ThreadPoolExecutor(20) as ex:
        json.dump({"testados": len(c), "ruins": list(ex.map(alt, ruins))}, open(pasta + "/links.json", "w"), ensure_ascii=False, indent=0)


def sites():
    import asyncio
    from playwright.async_api import async_playwright
    from leitor import grade
    n, tot = int(sys.argv[2]), int(sys.argv[3])
    L = REV["sites"][n::tot]
    HORA = re.compile(r"(?<![\d:])(?:[01]?\d|2[0-3])[:hH.][0-5]\d(?!\d)")
    LK = re.compile(r"program|grade|schedule|guia|palinsest|horario|parrilla|guide|grille|ramow|musor|yayin|emis|raspored|gids|orar|epg|cartelera|tv-?listing|جدول|برنامج|편성", re.I)
    out = open(pasta + "/sites_%d.txt" % n, "w", encoding="utf-8")

    async def main():
        async with async_playwright() as p:
            b = await p.chromium.launch()
            sem = asyncio.Semaphore(7)

            async def um(x):
                nome, urls = x
                async with sem:
                    c = await b.new_context(user_agent=UA["User-Agent"], locale="pt-BR", ignore_https_errors=True, viewport={"width": 1400, "height": 3000})
                    await c.route(re.compile(r"\.(mp4|m3u8|ts|woff2?|ttf|jpe?g|png|webp|gif)(\?|$)"), lambda r: r.abort())
                    vis, fila, notas, ach = set(), list(urls), [], []
                    try:
                        while fila and len(vis) < 6 and not ach:
                            u = fila.pop(0)
                            if u.rstrip("/") in vis:
                                continue
                            vis.add(u.rstrip("/"))
                            pg = await c.new_page()
                            try:
                                await pg.goto(u, timeout=20000, wait_until="domcontentloaded")
                                await pg.wait_for_timeout(4000)
                                t = await pg.evaluate("document.body.innerText")
                                for fr in pg.frames[1:6]:
                                    try:
                                        t += "\n" + await fr.evaluate("document.body.innerText")
                                    except Exception:
                                        pass
                                h = len(HORA.findall(t))
                                linhas = [re.sub(r"\s+", " ", l).strip() for l in t.split("\n") if l.strip()]
                                g, m = grade(linhas, 4) if h >= 6 else ({}, "")
                                notas.append("%s %d %s" % (pg.url[:120], h, m))
                                if h >= 10:
                                    ach.append((bool(g), pg.url, m, linhas)) if g or h >= 14 else None
                                if len(vis) == 1 or not ach:
                                    hs = await pg.evaluate("[...document.querySelectorAll('a[href]')].map(a=>[a.href,(a.innerText||'').slice(0,60)])")
                                    dom = ".".join(urllib.parse.urlparse(pg.url).netloc.split(".")[-2:])
                                    novos = [k for k, r in hs if k.startswith("http") and dom in urllib.parse.urlparse(k).netloc and (LK.search(urllib.parse.urlparse(k).path) or LK.search(r)) and k.rstrip("/") not in vis]
                                    novos.sort(key=lambda k: (not re.search("schedule|palinsest|programac|horario|ramow|guide|gids|raspored|musor|grille|parrilla|programme", k, re.I), len(k)))
                                    fila = (list(dict.fromkeys(novos))[:4] if len(vis) == 1 else []) + fila
                            except Exception as e:
                                notas.append("%s X %s" % (u[:100], type(e).__name__))
                            finally:
                                await pg.close()
                    finally:
                        await c.close()
                    s = "\n@@@ %s\n" % nome + "".join("  - %s\n" % k for k in notas)
                    for ok, u, m, li in ach:
                        s += "=== %s %s %s\n%s\n" % ("GRADE" if ok else "talvez", m, u, "\n".join(li)[:12000])
                    out.write(s)
                    out.flush()

            async def seguro(x):
                try:
                    await asyncio.wait_for(um(x), 150)
                except Exception as e:
                    out.write("\n@@@ %s\n  - falhou %s\n" % (x[0], type(e).__name__))
            await asyncio.gather(*[seguro(x) for x in L])
            await b.close()
    asyncio.run(main())


{"logos": logos, "links": links, "sites": sites}[modo]()
