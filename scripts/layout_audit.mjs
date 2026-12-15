#!/usr/bin/env node
/**
 * Real headless Chromium layout audit for Hessen Aktuell.
 * Verifies zero horizontal overflow, zero clipped controls/buttons,
 * zero broken images, zero console/network errors, and aligned About panels
 * across Desktop (1440px), Narrow Desktop/Tablet (980px), and Mobile (390px).
 */
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const PROJECT_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");

function loadPlaywright() {
  const candidates = [
    "playwright",
    "/home/sandro/workspace_tools/code_quality/node_modules/playwright",
  ];
  for (const mod of candidates) {
    try {
      return require(mod);
    } catch {
      // try next
    }
  }
  throw new Error("Playwright not found. Install playwright or run via code_quality environment.");
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".webp": "image/webp",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".webmanifest": "application/manifest+json",
};

function startStaticServer(root) {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const cleanPath = decodeURIComponent((req.url || "/").split("?")[0]);
      let filePath = path.join(root, cleanPath);
      if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
        filePath = path.join(filePath, "index.html");
      }
      if (!filePath.startsWith(root) || !fs.existsSync(filePath)) {
        res.writeHead(404);
        res.end("Not Found");
        return;
      }
      const ext = path.extname(filePath).toLowerCase();
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(filePath).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({ server, baseUrl: `http://127.0.0.1:${port}` });
    });
  });
}

const ROUTES = [
  "/",
  "/about/",
  "/jobs/",
  "/jobs/kassel/",
  "/topics/",
  "/topics/health/",
  "/topics/environment/",
  "/cities/",
  "/cities/kassel/",
  "/archive/",
  "/service/",
  "/legal/impressum.html",
];

const VIEWPORTS = [
  { name: "desktop-1440", width: 1440, height: 900 },
  { name: "tablet-980", width: 980, height: 900 },
  { name: "mobile-390", width: 390, height: 844 },
];

