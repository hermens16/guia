# Revisao, segunda parte. Uso: revisao2.py fontes|quadros|figuras pasta
import asyncio, collections, hashlib, io, json, os, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
modo, pasta = sys.argv[1], sys.argv[2]
REV = json.load(open(AQUI + "/revisao2.json", encoding="utf-8"))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"
T = open("canais.m3u8", encoding="utf-8").read().split("\n")
URL = {a[a.rindex('",') + 2:].strip(): b.strip() for a, b in zip(T, T[1:]) if a.startswith("#EXTINF")}


async def paginas(itens, fn):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        sem = asyncio.Semaphore(6)

        async def um(x):
            async with sem:
                c = await b.new_context(user_agent=UA, locale="pt-BR", ignore_https_errors=True)
                try:
                    return await asyncio.wait_for(fn(c, *x), 170)
                except Exception as e:
                    return [x[0], type(e).__name__]
                finally:
                    await c.close()
        r = await asyncio.gather(*[um(x) for x in itens])
        await b.close()
        return r


async def fonte(c, nome, urls):
    ach, notas = set(), []
    c.on("request", lambda r: ach.add(r.url) if re.search(r"\.m3u8(\?|$)", r.url) else None)
    fila, vis = list(urls), set()
    while fila and len(vis) < 6:
        u = fila.pop(0)
        if u in vis:
            continue
        vis.add(u)
        pg = await c.new_page()
        try:
            await pg.goto(u, timeout=20000, wait_until="domcontentloaded")
            await pg.wait_for_timeout(5000)
            h = await pg.content()
            for f in pg.frames[1:8]:
                try:
                    h += await f.content()
                except Exception:
                    pass
            ach |= set(re.findall(r"https?:(?:\\?/){2}[^\"'<>\s\\]+(?:\\?/[^\"'<>\s\\]+)*\.m3u8[^\"'<>\s\\]*", h))
            notas.append("%s ok %s" % (pg.url[:100], (await pg.title())[:60]))
            if len(vis) == 1:
                hs = await pg.evaluate("[...document.querySelectorAll('a[href]')].map(a=>[a.href,(a.innerText||'').slice(0,40)])")
                fila += list(dict.fromkeys(k for k, r in hs if re.search(r"ao.?vivo|live|assist|player|tv.?online|en.?vivo", k + " " + r, re.I) and k.startswith("http") and not re.search("youtube|facebook|instagram|twitter|whatsapp|tiktok", k)))[:3]
        except Exception as e:
            notas.append("%s X %s" % (u[:80], type(e).__name__))
        await pg.close()
    return [nome, notas, sorted(x.replace("\\/", "/") for x in ach)]


async def icone(c, nome, urls):
    notas = []
    for k, u in enumerate(urls):
        pg = await c.new_page()
        try:
            await pg.goto(u, timeout=20000, wait_until="domcontentloaded")
            await pg.wait_for_timeout(3500)
            await pg.screenshot(path="%s/pag_%s_%d.png" % (pasta, re.sub(r"\W+", "_", nome), k), clip={"x": 0, "y": 0, "width": 900, "height": 420})
            im = await pg.evaluate("""[...document.querySelectorAll('link[rel*=icon],meta[property="og:image"],img')].map(e=>[e.tagName,e.href||e.content||e.src,e.alt||'',e.naturalWidth||0]).filter(x=>x[1]&&(x[0]!='IMG'||/logo|brand/i.test(x[1]+x[2]))).slice(0,12)""")
            notas.append([pg.url[:100], (await pg.title())[:60], im])
        except Exception as e:
            notas.append([u, type(e).__name__])
        await pg.close()
    return [nome, notas]

if modo == "fontes":
    r = asyncio.run(paginas(REV["fontes"], fonte))
    ns = {"__name__": "v"}
    src = open(AQUI + "/verificar_links.py", encoding="utf-8").read()
    exec(src[:src.index("pasta = sys.argv[1]")], ns)

    def tst(u):
        try:
            return ns["testar"](u) or "ok"
        except Exception as e:
            return "%s %s" % (type(e).__name__, getattr(e, "code", ""))
    for x in r:
        if len(x) == 3:
            x[2] = [[u, tst(u)] for u in x[2][:8]]
    json.dump(r, open(pasta + "/fontes.json", "w"), ensure_ascii=False, indent=0)
    r = asyncio.run(paginas(REV["icones"], icone))
    json.dump(r, open(pasta + "/icones2.json", "w"), ensure_ascii=False, indent=0)
elif modo == "quadros":
    def q(n):
        a = re.sub(r"\W+", "_", n)
        for k in range(3):
            subprocess.run(["ffmpeg", "-loglevel", "error", "-user_agent", UA, "-y", "-i", URL[n], "-ss", str(k * 14), "-frames:v", "1", "-vf", "scale=960:-1", "%s/q_%s_%d.jpg" % (pasta, a, k)], timeout=100)
    with ThreadPoolExecutor(5) as ex:
        for n, f in [(n, ex.submit(q, n)) for n in REV["quadros"]]:
            try:
                f.result()
            except Exception as e:
                print(n, type(e).__name__)
else:
    # copia as logos escolhidas e as da Wikimedia (que limita acessos) para o ramo "logos"
    from PIL import Image
    pares = {re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFD", n.lower()).encode("ascii", "ignore").decode()).strip("-") + ".png": u for n, u in REV["figuras"].items()}
    for l in T:
        m = re.search(r'tvg-logo="(https?://upload\.wikimedia\.org/[^"]+)"', l)
        if m:
            pares[hashlib.sha1(m[1].encode()).hexdigest()[:12] + ".png"] = m[1]
    ruins = []
    for a, u in pares.items():
        d = pasta + "/" + a
        if os.path.exists(d) and "wikimedia" in u:
            continue
        for t in range(4):
            try:
                r = urllib.request.Request(u if u.startswith("data:") else urllib.parse.quote(u, safe=":/?&=%#+,;@!~*'()[]$"), headers={"User-Agent": "guia-epg-logos/1.0 (https://github.com/hermens16/guia)" if "wikimedia" in u else UA})
                b = urllib.request.urlopen(r, timeout=30).read(9000000)
                if b[:400].lstrip().startswith((b"<svg", b"<?xml")):
                    import cairosvg
                    b = cairosvg.svg2png(bytestring=b, output_width=400)
                im = Image.open(io.BytesIO(b)).convert("RGBA")
                im.thumbnail((400, 400))
                im.save(d)
                break
            except Exception as e:
                er = "%s %s" % (type(e).__name__, getattr(e, "code", ""))
                time.sleep(20 if "429" in er else 1)
        else:
            ruins.append("%s %s %s" % (a, u, er))
        if "wikimedia" in u:
            time.sleep(0.7)
    print(len(pares), "figuras;", len(ruins), "falhas")
    open(pasta + "/falhas.txt", "w", encoding="utf-8").write("\n".join(ruins))
