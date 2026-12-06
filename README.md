# Askhat Aushet — personal website (TSIS #01, Software Engineering, KBTU)

Static three-language personal site (Kazakh / Russian / English) for the
"Vibe-Coded Personal Website" assignment. No backend, no database, no cookies.

## Structure
```
content/     kk.json ru.json en.json   — all text, one file per language (same keys)
src/         style.css main.js          — presentation and progressive-enhancement JS
public/      index.html 404.html .htaccess assets/favicon.svg — copied as-is
build.py     generator: content + template -> dist/
dist/        build output — upload THIS folder's contents to InfinityFree htdocs/
```

## Commands
```
python3 build.py                        # build dist/ (fails if translations differ in structure)
python3 -m http.server 8000 -d dist     # preview at http://localhost:8000
```

## Deploy (InfinityFree)
1. Create a free account and a free subdomain (e.g. `yourname.freedev.app`).
2. Set `BASE_URL` in `build.py` to the subdomain, rebuild.
3. Upload the contents of `dist/` into `htdocs/` via File Manager or FTP.
4. Enable the free SSL certificate in the panel, then uncomment the HTTPS block in `.htaccess`.
5. Check `/kk/`, `/ru/`, `/en/` on desktop and phone over HTTPS.

## Language switching
Each language is a separate folder with identical structure and `<html lang>`.
The switcher links to `../<lang>/` and keeps the current `#section`; the choice is
remembered in localStorage. The root `index.html` picks a saved or browser language
(default `ru`), with plain links as a no-JS fallback.

## Licenses
Code: MIT (see LICENSE). Icons: GitHub mark and Telegram logo paths are used only
as links to those services, per their brand guidelines. No third-party libraries,
fonts or images are bundled.