async function main() {
  const { chromium } = loadPlaywright();
  const { server, baseUrl } = await startStaticServer(PROJECT_ROOT);
  const browser = await chromium.launch({ headless: true });
  const failures = [];

  try {
    for (const vp of VIEWPORTS) {
      const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
      const page = await context.newPage();

      for (const route of ROUTES) {
        const consoleErrors = [];
        const failedRequests = [];
        page.removeAllListeners("console");
        page.removeAllListeners("pageerror");
        page.removeAllListeners("response");

        page.on("console", (msg) => {
          if (msg.type() === "error") consoleErrors.push(msg.text());
        });
        page.on("pageerror", (err) => consoleErrors.push(String(err)));
        page.on("response", (resp) => {
          if (resp.url().startsWith(baseUrl) && resp.status() >= 400) {
            failedRequests.push(`${resp.status()} ${resp.url()}`);
          }
        });

        await page.goto(`${baseUrl}${route}`, { waitUntil: "networkidle" });
        await page.evaluate(async () => {
          const imgs = Array.from(document.querySelectorAll("img"));
          for (const img of imgs) {
            if (img.loading === "lazy") img.loading = "eager";
          }
          await Promise.all(
            imgs.map((img) =>
              img.complete
                ? Promise.resolve()
                : new Promise((r) => {
                    img.addEventListener("load", r, { once: true });
                    img.addEventListener("error", r, { once: true });
                  })
            )
          );
        });

        const checks = await page.evaluate((currentRoute) => {
          const problems = [];
          const vw = window.innerWidth;
          if (document.documentElement.scrollWidth > vw + 1) {
            problems.push(`horizontal overflow: scrollWidth=${document.documentElement.scrollWidth} > innerWidth=${vw}`);
          }

          // Check visible interactive controls aren't clipped off right edge
          const controls = document.querySelectorAll("button, input, select, .jobs-filter-reset");
          for (const el of controls) {
            const rect = el.getBoundingClientRect();
            if (rect.width === 0 || rect.height === 0) continue;
            const style = getComputedStyle(el);
            if (style.visibility === "hidden" || style.display === "none") continue;
            if (rect.right > vw + 1) {
              problems.push(`clipped control <${el.tagName.toLowerCase()}#${el.id || el.className}>: right=${Math.round(rect.right)} > vw=${vw}`);
            }
          }

          // Check visible images loaded properly
          const imgs = document.querySelectorAll("img");
          for (const img of imgs) {
            const rect = img.getBoundingClientRect();
            if (rect.width === 0 && rect.height === 0) continue;
            if (!img.complete || img.naturalWidth === 0) {
              problems.push(`broken image: ${img.getAttribute("src")}`);
            }
          }

          // Check that [hidden] elements are truly hidden (not overridden by CSS display rules)
          const hiddenEls = document.querySelectorAll("[hidden]");
          for (const el of hiddenEls) {
            if (getComputedStyle(el).display !== "none") {
              problems.push(`[hidden] element is still visible: <${el.tagName.toLowerCase()} class="${el.className}">`);
              break;
            }
          }

          // Check Jobs pagination respects data-page-size (default 8)
          const jobsList = document.getElementById("jobs-list");
          if (jobsList) {
            const limit = Number(jobsList.dataset.pageSize || 8);
            const visibleCards = Array.from(jobsList.querySelectorAll(".job-card")).filter(
              (c) => getComputedStyle(c).display !== "none"
            );
            if (visibleCards.length > limit) {
              problems.push(`jobs pagination broken: ${visibleCards.length} visible cards > pageSize ${limit}`);
            }
          }

          // Check .lede subtitle fits cleanly on a single line on desktop 1440px
          if (vw >= 1200) {
            const lede = document.querySelector(".site-header .lede");
            if (lede && lede.getBoundingClientRect().height > 34) {
              problems.push(`header .lede wrapped onto multiple lines (height=${Math.round(lede.getBoundingClientRect().height)}px)`);
            }
          }

          // Check /about/ grid alignment & section spacing on desktop
          if (currentRoute === "/about/" && vw >= 900) {
            const panels = Array.from(document.querySelectorAll(".about-profile-grid > .panel"));
            if (panels.length === 2) {
              const h0 = panels[0].getBoundingClientRect().height;
              const h1 = panels[1].getBoundingClientRect().height;
              if (Math.abs(h0 - h1) > 2) {
                problems.push(`about-profile-grid uneven heights: left=${Math.round(h0)}px vs right=${Math.round(h1)}px`);
              }
            }
            const pills = document.querySelector(".about-tech-pills");
            const lastLink = document.querySelector(".about-links-list a:last-child");
            if (pills && lastLink) {
              const delta = Math.abs(pills.getBoundingClientRect().bottom - lastLink.getBoundingClientRect().bottom);
              if (delta > 2) {
                problems.push(`about-profile-grid bottom baseline mismatch: pills vs last link delta=${Math.round(delta)}px`);
              }
            }
            const sections = Array.from(document.querySelectorAll(".about-shell > section"));
            for (let i = 1; i < sections.length; i++) {
              const prevBottom = sections[i - 1].getBoundingClientRect().bottom;
              const curTop = sections[i].getBoundingClientRect().top;
              const gap = curTop - prevBottom;
              if (gap < 14) {
                problems.push(`about-shell section ${i - 1}->${i} touching/too tight: gap=${Math.round(gap)}px`);
              }
            }
          }
          return problems;
        }, route);

        for (const err of consoleErrors) failures.push(`[${vp.name}] ${route} console: ${err}`);
        for (const req of failedRequests) failures.push(`[${vp.name}] ${route} HTTP: ${req}`);
        for (const p of checks) failures.push(`[${vp.name}] ${route}: ${p}`);
      }
      await context.close();
    }
  } finally {
    await browser.close();
    server.close();
  }

  console.log(`Layout Audit: checked ${ROUTES.length} routes x ${VIEWPORTS.length} viewports (${ROUTES.length * VIEWPORTS.length} renders)`);
  if (failures.length > 0) {
    console.error(`FAILED with ${failures.length} issue(s):`);
    for (const f of failures) console.error(`  - ${f}`);
    process.exit(1);
  }
  console.log("Layout Audit: OK (0 overflow, 0 clipped controls, 0 broken images, 0 console/404 errors, About grid aligned)");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
