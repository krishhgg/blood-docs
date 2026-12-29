#!/usr/bin/env node
// Check a rendered site in Chromium with JavaScript off. Everything is served from this process.
// Usage: PLAYWRIGHT=/path/to/playwright-core node check-site.mjs SITE BASE_PATH SCREENSHOTS
import { createServer } from "node:http";
import { mkdir, readFile, readdir } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";

const [site, base, shots] = process.argv.slice(2);
if (!shots) {
  console.error("usage: PLAYWRIGHT=... check-site.mjs SITE BASE_PATH SCREENSHOTS");
  process.exit(2);
}
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT || "playwright-core");
const failures = [];
const fail = (where, message) => failures.push(`${where}: ${message}`);

const files = (await readdir(site, { recursive: true })).filter((f) => f.endsWith(".html")).sort();
const pages = files.map((f) => `${base}/${encodeURI(f.replace(/(^|\/)index\.html$/, "$1"))}`);
// Shows the highlighted code contract in the real shell and stylesheet.
const sample = await readFile(new URL("../fixtures/highlighted.html", import.meta.url), "utf8");
const samplePath = `${base}/highlighted/`;
const sampleHtml = (await readFile(path.join(site, "quickstart/index.html"), "utf8"))
  .replace(/<article>[^]*<\/article>/, () => `<article>${sample}</article>`)
  .replace(/<nav class="bdocs-outline"[^]*?<\/nav>\n/, "")
  // The switchers' own entry is this page, not the Quickstart that it was made from.
  .replace(/href="[^"]*"(?=[^>]* aria-current="true")/g, `href="${samplePath}"`);

