"""Crea un link corto (is.gd) per scaricare l'APK sulla TV con Downloader."""
import requests

LONG = "https://github.com/robertoermanni-hue/cine-libero/releases/download/app/cinelibero.apk"
for name in ["cinelibero", "cinelibero1", "cineliberotv", "cinelib"]:
    r = requests.get("https://is.gd/create.php", params={"format": "simple", "url": LONG, "shorturl": name}, timeout=20)
    print(name, r.status_code, r.text.strip())
    if r.status_code == 200 and r.text.startswith("https://"):
        short = r.text.strip()
        chk = requests.get(short, allow_redirects=False, timeout=20)
        print("verifica:", chk.status_code, chk.headers.get("Location"))
        break
