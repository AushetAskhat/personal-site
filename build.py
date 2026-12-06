#!/usr/bin/env python3
"""Static site generator: content/<lang>.json + this template -> dist/<lang>/index.html.

Usage: python3 build.py
Content lives in content/*.json (one file per language, identical keys).
Presentation lives in src/style.css and src/main.js. This file only joins them.
"""
import hashlib
import json
import shutil
from html import escape as e
from pathlib import Path

ROOT = Path(__file__).parent
LANGS = ["kk", "ru", "en"]  # order shown in the language switcher
BASE_URL = "https://aushetaskhat.nfy.fyi"  # InfinityFree subdomain
SECTIONS = ["about", "education", "subjects", "activities", "projects", "plans", "contact"]

ICON_GH = '<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>'
ICON_TG = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M9.04 15.6l-.37 5.23c.53 0 .76-.23 1.04-.5l2.5-2.39 5.18 3.79c.95.53 1.62.25 1.88-.87l3.4-15.96c.31-1.41-.5-1.96-1.43-1.62L1.3 9.12c-1.37.53-1.35 1.3-.23 1.65l5.1 1.59L18.03 4.9c.56-.37 1.07-.17.65.2"/></svg>'


def ext_link(url, text, t, cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<a href="{e(url)}"{c} target="_blank" rel="noopener noreferrer">{text}'
            f'<span class="sr-only"> {e(t["ui"]["new_tab"])}</span></a>')


def section_head(num, title, sid):
    return f'<h2 id="{sid}-title"><span class="num" aria-hidden="true">{num:02d} //</span> {e(title)}</h2>'


ICON_MAIL = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1.4 2L12 12.3 19.6 7H4.4zM20 8.7l-7.4 5.2a1 1 0 0 1-1.2 0L4 8.7V17h16V8.7z"/></svg>'
SKILLS = ["Python", "SQL", "Django REST", "Angular", "HTML / CSS", "JavaScript", "Git", "Machine Learning", "Statistics", "Algorithms", "Linux", "Networks"]


def photo_html(t):
    for name in ["photo.webp", "photo.jpg", "photo.jpeg", "photo.png"]:
        if (ROOT / "public" / "assets" / name).exists():
            return (f'<img class="photo" src="../assets/{name}" alt="{e(t["hero"]["photo_alt"])}" '
                    f'width="320" height="320" decoding="async">')
    initials = "".join(w[0] for w in t["hero"]["name"].split()[:2])
    return f'<div class="photo initials" role="img" aria-label="{e(t["hero"]["photo_alt"])}">{e(initials)}</div>'


VER = hashlib.sha1((ROOT / "src" / "style.css").read_bytes() + (ROOT / "src" / "main.js").read_bytes()).hexdigest()[:8]


def render(t, all_t):
    lang = t["lang"]
    n = t["nav"]
    f = t["form"]
    h, c = t["hero"], t["contact"]

    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{l}" href="{BASE_URL}/{l}/">' for l in LANGS
    )
    switcher = "".join(
        f'<li><a href="../{l}/" lang="{l}" hreflang="{l}" data-lang="{l}"'
        + (' aria-current="true"' if l == lang else "")
        + f'>{l.upper()}<span class="sr-only"> — {e(all_t[l]["lang_name"])}</span></a></li>'
        for l in LANGS
    )
    nav = "".join(f'<li><a href="#{s}">{e(n[s])}</a></li>' for s in SECTIONS[1:])

    edu = "".join(
        f'<li class="tl-item reveal"><p class="tl-when">{e(i["period"])}</p>'
        f'<h3>{e(i["title"])}</h3><p>{e(i["text"])}</p></li>'
        for i in t["education"]["items"]
    )
    subj = "".join(
        f'<li class="card glass reveal"><span class="card-n" aria-hidden="true">{k+1:02d}</span>'
        f'<h3>{e(s["name"])}</h3><p>{e(s["desc"])}</p></li>'
        for k, s in enumerate(t["subjects"]["done"])
    )
    now = "".join(f"<li>{e(s)}</li>" for s in t["subjects"]["now"])
    ach = "".join(
        f'<li class="ach glass reveal"><span class="badge" aria-hidden="true">{e(a["badge"])}</span>'
        f'<p>{e(a["text"])}</p></li>'
        for a in t["activities"]["achievements"]
    )
    hob = "".join(
        f'<li class="glass reveal"><strong>{e(x["name"])}</strong><span>{e(x["text"])}</span></li>'
        for x in t["activities"]["hobbies"]
    )
    proj = "".join(
        '<li class="card glass project tilt reveal">'
        f'<h3>{e(p["name"])}</h3><p>{e(p["desc"])}</p>'
        '<ul class="tags">' + "".join(f"<li>{e(x)}</li>" for x in p["tech"]) + "</ul>"
        + ext_link(p["url"], ICON_GH + " " + e(t["ui"]["open_github"])
                   + f'<span class="sr-only">: {e(p["name"])}</span>', t, "card-link")
        + "</li>"
        for p in t["projects"]["items"]
    )
    plans = "".join(
        f'<li class="glass reveal"><span class="when">{e(s["when"])}</span><p>{e(s["text"])}</p></li>'
        for s in t["plans"]["steps"]
    )
    stats = "".join(
        f'<li class="glass reveal"><strong class="stat-num">{e(s["num"])}</strong><span>{e(s["label"])}</span></li>'
        for s in t["stats"]
    )
    skills = "".join(f"<li>{e(x)}</li>" for x in SKILLS)
    roles_json = e(json.dumps(h["roles"], ensure_ascii=False))
    email = c["email"]

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(t["meta"]["title"])}</title>
  <meta name="description" content="{e(t["meta"]["description"])}">
  <meta property="og:title" content="{e(t["meta"]["title"])}">
  <meta property="og:description" content="{e(t["meta"]["description"])}">
  <meta property="og:locale" content="{lang}">
  <meta name="theme-color" content="#05060f">
  <link rel="canonical" href="{BASE_URL}/{lang}/">
{alternates}
  <link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="../assets/style.css?v={VER}">
  <script src="../assets/main.js?v={VER}" defer></script>
