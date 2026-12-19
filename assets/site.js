/* hiimobapps — small progressive enhancements. The page works without this file. */
(() => {
  "use strict";

  const root = document.documentElement;
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)");
  const systemDark = matchMedia("(prefers-color-scheme: dark)");

  /* Appearance: follow the system until the visitor picks light or dark. The storage key
     is namespaced because the site can share its origin with other github.io pages. */
  const toggle = document.querySelector("[data-theme-toggle]");
  const effectiveTheme = () =>
    root.dataset.theme === "dark" || (root.dataset.theme !== "light" && systemDark.matches) ? "dark" : "light";
  toggle?.addEventListener("click", () => {
    const next = effectiveTheme() === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try { localStorage.setItem("hiimobapps:theme", next); } catch { /* private mode */ }
  });

  /* Navigation bar gets its glass background once the page scrolls. */
  const nav = document.querySelector("[data-nav]");
  if (nav) {
    const onScroll = () => nav.classList.toggle("is-scrolled", window.scrollY > 8);
    addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* Reveal sections as they enter the viewport. */
  const revealables = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && !reduceMotion.matches) {
    const io = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.add("is-in");
        io.unobserve(entry.target);
      }
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });
    revealables.forEach((el) => io.observe(el));
  } else {
    revealables.forEach((el) => el.classList.add("is-in"));
  }

  /* Soft spotlight that follows the pointer across a tile. */
  if (finePointer.matches) {
    document.querySelectorAll(".tile").forEach((tile) => {
      tile.addEventListener("pointermove", (event) => {
        const rect = tile.getBoundingClientRect();
        tile.style.setProperty("--mx", `${event.clientX - rect.left}px`);
        tile.style.setProperty("--my", `${event.clientY - rect.top}px`);
      });
    });
  }

  /* Dock: macOS-style magnification, and a brief highlight on the tile it jumps to. */
  const dock = document.querySelector(".dock");
  if (dock) {
    const items = [...dock.querySelectorAll(".dock-item")];
    if (finePointer.matches && !reduceMotion.matches) {
      let centers = [];
      let pointerX = null;
      let frame = 0;
      const measure = () => {
        centers = items.map((item) => {
          const rect = item.getBoundingClientRect();
          return rect.left + rect.width / 2;
        });
      };
      const render = () => {
        frame = 0;
        items.forEach((item, i) => {
          if (pointerX === null) {
            item.style.removeProperty("--s");
            return;
          }
          const distance = Math.abs(pointerX - centers[i]);
          const scale = 1 + 0.62 * Math.max(0, 1 - distance / 170) ** 2;
          item.style.setProperty("--s", scale.toFixed(3));
        });
      };
      const schedule = () => { frame ||= requestAnimationFrame(render); };
      dock.addEventListener("pointerenter", (event) => { measure(); pointerX = event.clientX; schedule(); });
      dock.addEventListener("pointermove", (event) => { pointerX = event.clientX; schedule(); });
      dock.addEventListener("pointerleave", () => { pointerX = null; schedule(); });
    }
    dock.addEventListener("click", (event) => {
      const link = event.target.closest("a[href^='#']");
      const target = link && document.querySelector(link.getAttribute("href"));
      if (!target) return;
      target.classList.remove("is-target");
      setTimeout(() => {
        target.classList.add("is-target");
        setTimeout(() => target.classList.remove("is-target"), 1700);
      }, reduceMotion.matches ? 0 : 450);
    });
  }

  /* Videos play only while visible, and never with reduced motion. */
  const videos = document.querySelectorAll("video[data-autoplay]");
  if (videos.length && "IntersectionObserver" in window && !reduceMotion.matches) {
    const vo = new IntersectionObserver((entries) => {
      for (const { target, isIntersecting } of entries) {
        if (isIntersecting) target.play().catch(() => {});
        else target.pause();
      }
    }, { threshold: 0.2 });
    videos.forEach((video) => vo.observe(video));
  }

  /* FancyWeather tile: gently falling snow, drawn only while visible. */
  document.querySelectorAll("canvas[data-snow]").forEach((canvas) => {
    if (reduceMotion.matches || !canvas.getContext) return;
    const ctx = canvas.getContext("2d");
    let flakes = [];
    let width = 0;
    let height = 0;
    let running = false;
    let last = 0;
    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.round((width * height) / 5200);
      flakes = Array.from({ length: count }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        r: 0.6 + Math.random() * 1.9,
        v: 14 + Math.random() * 28,
        drift: Math.random() * Math.PI * 2,
        a: 0.35 + Math.random() * 0.55,
      }));
    };
    const step = (now) => {
      if (!running) return;
      const dt = Math.min(0.05, (now - last) / 1000 || 0);
      last = now;
      ctx.clearRect(0, 0, width, height);
      for (const f of flakes) {
        f.y += f.v * dt;
        f.drift += dt * 0.8;
        f.x += Math.sin(f.drift) * 10 * dt;
        if (f.y > height + 4) { f.y = -4; f.x = Math.random() * width; }
        ctx.globalAlpha = f.a;
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = "#fff";
        ctx.fill();
      }
      requestAnimationFrame(step);
    };
    new ResizeObserver(resize).observe(canvas);
    new IntersectionObserver(([entry]) => {
      const visible = entry.isIntersecting;
      if (visible && !running) { running = true; last = performance.now(); requestAnimationFrame(step); }
      if (!visible) running = false;
    }).observe(canvas);
  });

  /* Panic-style footer: "Get help with [app] Go". */
  document.querySelectorAll("form[data-goto]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const url = form.querySelector("select")?.value;
      if (url) window.location.href = url;
    });
  });

  /* Copy the contact address. */
  document.querySelectorAll("[data-copy]").forEach((button) => {
    const label = button.querySelector("[data-label]");
    const original = label?.textContent;
    button.addEventListener("click", async () => {
      const text = button.dataset.copy;
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const area = Object.assign(document.createElement("textarea"), { value: text });
        area.setAttribute("readonly", "");
        area.style.cssText = "position:fixed;opacity:0";
        document.body.append(area);
        area.select();
        document.execCommand("copy");
        area.remove();
      }
      button.classList.add("is-done");
      if (label) label.textContent = button.dataset.copied;
      clearTimeout(button._timer);
      button._timer = setTimeout(() => {
        button.classList.remove("is-done");
        if (label) label.textContent = original;
      }, 1800);
    });
  });
})();
