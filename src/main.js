// Progressive enhancement only: every section is readable without JavaScript.
(function () {
  "use strict";
  var root = document.documentElement;
  root.classList.add("js");
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // 1. Language switcher keeps the current section (#hash) and remembers the choice.
  document.querySelectorAll(".lang a[data-lang]").forEach(function (a) {
    a.addEventListener("click", function () {
      try { localStorage.setItem("lang", a.dataset.lang); } catch (err) { /* storage blocked */ }
      if (location.hash) a.href = a.getAttribute("href").split("#")[0] + location.hash;
    });
  });

  // 2. Mobile menu.
  var btn = document.querySelector(".menu-btn");
  var nav = document.getElementById("site-nav");
  function closeMenu() { nav.classList.remove("open"); btn.setAttribute("aria-expanded", "false"); }
  if (btn && nav) {
    btn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      btn.setAttribute("aria-expanded", String(open));
    });
    nav.addEventListener("click", function (ev) { if (ev.target.closest("a")) closeMenu(); });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && nav.classList.contains("open")) { closeMenu(); btn.focus(); }
    });
  }

  // 3. Scroll progress bar.
  var bar = document.querySelector(".progress");
  function onScroll() {
    var max = root.scrollHeight - window.innerHeight;
    if (bar) bar.style.setProperty("--p", max > 0 ? Math.min(1, window.scrollY / max).toFixed(4) : 0);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // 3b. Scroll-linked effects: background hue shift, parallax, timeline line drawing.
  var tl = document.querySelector(".timeline");
  var ticking = false;
  function scrollFx() {
    ticking = false;
    var max = root.scrollHeight - window.innerHeight;
    var p = max > 0 ? window.scrollY / max : 0;
    root.style.setProperty("--hue", Math.round(p * 140) + "deg");
    root.style.setProperty("--py", Math.round(Math.min(window.scrollY, 1200)));
    if (tl) {
      var r = tl.getBoundingClientRect();
      var v = (window.innerHeight * 0.85 - r.top) / Math.max(r.height, 1);
      tl.style.setProperty("--tl", Math.max(0, Math.min(1, v)).toFixed(3));
    }
  }
  if (!reduce) {
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(scrollFx); } }, { passive: true });
    scrollFx();
  }

  // 3c. Moving particle network on a canvas behind the content ("neural net" look).
  var cv = document.querySelector(".bg-net");
  if (cv && cv.getContext) {
    var ctx = cv.getContext("2d"), pts = [], W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
    var mouse = { x: -9999, y: -9999 }, running = true, colors = ["34,211,238", "167,139,250", "244,114,182"];
    function size() {
      W = window.innerWidth; H = window.innerHeight;
      cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var n = Math.min(90, Math.round(W * H / 16000));
      pts = [];
      for (var i = 0; i < n; i++) {
        pts.push({ x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .35, vy: (Math.random() - .5) * .35,
                   r: Math.random() * 1.6 + .6, c: colors[i % 3] });
      }
    }
    function frame() {
      ctx.clearRect(0, 0, W, H);
      for (var i = 0; i < pts.length; i++) {
        var a = pts[i];
        if (!reduce) {
          a.x += a.vx; a.y += a.vy;
          if (a.x < 0 || a.x > W) a.vx *= -1;
          if (a.y < 0 || a.y > H) a.vy *= -1;
          var mx = mouse.x - a.x, my = mouse.y - a.y, md = mx * mx + my * my;
          if (md < 22000) { a.x -= mx * .004; a.y -= my * .004; }
        }
        for (var j = i + 1; j < pts.length; j++) {
          var b = pts[j], dx = a.x - b.x, dy = a.y - b.y, d = dx * dx + dy * dy;
          if (d < 17000) {
            ctx.strokeStyle = "rgba(" + a.c + "," + (0.22 * (1 - d / 17000)).toFixed(3) + ")";
            ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }
        }
        if (mouse.x > -1) {
          var ex = a.x - mouse.x, ey = a.y - mouse.y, ed = ex * ex + ey * ey;
          if (ed < 30000) {
            ctx.strokeStyle = "rgba(" + a.c + "," + (0.45 * (1 - ed / 30000)).toFixed(3) + ")";
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke();
          }
        }
        ctx.fillStyle = "rgba(" + a.c + ",.85)";
        ctx.beginPath(); ctx.arc(a.x, a.y, a.r, 0, 6.2832); ctx.fill();
      }
      if (running && !reduce) requestAnimationFrame(frame);
    }
    size(); frame();
    window.addEventListener("resize", function () { size(); if (reduce) frame(); });
    if (finePointer) {
      window.addEventListener("pointermove", function (ev) { mouse.x = ev.clientX; mouse.y = ev.clientY; }, { passive: true });
      document.addEventListener("pointerleave", function () { mouse.x = mouse.y = -9999; });
    }
    document.addEventListener("visibilitychange", function () {
      var was = running; running = !document.hidden;
      if (running && !was && !reduce) requestAnimationFrame(frame);
    });
  }

  // 4. Typewriter for the role line (keeps the original text when motion is reduced).
  var typed = document.querySelector(".typed");
  if (typed && !reduce) {
    var roles = [];
    try { roles = JSON.parse(typed.getAttribute("data-roles")) || []; } catch (err) { roles = []; }
    if (roles.length) {
      var ri = 0, ci = 0, del = false;
      (function tick() {
        var word = roles[ri];
        ci += del ? -1 : 1;
        typed.textContent = word.slice(0, ci);
        var wait = del ? 35 : 70;
        if (!del && ci === word.length) { del = true; wait = 1600; }
        else if (del && ci === 0) { del = false; ri = (ri + 1) % roles.length; wait = 300; }
        setTimeout(tick, wait);
      })();
    }
  }

  // 5. Spotlight that follows the pointer on glass cards, 3D tilt on project cards, magnetic buttons.
  if (finePointer && !reduce) {
    document.querySelectorAll(".glass").forEach(function (el) {
      el.addEventListener("pointermove", function (ev) {
        var r = el.getBoundingClientRect();
        el.style.setProperty("--mx", (ev.clientX - r.left) + "px");
        el.style.setProperty("--my", (ev.clientY - r.top) + "px");
      });
    });
    document.querySelectorAll(".tilt").forEach(function (el) {
      el.addEventListener("pointermove", function (ev) {
        var r = el.getBoundingClientRect();
        var x = (ev.clientX - r.left) / r.width - 0.5, y = (ev.clientY - r.top) / r.height - 0.5;
        el.style.transform = "perspective(800px) rotateX(" + (-y * 7).toFixed(2) + "deg) rotateY(" + (x * 9).toFixed(2) + "deg) translateY(-4px)";
      });
      el.addEventListener("pointerleave", function () { el.style.transform = ""; });
    });
    document.querySelectorAll(".magnetic").forEach(function (el) {
      el.addEventListener("pointermove", function (ev) {
        var r = el.getBoundingClientRect();
        var x = ev.clientX - r.left - r.width / 2, y = ev.clientY - r.top - r.height / 2;
        el.style.transform = "translate(" + (x * 0.18).toFixed(1) + "px," + (y * 0.25).toFixed(1) + "px)";
      });
      el.addEventListener("pointerleave", function () { el.style.transform = ""; });
    });
  }

  // 6. Count-up for numeric stats.
  function countUp(el) {
    var target = parseInt(el.textContent, 10);
    if (isNaN(target) || String(target) !== el.textContent.trim() || reduce) return;
    var start = null;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min(1, (ts - start) / 1200);
      el.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  // 7. Mail form: validates, then opens the visitor's mail app via mailto: (nothing is sent to a server).
  var form = document.querySelector(".mail-form");
  if (form) {
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var name = form.elements.name, subject = form.elements.subject, msg = form.elements.message;
      var ok = true;
      function check(field, valid, text) {
        var err = document.getElementById(field.id + "-err");
        field.setAttribute("aria-invalid", valid ? "false" : "true");
        if (err) err.textContent = valid ? "" : text;
        if (!valid && ok) { field.focus(); ok = false; }
      }
      check(name, name.value.trim().length >= 2, form.dataset.errName);
      check(msg, msg.value.trim().length >= 10, form.dataset.errMessage);
      if (!ok) return;
      var subj = subject.value.trim() || form.dataset.defaultSubject;
      var body = msg.value.trim() + "\n\n— " + name.value.trim();
      var url = "mailto:" + form.dataset.email + "?subject=" + encodeURIComponent(subj) + "&body=" + encodeURIComponent(body);
      form.dataset.lastMailto = url;
      var status = form.querySelector(".form-status");
      if (status) status.textContent = form.dataset.ok;
      window.location.href = url;
    });
  }

  // 8. Reveal-on-scroll with stagger, active nav link. Falls back to showing everything.
  var items = document.querySelectorAll(".reveal");
  setTimeout(function () { items.forEach(function (el) { el.classList.add("shown"); }); }, 3000);
  document.querySelectorAll(".grid, .achs, .hobbies, .steps, .stats, .timeline").forEach(function (list) {
    Array.prototype.forEach.call(list.children, function (el, i) { el.style.setProperty("--d", (i % 6) * 0.07 + "s"); });
  });
  if (!("IntersectionObserver" in window)) {
    items.forEach(function (el) { el.classList.add("shown"); });
    document.querySelectorAll("main section").forEach(function (sec) { sec.classList.add("in"); });
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) {
        en.target.classList.add("shown");
        var num = en.target.querySelector(".stat-num");
        if (num) countUp(num);
        io.unobserve(en.target);
      }
    });
  }, { threshold: 0.12 });
  items.forEach(function (el) { io.observe(el); });

  var secIo = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); secIo.unobserve(en.target); } });
  }, { threshold: 0.08 });
  document.querySelectorAll("main section").forEach(function (sec) { secIo.observe(sec); });
  setTimeout(function () { document.querySelectorAll("main section").forEach(function (sec) { sec.classList.add("in"); }); }, 3000);

  var links = {};
  document.querySelectorAll(".site-nav a").forEach(function (a) { links[a.hash.slice(1)] = a; });
  var spy = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      var a = links[en.target.id];
      if (a && en.isIntersecting) {
        Object.keys(links).forEach(function (k) { links[k].classList.remove("active"); links[k].removeAttribute("aria-current"); });
        a.classList.add("active"); a.setAttribute("aria-current", "location");
      }
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  document.querySelectorAll("main section[id]").forEach(function (s) { spy.observe(s); });
})();