const types = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".svg": "image/svg+xml" };
const server = createServer(async (request, response) => {
  const url = decodeURIComponent(new URL(request.url, "http://x").pathname);
  try {
    if (url === samplePath) return response.writeHead(200, { "content-type": types[".html"] }).end(sampleHtml);
    if (!url.startsWith(`${base}/`)) throw new Error("outside the base path");
    const name = url.slice(base.length + 1) + (url.endsWith("/") ? "index.html" : "");
    const body = await readFile(path.join(site, name));
    response.writeHead(200, { "content-type": types[path.extname(name)] ?? "application/octet-stream" }).end(body);
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise((ready) => server.listen(0, "127.0.0.1", ready));
const origin = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined });
await mkdir(shots, { recursive: true });

// Runs in the page: overflow, landmarks, link targets and the contrast of every visible piece of text.
function inspect() {
  const problems = [];
  const root = document.documentElement;
  if (root.scrollWidth > innerWidth) problems.push(`page scrolls sideways (${root.scrollWidth} > ${innerWidth})`);
  if (document.querySelectorAll("h1").length !== 1) problems.push("expected one h1");
  const ids = [...document.querySelectorAll("[id]")].map((e) => e.id);
  if (new Set(ids).size !== ids.length) problems.push("duplicate id");
  if (document.querySelectorAll(".bdocs-sidebar [aria-current=page]").length > 1) problems.push("two current pages");
  const main = document.querySelector("main").getBoundingClientRect();
  const foot = document.querySelector(".bdocs-foot")?.getBoundingClientRect();
  if (foot && (Math.abs(foot.left - main.left) > 1 || foot.top < main.bottom - 1)) problems.push("the footer is not below the text");

  const canvas = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const rgb = (color) => {
    canvas.clearRect(0, 0, 1, 1);
    canvas.fillStyle = color;
    canvas.fillRect(0, 0, 1, 1);
    return [...canvas.getImageData(0, 0, 1, 1).data];
  };
  const luminance = ([r, g, b]) => [r, g, b]
    .map((v) => v / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
  const over = (top, under) => [0, 1, 2].map((i) => under[i] + (top[i] - under[i]) * (top[3] / 255));
  // The page's own background covers the whole canvas. It is the root's, or the body's when the root
  // has none, and then the body itself paints nothing.
  const probe = root.appendChild(document.createElement("i"));
  probe.style.backgroundColor = "Canvas";
  const blank = rgb(getComputedStyle(probe).backgroundColor);
  probe.remove();
  const own = (e) => rgb(getComputedStyle(e).backgroundColor);
  const source = own(root)[3] ? root : document.body;
  // The color behind an element's text, before opacity.
  const surface = (e) => {
    if (!e) return blank;
    if (e === root) return over(own(source), blank);
    return e === source ? surface(root) : over(own(e), surface(e.parentElement));
  };
  let lowest = 21;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const element = walker.currentNode.parentElement;
    if (!walker.currentNode.data.trim() || !element.checkVisibility()) continue;
    let back = surface(element);
    let text = over(rgb(getComputedStyle(element).color), back);
    // Opacity fades an element's text and background together into what is behind the element.
    for (let e = element; e; e = e.parentElement) {
      const opacity = Number(getComputedStyle(e).opacity);
      if (opacity === 1) continue;
      const behind = surface(e.parentElement);
      [text, back] = [text, back].map((color) => over([...color, opacity * 255], behind));
    }
    const a = luminance(text);
    const b = luminance(back);
    const contrast = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    lowest = Math.min(lowest, contrast);
    if (contrast < 4.5) problems.push(`contrast ${contrast.toFixed(2)} on ${element.className || element.tagName}`);
  }
  // Each switcher marks the page it is on, and no closed or open list reaches outside the window.
  for (const nav of document.querySelectorAll(".bdocs-switch")) {
    const name = nav.getAttribute("aria-label");
    const current = nav.querySelectorAll("[aria-current]");
    if (current.length !== 1 || current[0].pathname !== location.pathname) problems.push(`${name}: this page is not the current entry`);
    const entries = [...nav.querySelectorAll("a")];
    if (entries.length < 2 || entries.some((a) => !a.textContent.trim())) problems.push(`${name}: too few entries, or one without a name`);
    if (name === "Language" && entries.some((a) => !a.hreflang || a.querySelector("bdi").lang !== a.hreflang)) problems.push("a language without lang or hreflang");
    const list = nav.querySelector("ul");
    const box = list.getBoundingClientRect();
    if (list.checkVisibility() && (box.left < 0 || box.right > innerWidth)) problems.push(`${name}: the list is cut off`);
  }
  // Text in two directions can tear a link into pieces with other words between them.
  for (const a of document.querySelectorAll("a")) {
    const pieces = a.checkVisibility() ? [...a.getClientRects()].filter((r) => r.width > 0) : [];
    const torn = pieces.some((p, i) => pieces.slice(i + 1).some((q) =>
      Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > p.height / 2 && Math.max(p.left, q.left) - Math.min(p.right, q.right) > 1));
    if (torn) problems.push(`the link '${a.textContent}' is in pieces`);
  }
  const links = [...document.querySelectorAll("a[href], img[src], link[href]")].map((e) => e.href || e.src);
  return { problems, lowest, links, ids };
}

const idsByPath = new Map();
const linked = new Map();
let lowest = 21;
let views = 0;
let switches = 0;
// A page of the default scope, of an old version and of another language, when the site has them.
const isSwitched = (await readFile(path.join(site, "quickstart/index.html"), "utf8")).includes("bdocs-switch");
const switched = isSwitched ? ["quickstart/", "v1/quickstart/", "ar/quickstart/", "ar/v1/quickstart/"] : [];

async function view(width, scheme) {
  const context = await browser.newContext({ javaScriptEnabled: false, viewport: { width, height: 800 }, colorScheme: scheme });
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  const label = () => `${decodeURIComponent(new URL(page.url()).pathname)} ${width}px ${scheme}`;
  page.on("console", (m) => fail(label(), `console ${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => fail(label(), `page error: ${e.message}`));
  page.on("request", (r) => {
    if (!r.url().startsWith(origin) && !r.url().startsWith("data:")) fail(label(), `outside request: ${r.url()}`);
  });
  page.on("response", (r) => r.status() >= 400 && fail(label(), `${r.status()} for ${r.url()}`));
  for (const target of [...pages, samplePath]) {
    await page.goto(origin + target);
    const found = await page.evaluate(inspect);
    found.problems.forEach((p) => fail(label(), p));
    lowest = Math.min(lowest, found.lowest);
    views += 1;
    if (target !== samplePath) idsByPath.set(target, found.ids);
    for (const link of found.links) if (link.startsWith(origin)) linked.set(link, label());
    if (/^\/[^/]+\/($|(ar\/)?v1\/quickstart|ar\/quickstart|quickstart|highlighted|guides\/producers|errors|concepts\/%E9)/.test(target)) {
      const name = decodeURIComponent(target).slice(base.length).replaceAll("/", "-").replace(/^-|-$/g, "") || "home";
      await page.screenshot({ path: path.join(shots, `${name}-${width}-${scheme}.png`), fullPage: true });
    }
  }

  // Keyboard only, from here on.
  await page.goto(`${origin}${base}/guides/producers/`);
  const active = () => page.evaluate(() => document.activeElement.textContent.trim().slice(0, 40));
  await page.keyboard.press("Tab");
  if ((await active()) !== "Skip to content") fail(label(), "the first Tab does not reach the skip link");
  if (!(await page.evaluate(() => document.activeElement.getBoundingClientRect().height > 20))) fail(label(), "the skip link stays hidden");
  await page.keyboard.press("Enter");
  if ((await page.evaluate(() => document.activeElement.tagName)) !== "MAIN") fail(label(), "the skip link does not move focus");
  const outline = page.locator(".bdocs-outline ol").first();
  if (width >= 1280 && !(await outline.isVisible())) fail(label(), "the outline is closed on a wide screen");
  if (width < 1280) {
    await page.locator(".bdocs-outline summary").focus();
    await page.keyboard.press("Enter");
    if (!(await outline.isVisible())) fail(label(), "the outline does not open from the keyboard");
  }
  const sidebar = page.locator(".bdocs-sidebar");
  if (width >= 960) {
    if (!(await sidebar.isVisible())) fail(label(), "the sidebar is hidden on a wide screen");
  } else {
    if (await sidebar.isVisible()) fail(label(), "the sidebar starts open on a small screen");
    await page.locator(".bdocs-menu").focus();
    await page.keyboard.press("Enter");
    if (!(await sidebar.isVisible())) fail(label(), "the menu does not open from the keyboard");
    const opened = await page.evaluate(inspect);
    opened.problems.forEach((p) => fail(`${label()} with the menu open`, p));
    lowest = Math.min(lowest, opened.lowest);
    await page.screenshot({ path: path.join(shots, `menu-${width}-${scheme}.png`) });
    await page.keyboard.press("Tab");
    if ((await active()) !== "Close") fail(label(), `Tab after opening the menu reaches '${await active()}'`);
    await page.keyboard.press("Escape");
    if (await sidebar.isVisible()) fail(label(), "Escape does not close the menu");
    if ((await active()) !== "Menu") fail(label(), "focus does not return to the menu button");
    await page.keyboard.press("Enter");
    await page.locator(".bdocs-sidebar a", { hasText: "Quickstart" }).focus();
    await page.keyboard.press("Enter");
    await page.waitForURL(`${origin}${base}/quickstart/`);
  }
  for (const from of switched) await switchScopes(page, `${origin}${base}/${from}`, width, () => `${label()} (switchers)`, scheme);
  await context.close();
}

// Opens every list at many widths, also as on a site without a menu, and looks for one that leaves the window.
async function sweep(scheme) {
  const context = await browser.newContext({ javaScriptEnabled: false, colorScheme: scheme });
  const page = await context.newPage();
  for (const from of switched) for (const hasMenu of [true, false]) {
    await page.goto(`${origin}${base}/${from}`);
    if (!hasMenu) await page.evaluate(() => document.querySelectorAll(".bdocs-menu, .bdocs-sidebar").forEach((e) => e.remove()));
    for (let width = 320; width <= 1600; width += 20) {
      await page.setViewportSize({ width, height: 800 });
      const found = await page.evaluate(() => {
        const menu = document.querySelector(".bdocs-sidebar");
        if (menu && innerWidth < 960 && !menu.matches(":popover-open")) menu.showPopover();
        const out = [];
        let seen = 0;
        for (const details of document.querySelectorAll(".bdocs-switch details")) {
          if (!details.checkVisibility()) continue;
          details.open = true;
          seen += 1;
          const box = details.querySelector("ul").getBoundingClientRect();
          if (box.left < 0 || box.right > innerWidth || document.documentElement.scrollWidth > innerWidth) out.push(`${details.parentElement.ariaLabel} from ${Math.round(box.left)} to ${Math.round(box.right)}`);
          details.open = false;
        }
        return seen === 2 ? out : [`${seen} lists instead of 2`];
      });
      found.forEach((f) => fail(`/${from} ${width}px ${hasMenu ? "" : "without a menu"}`, f));
    }
  }
  await context.close();
}

// Opens both switchers and follows a link in each with the keyboard alone.
async function switchScopes(page, from, width, label, scheme) {
  for (const name of ["Version", "Language"]) {
    await page.goto(from);
    if (width < 960) {
      if (await page.locator(".bdocs-top .bdocs-switch").first().isVisible()) fail(label(), "the switchers are not in the menu");
      await page.locator(".bdocs-menu").focus();
      await page.keyboard.press("Enter");
    }
    // Tab from the top until the switcher has the focus, as a reader would.
    const focused = () => page.evaluate(() => document.activeElement.matches(".bdocs-switch summary") ? document.activeElement.closest("nav").ariaLabel : "");
    for (let i = 0; i < 12 && (await focused()) !== name; i++) await page.keyboard.press("Tab");
    if ((await focused()) !== name) return fail(label(), `Tab does not reach the ${name} switcher`);
    await page.keyboard.press("Enter");
    const open = page.locator(".bdocs-switch details[open]");
    if ((await open.count()) !== 1 || !(await open.locator("ul").isVisible())) return fail(label(), `${name} does not open from the keyboard`);
    const found = await page.evaluate(inspect);
    found.problems.forEach((p) => fail(`${label()} with ${name} open`, p));
    lowest = Math.min(lowest, found.lowest);
    const shot = new URL(from).pathname.slice(base.length + 1).replaceAll("/", "-");
    await page.screenshot({ path: path.join(shots, `switch-${shot}${name}-${width}-${scheme}.png`) });
    if (width < 960) {
      const [entry, plain] = await page.evaluate(() => ["details[open] li:first-child a", ":scope > ul a"].map((s) => document.querySelector(".bdocs-sidebar").querySelector(s).offsetHeight));
      if (entry < plain) fail(label(), `an entry of ${name} is ${entry}px high and one of the menu ${plain}px`);
    }
    const other = open.locator("a:not([aria-current])").first();
    const target = await other.evaluate((a) => a.href);
    const there = () => other.evaluate((a) => a === document.activeElement);
    for (let i = 0; i < 4 && !(await there()); i++) await page.keyboard.press("Tab");
    if (!(await there())) return fail(label(), `Tab does not reach an entry of ${name}`);
    await page.keyboard.press("Enter");
    await page.waitForURL(target);
    switches += 1;
  }
  await page.goto(from);
  if (width < 960) return;
  for (const name of ["Version", "Language"]) await page.locator(`.bdocs-top nav[aria-label=${name}] summary`).click();
  if ((await page.locator(".bdocs-top .bdocs-switch details[open]").count()) !== 1) fail(label(), "both lists stay open");
}

for (const scheme of ["light", "dark"]) await Promise.all([320, 768, 960, 1024, 1280].map((width) =>
  view(width, scheme).catch((e) => fail(`${width}px ${scheme}`, `stopped early: ${e.message.split("\n")[0]}`))));

await sweep("light").catch((e) => fail("sweep", `stopped early: ${e.message.split("\n")[0]}`));

for (const [link, from] of linked) {
  const url = new URL(link);
  const status = (await fetch(url)).status;
  if (status !== 200) fail(from, `${url.pathname} answers ${status}`);
  const id = decodeURIComponent(url.hash.slice(1));
  if (id && url.pathname !== samplePath && !idsByPath.get(url.pathname)?.includes(id)) fail(from, `no #${id} on ${url.pathname}`);
}
const version = browser.version();
await browser.close();
server.close();
failures.forEach((f) => console.log(`FAIL ${f}`));
console.log(`${failures.length ? "FAIL" : "PASS"} Chromium ${version}, ${pages.length} pages, ${views} views, ${linked.size} links, ${switches} switches, lowest contrast ${lowest.toFixed(2)}`);
process.exit(failures.length ? 1 : 0);