</head>
<body>
  <div class="aurora" aria-hidden="true"><span></span><span></span><span></span></div>
  <canvas class="bg-net" aria-hidden="true"></canvas>
  <div class="progress" aria-hidden="true"></div>
  <a class="skip" href="#main">{e(t["ui"]["skip"])}</a>
  <header class="site-header">
    <div class="wrap bar">
      <a class="logo" href="#about" aria-label="{e(h["name"])}">a<span>.</span>aushet</a>
      <button class="menu-btn" aria-expanded="false" aria-controls="site-nav">{e(t["ui"]["menu"])}</button>
      <nav id="site-nav" class="site-nav" aria-label="{e(t["ui"]["menu"])}">
        <ul>{nav}</ul>
      </nav>
      <ul class="lang" aria-label="{e(t["ui"]["lang_label"])}">{switcher}</ul>
    </div>
  </header>

  <main id="main">
    <section id="about" class="hero wrap" aria-labelledby="about-title">
      <div class="hero-text">
        <p class="kicker">&gt; {e(h["kicker"])}</p>
        <h1 id="about-title"><span class="grad">{e(h["name"])}</span></h1>
        <p class="role"><span class="sr-only">{e(h["role"])}</span><span class="typed" aria-hidden="true" data-roles="{roles_json}">{e(h["role"])}</span><span class="caret" aria-hidden="true"></span></p>
        <p class="intro">{e(h["intro"])}</p>
        <p class="actions">
          <a class="btn primary magnetic" href="#projects">{e(h["cta_projects"])}</a>
          <a class="btn magnetic" href="#contact">{e(h["cta_contact"])}</a>
        </p>
      </div>
      <div class="hero-photo">
        <div class="ring">{photo_html(t)}</div>
      </div>
      <a class="scroll-cue" href="#education"><span class="sr-only">{e(h["scroll"])}</span><span aria-hidden="true"></span></a>
    </section>

    <section class="wrap stats-wrap" aria-label="{e(t["activities"]["achievements_title"])}">
      <ul class="stats">{stats}</ul>
    </section>

    <div class="marquee" role="region" aria-label="{e(t["skills_label"])}">
      <ul class="marquee-track">{skills}</ul>
      <ul class="marquee-track" aria-hidden="true">{skills}</ul>
    </div>

    <section id="education" class="wrap" aria-labelledby="education-title">
      {section_head(1, t["education"]["title"], "education")}
      <ol class="timeline">{edu}</ol>
    </section>

    <section id="subjects" class="wrap" aria-labelledby="subjects-title">
      {section_head(2, t["subjects"]["title"], "subjects")}
      <p class="lead">{e(t["subjects"]["lead"])}</p>
      <ul class="grid">{subj}</ul>
      <h3 class="sub">{e(t["subjects"]["now_title"])}</h3>
      <ul class="chips">{now}</ul>
    </section>

    <section id="activities" class="wrap" aria-labelledby="activities-title">
      {section_head(3, t["activities"]["title"], "activities")}
      <div class="two">
        <div>
          <h3 class="sub">{e(t["activities"]["achievements_title"])}</h3>
          <ul class="achs">{ach}</ul>
        </div>
        <div>
          <h3 class="sub">{e(t["activities"]["hobbies_title"])}</h3>
          <ul class="hobbies">{hob}</ul>
        </div>
      </div>
    </section>

    <section id="projects" class="wrap" aria-labelledby="projects-title">
      {section_head(4, t["projects"]["title"], "projects")}
      <p class="lead">{e(t["projects"]["lead"])}</p>
      <ul class="grid">{proj}</ul>
      <p>{ext_link("https://github.com/AushetAskhat", e(t["projects"]["more"]) + " →", t)}</p>
    </section>

    <section id="plans" class="wrap" aria-labelledby="plans-title">
      {section_head(5, t["plans"]["title"], "plans")}
      <ol class="steps">{plans}</ol>
    </section>

    <section id="contact" class="wrap" aria-labelledby="contact-title">
      {section_head(6, c["title"], "contact")}
      <p class="lead">{e(c["text"])}</p>
      <div class="contact-grid">
        <form class="mail-form glass reveal" novalidate data-email="{e(email)}" data-default-subject="{e(f["default_subject"])}"
              data-err-name="{e(f["err_name"])}" data-err-message="{e(f["err_message"])}" data-ok="{e(f["ok"])}" aria-labelledby="form-title">
          <h3 id="form-title">{ICON_MAIL} {e(f["title"])}</h3>
          <div class="field">
            <label for="f-name">{e(f["name"])}</label>
            <input id="f-name" name="name" type="text" autocomplete="name" placeholder="{e(f["name_ph"])}" required minlength="2" maxlength="80" aria-describedby="f-name-err">
            <p class="err" id="f-name-err" aria-live="polite"></p>
          </div>
          <div class="field">
            <label for="f-subject">{e(f["subject"])}</label>
            <input id="f-subject" name="subject" type="text" placeholder="{e(f["subject_ph"])}" maxlength="120">
          </div>
          <div class="field">
            <label for="f-message">{e(f["message"])}</label>
            <textarea id="f-message" name="message" rows="5" placeholder="{e(f["message_ph"])}" required minlength="10" maxlength="2000" aria-describedby="f-message-err"></textarea>
            <p class="err" id="f-message-err" aria-live="polite"></p>
          </div>
          <button class="btn primary magnetic" type="submit">{ICON_MAIL} {e(f["send"])}</button>
          <p class="form-note">{e(f["note"])}</p>
          <p class="form-status" role="status" aria-live="polite"></p>
        </form>
        <div class="contact-side">
          <p class="actions col">
            <a class="btn glass-btn" href="mailto:{e(email)}">{ICON_MAIL} {e(email)}</a>
            {ext_link("https://t.me/a_aushet", ICON_TG + " @a_aushet", t, "btn glass-btn")}
            {ext_link("https://github.com/AushetAskhat", ICON_GH + " AushetAskhat", t, "btn glass-btn")}
          </p>
          <div class="privacy glass">
            <h3 class="sub">{e(c["privacy_title"])}</h3>
            <p>{e(c["privacy"])}</p>
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="wrap bar">
      <p>{e(t["footer"])}</p>
      <a href="#about">↑ {e(t["ui"]["to_top"])}</a>
    </div>
  </footer>
