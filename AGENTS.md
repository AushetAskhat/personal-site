# AGENTS.md — instructions for AI coding agents

## Scope
Static personal website of Askhat Aushet (KBTU, Information Systems, 3rd year).
Three languages: kk, ru, en. Hosting: InfinityFree (static files + .htaccess only).

## Rules
- All visible text lives in `content/<lang>.json`. Never hard-code text in build.py or JS.
- Any content change must be made in ALL THREE json files; `build.py` refuses to build otherwise.
- Do not add frameworks, npm packages, trackers, cookies, forms or external fonts without a requirement.
- Do not invent facts (achievements, projects, grades). Do not publish phone, address,
  date of birth, grades or documents.
- Keep semantic HTML, alt text / aria labels, visible focus, `prefers-reduced-motion` support.
- Site must work without JavaScript.

## Commands
- Build: `python3 build.py`
- Preview: `python3 -m http.server 8000 -d dist`

## Acceptance criteria (summary)
- `/kk/`, `/ru/`, `/en/` render with correct `lang`, UTF-8, title and description.
- Language switcher on every page, keeps the current section.
- Layout usable at 360px and 1366px widths; no horizontal scroll.
- All external links open GitHub / Telegram and have rel="noopener noreferrer".
- No console errors; unknown URLs show 404.html.
