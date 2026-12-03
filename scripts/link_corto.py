"""Verifica i link corti verso l'APK e ne crea di alternativi."""
import requests

LONG = "https://github.com/robertoermanni-hue/cine-libero/releases/download/app/cinelibero.apk"
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) Downloader"}
r = requests.get("https://is.gd/cinelibero", allow_redirects=False, headers=UA, timeout=20)
print("is.gd/cinelibero ->", r.status_code, r.headers.get("Location"), r.text[:120].replace("\n", " "))

# alternativa: TinyURL con alias
r = requests.get("https://tinyurl.com/api-create.php", params={"url": LONG, "alias": "cinelibero"}, timeout=20)
print("tinyurl create:", r.status_code, r.text.strip()[:120])
for u in ["https://tinyurl.com/cinelibero"]:
    c = requests.get(u, allow_redirects=False, headers=UA, timeout=20)
    print(u, "->", c.status_code, c.headers.get("Location"))
