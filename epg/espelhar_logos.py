# Copia para o ramo "logos" as logos hospedadas em sites instaveis.
import hashlib, io, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

ESTAVEIS = re.compile(r"^https?://(i\.imgur\.com|upload\.wikimedia\.org|image\.tmdb\.org|images\.pluto\.tv"
                      r"|raw\.githubusercontent\.com|placehold\.co)/")
pasta = sys.argv[1]


def copiar(url):
    arq = os.path.join(pasta, hashlib.sha1(url.encode()).hexdigest()[:12] + ".png")
    if os.path.exists(arq):
        return None
    try:
        r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "image/*"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(r, timeout=30).read(8000000)))
        im = im.convert("RGBA")
        if im.width < 16 or im.height < 16:
            return url + " pequena"
        im.thumbnail((400, 400))
        im.save(arq)
    except Exception as e:
        return "%s %s" % (url, type(e).__name__)


urls = set()
for l in open("canais.m3u8", encoding="utf-8"):
    m = re.search(r'tvg-logo="(https?://[^"]+)"', l)
    if m and not re.search(r'group-title="(EVENTOS|ADULTO)"', l) and not ESTAVEIS.match(m[1]):
        urls.add(m[1])
with ThreadPoolExecutor(10) as ex:
    falhas = [f for f in ex.map(copiar, sorted(urls)) if f]
print("logos:", len(urls), "| falhas:", len(falhas))
print("\n".join(falhas))
