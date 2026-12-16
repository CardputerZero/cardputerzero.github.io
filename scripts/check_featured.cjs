#!/usr/bin/env node
// Run with Node 20+: node scripts/check_apps.cjs [path/to/registry.json]
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.resolve(__dirname, "..");
const registry = JSON.parse(fs.readFileSync(process.argv[2] || path.join(root, "generated/registry.json"), "utf8"));
const dictionaries = Object.fromEntries(["zh-CN", "en", "ja"].map((locale) => [
  locale, JSON.parse(fs.readFileSync(path.join(root, `site/i18n/${locale}.json`), "utf8"))
]));
const element = {
  innerHTML: "", addEventListener() {}, setAttribute() {}, removeAttribute() {}, focus() {},
  classList: { contains: () => false, remove() {} }
};
const location = { hash: "#/" };
const context = vm.createContext({
  assert, registry, dictionaries, URL, console, location, setTimeout, clearTimeout,
  history: { replaceState(_state, _title, hash) { location.hash = hash; } },
  document: {
    querySelector: (selector) => selector === ".giscus" ? null : element,
    querySelectorAll: () => [], addEventListener() {}
  },
  window: { addEventListener() {} }, localStorage: { getItem: () => null }, navigator: { language: "en" }
});
vm.runInContext(fs.readFileSync(path.join(root, "site/app.js"), "utf8") + `
state.registry = registry;
state.apps = registry.apps.map(normalizeApp);
state.locale = "en";
state.dict = dictionaries.en;
location.hash = "#/featured";
assert.equal(parseRoute().name, "featured");
renderFeatured();
const cards = [...appRoot.innerHTML.matchAll(/class="app-card-link" href="([^"]+)"/g)].map((match) => match[1]);
const expected = FEATURED_PACKAGES.map((name) => state.apps.find((app) => app.download?.package === name)).filter(Boolean);
assert.equal(expected.length, FEATURED_PACKAGES.length);
assert.equal(cards.join(","), expected.map(appHref).join(","));
state.apps = [];
renderFeatured();
assert.ok(appRoot.innerHTML.includes(dictionaries.en.featured.empty));
for (const locale of ["zh-CN", "en", "ja"]) {
  for (const key of ["title", "lead", "empty", "browse"]) assert.ok(dictionaries[locale].featured[key]);
  assert.ok(dictionaries[locale].nav.featured);
}
`, context);
console.log("PASS: featured route, selection, empty state, and translations");
