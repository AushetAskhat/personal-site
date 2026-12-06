# Redesign prompt (iteration 3) — used with Claude Opus 5.5, 06.12.2026

You are working in the repository `personal-site` (static trilingual site, see AGENTS.md).
Redesign the visual layer so the site feels modern and memorable, without breaking any
existing requirement or test.

## Context (read first)
- Content: `content/kk.json`, `ru.json`, `en.json` — identical keys; build.py refuses mismatches.
- Template: `build.py` (render function). Styles: `src/style.css`. Behaviour: `src/main.js`.
- Hosting: InfinityFree, static only, CSP `script-src 'self'` (no inline scripts, no CDNs).
- Tests: `tests/run_tests.py` (21 checks incl. axe-core WCAG AA, no horizontal scroll 320–1920 px,
  no console errors, works without JS, prefers-reduced-motion).

## Visual direction
- Dark "aurora" theme: deep navy background, slowly drifting blurred gradient blobs
  (teal #2dd4bf, violet #8b5cf6, amber #f5b84b), subtle noise/grid overlay.
- Glassmorphism cards (translucent, backdrop blur, 1px light border) with a mouse-following
  spotlight glow and gentle 3D tilt on project cards (desktop pointer only).
- Hero: two columns — text left, round portrait right with an animated conic-gradient ring;
  typewriter line cycling the roles; gradient-filled name; scroll cue.
- Stats strip under hero (3 languages · CMS wrestling · ICPC 1/4 · 15 KBTU courses) with count-up.
- Infinite marquee of skills (Python, SQL, Django REST, Angular, Git, ML, Statistics, Algorithms).
- Top scroll-progress bar; staggered reveal of cards on scroll; active section highlight in nav.
- Magnetic hover on primary buttons; smooth focus rings (amber) for keyboard users.

## New features
1. Photo: `public/assets/photo.jpg`; if the file is missing, build.py renders an initials avatar
   (no broken image, no 404). Alt text translated.
2. Contact form (name, subject, message) that does NOT send data to a server: on submit JS
   validates fields (translated error messages, aria-invalid, aria-describedby), then opens
   `mailto:` with a prefilled subject/body. Visible note in all languages:
   "The form does not send data to a server: it opens your mail app with a ready email."
   Without JS show a plain mailto link instead.

## Constraints
- All new text in all three JSON files; no hard-coded strings.
- No libraries, fonts or images from CDNs; total CSS+JS < 30 KB.
- Contrast ≥ 4.5:1 for text; every animation disabled under prefers-reduced-motion;
  effects must not hide content when JS is off.
- Keep semantic structure: one h1, h2 per section, landmarks, skip link.
- Update tests: privacy check must allow only the published contact e-mail; form test must
  verify validation and the generated mailto URL. All tests must pass.

## Acceptance
- `python3 build.py && python3 tests/run_tests.py axe.min.js` → all PASS.
- Screenshots at 1366 px and 390 px for kk/ru/en look consistent.
