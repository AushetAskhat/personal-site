#!/usr/bin/env python3
"""Automated checks for the built site (dist/).

Starts a local server that mimics the production .htaccess (security headers, 404 page),
runs Playwright (Chromium) checks and axe-core accessibility scan, writes tests/results.json.
Usage: python3 tests/run_tests.py [path/to/axe.min.js]
"""
import asyncio, json, sys, threading, http.server, functools, re
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
AXE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
PORT = 8799
BASE = f"http://localhost:{PORT}"
LANGS = ["kk", "ru", "en"]
CSP = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'self'; base-uri 'self'; form-action 'none'"


class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code == 404:
            body = (DIST / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().send_error(code, message, explain)

    def log_message(self, *a):
        pass


results = []


def rec(tid, name, req, ok, evidence):
    results.append({"id": tid, "name": name, "req": req, "result": "PASS" if ok else "FAIL", "evidence": evidence})
    print(("PASS " if ok else "FAIL ") + tid, name, "—", evidence)


async def main():
    srv = http.server.ThreadingHTTPServer(("localhost", PORT), functools.partial(H, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()

        # T01 root redirect by browser language
        got = {}
        for loc, want in [("kk-KZ", "kk"), ("en-US", "en"), ("ru-RU", "ru"), ("de-DE", "ru")]:
            ctx = await b.new_context(locale=loc)
            pg = await ctx.new_page()
            await pg.goto(BASE + "/")
            await pg.wait_for_url(re.compile(r"/(kk|ru|en)/"))
            got[loc] = pg.url.rstrip("/").split("/")[-1]
            await ctx.close()
        rec("TC-01", "Root URL redirects to browser language (default ru)", "FR-02",
            got == {"kk-KZ": "kk", "en-US": "en", "ru-RU": "ru", "de-DE": "ru"}, json.dumps(got))

        ctx = await b.new_context(viewport={"width": 1366, "height": 900})
        pg = await ctx.new_page()
        errors = []
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))

        meta = {}
        nav_ok, sw_ok, h_ok, kz_chars = True, True, True, ""
        for l in LANGS:
            r = await pg.goto(f"{BASE}/{l}/")
            info = await pg.evaluate("""() => ({
              lang: document.documentElement.lang,
              charset: document.characterSet,
              title: document.title,
              desc: (document.querySelector('meta[name=description]')||{}).content || '',
              navBroken: [...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href').slice(1)).filter(id=>id && !document.getElementById(id)),
              switcher: [...document.querySelectorAll('.lang a')].map(a=>[a.dataset.lang, a.getAttribute('aria-current')]),
              h1: document.querySelectorAll('h1').length,
              h2: document.querySelectorAll('h2').length,
              text: document.body.innerText
            })""")
            meta[l] = info
            if info["navBroken"]:
                nav_ok = False
            cur = [x[0] for x in info["switcher"] if x[1] == "true"]
            if [x[0] for x in info["switcher"]] != LANGS or cur != [l]:
                sw_ok = False
            if info["h1"] != 1 or info["h2"] < 6:
                h_ok = False
            if l == "kk":
                kz_chars = "".join(sorted(set(c for c in info["text"] if c in "әғқңөұүһіӘҒҚҢӨҰҮҺІ")))

        rec("TC-02", "Correct <html lang> and UTF-8 on every language page", "NFR-06",
            all(meta[l]["lang"] == l and meta[l]["charset"] == "UTF-8" for l in LANGS),
            ", ".join(f'{l}: lang={meta[l]["lang"]} {meta[l]["charset"]}' for l in LANGS))
        titles = [meta[l]["title"] for l in LANGS]
        rec("TC-03", "Each language has its own translated title and description", "FR-03",
            len(set(titles)) == 3 and all(meta[l]["desc"] for l in LANGS), " | ".join(titles))
        rec("TC-04", "Language switcher present on every page, current language marked", "FR-02",
            sw_ok, "; ".join(f'{l}: {meta[l]["switcher"]}' for l in LANGS))
        rec("TC-05", "All in-page navigation links point to existing sections", "FR-01",
            nav_ok, "broken: " + str({l: meta[l]["navBroken"] for l in LANGS}))
        rec("TC-06", "Kazakh-specific letters render on the kk page", "NFR-06",
            len(kz_chars) >= 6, f"found: {kz_chars}")
        rec("TC-07", "Heading structure: one h1 and a h2 per section", "NFR-03",
            h_ok, ", ".join(f'{l}: h1={meta[l]["h1"]} h2={meta[l]["h2"]}' for l in LANGS))

        # TC-08 switcher keeps section
        await pg.goto(f"{BASE}/ru/#projects")
        await pg.click('.lang a[data-lang="en"]')
        await pg.wait_for_url("**/en/**")
        rec("TC-08", "Switching language keeps the current section (#projects)", "FR-02",
            pg.url.endswith("/en/#projects"), pg.url.replace(BASE, ""))

        # TC-09 external links
        links = await pg.evaluate("""() => [...document.querySelectorAll('a[target=_blank]')].map(a=>[a.href, a.rel])""")
        ext = [a for a in links]
        ok = all(h.startswith("https://") and "noopener" in r and "noreferrer" in r for h, r in ext) and \
             all(re.match(r"https://(github\.com/AushetAskhat|t\.me/a_aushet)", h) for h, _ in ext)
        rec("TC-09", "External links use HTTPS, open safely (noopener noreferrer), point to own profiles", "NFR-05",
            ok, f"{len(ext)} links: " + ", ".join(sorted(set(h for h, _ in ext))))

        # TC-10 responsive widths
        widths = {}
        for w in [320, 360, 390, 768, 1024, 1366, 1920]:
            await pg.set_viewport_size({"width": w, "height": 800})
            await pg.goto(f"{BASE}/kk/")
            widths[w] = await pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        rec("TC-10", "No horizontal scrolling from 320px to 1920px", "NFR-01", all(widths.values()), json.dumps(widths))

        # TC-11 mobile menu
        mctx = await b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                   user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1")
        mp = await mctx.new_page()
        await mp.goto(f"{BASE}/ru/")
        vis0 = await mp.is_visible("#site-nav a[href='#projects']")
        await mp.click(".menu-btn")
        exp1 = await mp.get_attribute(".menu-btn", "aria-expanded")
        vis1 = await mp.is_visible("#site-nav a[href='#projects']")
        await mp.keyboard.press("Escape")
        exp2 = await mp.get_attribute(".menu-btn", "aria-expanded")
        await mp.click(".menu-btn")
        await mp.click("#site-nav a[href='#projects']")
        await mp.wait_for_timeout(600)
        exp3 = await mp.get_attribute(".menu-btn", "aria-expanded")
        rec("TC-11", "Mobile menu opens, closes with Esc and after choosing a link", "FR-01, NFR-01",
            (not vis0) and exp1 == "true" and vis1 and exp2 == "false" and exp3 == "false",
            f"hidden at start={not vis0}, open aria-expanded={exp1}, after Esc={exp2}, after link={exp3}")
        await mctx.close()

        # TC-12 keyboard: skip link
        await pg.set_viewport_size({"width": 1366, "height": 900})
        await pg.goto(f"{BASE}/en/")
        await pg.keyboard.press("Tab")
        f = await pg.evaluate("[document.activeElement.className, document.activeElement.getAttribute('href'), getComputedStyle(document.activeElement).top]")
        rec("TC-12", "First Tab focuses a visible 'Skip to content' link targeting #main", "NFR-03",
            f[0] == "skip" and f[1] == "#main" and f[2] != "-100px", str(f))

        # TC-13 axe-core
        if AXE and AXE.exists():
            viol = {}
            actx = await b.new_context(bypass_csp=True)  # test-only: lets axe be injected
            ap = await actx.new_page()
            for l in LANGS:
                await ap.goto(f"{BASE}/{l}/")
                await ap.evaluate("document.querySelectorAll('.reveal').forEach(e=>e.classList.add('shown'))")
                await ap.wait_for_timeout(800)
                await ap.add_script_tag(content=AXE.read_text())
                res = await ap.evaluate("async () => (await axe.run(document, {runOnly: ['wcag2a','wcag2aa']})).violations.map(v=>v.id+':'+v.nodes.length)")
                viol[l] = res
            await actx.close()
            rec("TC-13", "axe-core WCAG 2 A/AA scan: no violations", "NFR-03",
                all(not v for v in viol.values()), json.dumps(viol))

        # TC-14 404
        r = await pg.goto(f"{BASE}/no-such-page/")
        t = await pg.title()
        rec("TC-14", "Unknown URL returns HTTP 404 with a three-language error page", "NFR-07",
            r.status == 404 and "404" in t, f"status={r.status}, title={t}")

        # TC-15 no console errors under strict CSP (clear the expected 404 from TC-14 first)
        errors.clear()
        for l in LANGS:
            await pg.goto(f"{BASE}/{l}/")
        await pg.goto(BASE + "/")
        await pg.wait_for_timeout(500)
        rec("TC-15", "No JavaScript/console errors (incl. CSP violations) on all pages", "NFR-07",
            not errors, f"errors: {errors[:3]}")

        # TC-16 works without JavaScript
        nctx = await b.new_context(java_script_enabled=False)
        np_ = await nctx.new_page()
        await np_.goto(f"{BASE}/ru/")
        op = await np_.evaluate("getComputedStyle(document.querySelector('.reveal')).opacity")
        vis = await np_.is_visible("text=CourseLibrary")
        await np_.goto(BASE + "/")
        root_links = await np_.locator("a[href$='/']").count()
        rec("TC-16", "Content readable with JavaScript disabled; root page offers language links", "NFR-07",
            op == "1" and vis and root_links == 3, f"reveal opacity={op}, project visible={vis}, root links={root_links}")
        await nctx.close()

        # TC-17 reduced motion
        rctx = await b.new_context(reduced_motion="reduce")
        rp = await rctx.new_page()
        await rp.goto(f"{BASE}/en/")
        op = await rp.evaluate("getComputedStyle(document.querySelectorAll('.reveal')[5]).opacity")
        rec("TC-17", "prefers-reduced-motion: content shown without animation", "NFR-03", op == "1", f"opacity={op}")
        await rctx.close()

        # TC-18 privacy scan
        bad = {}
        pats = {"phone": r"\+?7[\s(-]*7\d{2}", "birth date": r"2007|02\.06|2 июня|June 2", "email (other than contact)": r"(?!aushetaskhat@gmail\.com)\b[\w.+-]+@[a-z0-9-]+\.[a-z]{2,}", "grade/GPA": r"GPA|\b[A-D][+-]\s|\d\d,\d\d"}
        for l in LANGS:
            html = (DIST / l / "index.html").read_text(encoding="utf-8")
            txt = re.sub(r"<[^>]+>", " ", html)
            for k, rx in pats.items():
                if re.search(rx, txt):
                    bad.setdefault(l, []).append(k)
        cookies = await ctx.cookies()
        rec("TC-18", "No private data (phone, birth date, email, grades) published; no cookies set", "NFR-04, FR-08",
            not bad and not cookies, f"matches={bad}, cookies={len(cookies)}")

        # TC-19 assets
        missing = []
        for l in LANGS:
            reqs = []
            pg.on("response", lambda r: reqs.append((r.url, r.status)))
            await pg.goto(f"{BASE}/{l}/")
            missing += [u for u, s in reqs if s >= 400]
        rec("TC-19", "All local assets (CSS, JS, favicon) load with HTTP 200", "NFR-07", not missing, f"failed: {missing}")

        # TC-20 required content present in every language
        need = {"kk": ["KBTU", "33", "Ақпараттық жүйелер", "ICPC", "Python"],
                "ru": ["KBTU", "33", "Информационные системы", "ICPC", "Python"],
                "en": ["KBTU", "33", "Information Systems", "ICPC", "Python"]}
        miss = {}
        for l in LANGS:
            await pg.goto(f"{BASE}/{l}/")
            txt = await pg.evaluate("document.body.innerText")
            ids = await pg.evaluate("[...document.querySelectorAll('main section[id]')].map(s=>s.id)")
            m = [w for w in need[l] if w not in txt]
            if ids != ["about", "education", "subjects", "activities", "projects", "plans", "contact"]:
                m.append("sections:" + ",".join(ids))
            if m:
                miss[l] = m
        rec("TC-20", "Required content (education, major, school, achievements, projects) and 7 sections in all languages", "FR-04..FR-07",
            not miss, f"missing={miss}")

        # TC-21 mail form: validation messages and generated mailto (no server request)
        fr = {}
        for l in LANGS:
            await pg.goto(f"{BASE}/{l}/#contact")
            await pg.click(".mail-form button[type=submit]")
            inv = await pg.get_attribute("#f-name", "aria-invalid")
            err = await pg.text_content("#f-name-err")
            await pg.fill("#f-name", "Test User")
            await pg.fill("#f-message", "Hello, this is a test message.")
            reqs = []
            pg.on("request", lambda r: reqs.append(r.url) if r.method == "POST" else None)
            try:
                await pg.click(".mail-form button[type=submit]")
            except Exception:
                pass
            await pg.wait_for_timeout(300)
            url = await pg.evaluate("document.querySelector('.mail-form') ? document.querySelector('.mail-form').dataset.lastMailto : ''")
            fr[l] = dict(invalid=inv, err=bool(err), mailto=(url or "")[:60], posts=len(reqs))
        ok = all(v["invalid"] == "true" and v["err"] and v["mailto"].startswith("mailto:aushetaskhat@gmail.com?subject=") and v["posts"] == 0 for v in fr.values())
        rec("TC-21", "Mail form: translated validation errors, then opens mailto: with prefilled email; no data sent to a server", "FR-12, NFR-04",
            ok, json.dumps(fr, ensure_ascii=False))

        # TC-22 photo or fallback avatar has an accessible name
        ph = await pg.evaluate("(() => { const p=document.querySelector('.photo'); return p ? [p.tagName, p.getAttribute('alt') || p.getAttribute('aria-label')] : null })()")
        rec("TC-22", "Profile photo (or initials fallback) present with translated text alternative", "FR-04, NFR-03",
            bool(ph and ph[1]), str(ph))

        await b.close()
    srv.shutdown()
    (ROOT / "tests" / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{sum(r['result']=='PASS' for r in results)}/{len(results)} passed")


asyncio.run(main())