</body>
</html>
"""


def main():
    all_t = {l: json.loads((ROOT / "content" / f"{l}.json").read_text(encoding="utf-8")) for l in LANGS}
    # Guard: every language must have the same keys, so no text goes missing in one version.
    def keys(o, p=""):
        if isinstance(o, dict):
            return set().union(*[keys(v, f"{p}.{k}") for k, v in o.items()]) | {p}
        if isinstance(o, list):
            return {f"{p}[{len(o)}]"} | set().union(set(), *[keys(v, f"{p}[]") for v in o])
        return {p}
    ref = keys(all_t["en"])
    for l in LANGS:
        diff = ref ^ keys(all_t[l])
        if diff:
            raise SystemExit(f"Translation structure mismatch in {l}: {sorted(diff)[:5]}")

    dist = ROOT / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    shutil.copytree(ROOT / "public", dist)
    (dist / "assets").mkdir(exist_ok=True)
    for f in ["style.css", "main.js"]:
        shutil.copy(ROOT / "src" / f, dist / "assets" / f)
    for l in LANGS:
        (dist / l).mkdir()
        (dist / l / "index.html").write_text(render(all_t[l], all_t), encoding="utf-8")
    print("Built:", ", ".join(f"dist/{l}/index.html" for l in LANGS))


if __name__ == "__main__":
    main()
