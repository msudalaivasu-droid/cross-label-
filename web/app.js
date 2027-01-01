// The CrossLabel pages. This file only shows things: all comparing is done by the Python backend.
// When the backend is not running, saved answers from demo-data.js are shown instead.

const $ = (id) => document.getElementById(id);
const COLOURS = { "India": "var(--india)", "United Kingdom": "var(--uk)", "UAE": "var(--uae)", "Malaysia": "var(--malaysia)" };
const colour = (country) => COLOURS[country] || "var(--ink)";

let demo = null;          // the saved answers, only when there is no backend
let countries = [];       // [{country, pack, verified, rule_verified}]
let chosen = ["India", "United Kingdom"];
let onlyDifferences = false;   // the switch above the tables
let everything = null;    // the comparison of all countries: it also holds every full label

// ---------- Small helpers ----------

// Make one element. Text is always set as text, so code hidden in the data can never run.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else if (key === "colour") node.style.setProperty("--c", value);
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

const link = (text, address) => /^https?:\/\//.test(address || "")
  ? el("a", { text, href: address, target: "_blank", rel: "noopener" }) : el("span", { text });
const inWords = (list) => list.length < 2 ? list.join("") : list.slice(0, -1).join(", ") + " and " + list.at(-1);
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const plural = (count, word) => count + " " + word + (count === 1 ? "" : "s");
const longDate = (day) => new Date(day + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

// Ask the backend. With "data", it is sent as a POST.
async function api(address, data) {
  let response;
  try {
    response = await fetch(address, data && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
    });
  } catch {
    throw new Error("The server is not answering. Is uvicorn running?");
  }
  if (response.ok) return response.json();
  const problem = await response.json().catch(() => ({}));
  throw new Error(typeof problem.detail === "string" ? problem.detail + "." : "The server could not answer (error " + response.status + ").");
}

function loadDemo() {
  return new Promise((resolve, reject) => {
    document.head.append(el("script", {
      src: "demo-data.js", onload: () => resolve(window.CROSSLABEL_DEMO),
      onerror: () => reject(new Error("The saved answers could not be loaded.")),
    }));
  });
}

// ---------- The four questions this page asks ----------

const compare = (list) => demo ? demo.compare[countries.map((c) => c.country).filter((c) => list.includes(c)).join("|")]
  : api("/api/compare?" + list.map((c) => "countries=" + encodeURIComponent(c)).join("&"));

async function askQuestion(question) {
  if (!demo) return api("/api/ask", { question });
  const same = Object.keys(demo.ask).find((q) => q.toLowerCase() === question.trim().toLowerCase());
  if (same) return demo.ask[same];
  throw new Error("The backend is not running, so only the example questions work here. Start CrossLabel to ask your own.");
}

async function checkLabel(label, country) {
  if (!demo) return api("/api/check-label", { ...label, country });
  const saved = demo.sample.input;
  if (label.text === saved.text && label.product === saved.product) return demo.sample.results[country];
  throw new Error("The backend is not running, so only the sample label works here. Start CrossLabel to check your own.");
}

// ---------- Pages: login, home, check ----------

function show() {
  const page = ["login", "home", "check"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "home";
  $("view-login").hidden = page !== "login";
  $("app").hidden = page === "login";
  $("view-home").hidden = page !== "home";
  $("view-check").hidden = page !== "check";
  for (const item of document.querySelectorAll(".top nav a")) {
    if (item.hash === "#" + page) item.setAttribute("aria-current", "page"); else item.removeAttribute("aria-current");
  }
  scrollTo({ top: 0, behavior: "instant" });
}
const go = (page) => { location.hash = page; };
addEventListener("hashchange", show);

// Login. There are no accounts in the backend yet, so this only opens the app.
// To connect it: send the email and password to your login API here, and call go("home") when it says yes.
$("login-form").addEventListener("submit", (event) => {
  event.preventDefault();
  $("login-password").value = "";
  setSigned(true);
  go("home");
});
$("login-guest").addEventListener("click", () => go("home"));
let signedIn = false;   // the app is open to everyone; signing in will matter when results can be saved
function setSigned(value) {
  signedIn = value;
  $("sign").textContent = signedIn ? "Sign out" : "Sign in";
}
$("sign").addEventListener("click", () => signedIn ? setSigned(false) : go("login"));
$("login-swap").addEventListener("click", () => {
  const joining = $("name-row").hidden;   // now showing "sign in", so change to "create an account"
  $("name-row").hidden = !joining;
  $("login-title").textContent = joining ? "Create account" : "Sign in";
  $("login-button").textContent = joining ? "Create account" : "Sign in";
  $("swap-text").textContent = joining ? "Already have an account?" : "New to CrossLabel?";
  $("login-swap").textContent = joining ? "Sign in" : "Create an account";
  $("login-password").autocomplete = joining ? "new-password" : "current-password";
});
$("replay").addEventListener("click", () => playIntro(() => {}, null));

// ---------- The shelf: one pack for each country ----------

const tickIcon = () => {
  const box = el("span", { class: "tick" });
  box.innerHTML = '<svg class="icon" viewBox="0 0 24 24"><path d="M5 13l5 5 9-11"/></svg>';
  return box;
};

function drawShelf() {
  $("shelf").replaceChildren(...countries.map((item) => {
    const grams = item.pack.match(/^\d+ g/)?.[0] || item.pack;
    const pack = el("button", { class: "pack", type: "button", colour: colour(item.country), "aria-label": item.country + ", " + item.pack },
      el("span", { class: "box" },
        el("span", { class: "side" }, el("b", { text: item.country })),
        el("span", { class: "front" },
          el("span", { class: "choc" }, ...Array.from({ length: 9 }, () => el("i"))),
          el("span", { class: "wrap" }, el("strong", { text: item.country }), el("span", { text: grams + " bar" }), el("span", { class: "bars" })),
          tickIcon())));
    pack.addEventListener("click", () => {
      chosen = chosen.includes(item.country) ? chosen.filter((c) => c !== item.country) : [...chosen, item.country];
      update();
    });
    return pack;
  }));
}

let turn = 0;   // stops a slow, older answer from replacing a newer one
async function update() {
  [...$("shelf").children].forEach((pack, i) => pack.setAttribute("aria-pressed", chosen.includes(countries[i].country)));
  const list = countries.map((c) => c.country).filter((c) => chosen.includes(c));
  $("show-result").disabled = !list.length;
  $("show-result").textContent = !list.length ? "Choose a country" : list.length === 1 ? "Read the " + list[0] + " label" : "Compare " + list.length + " labels";
  $("result").hidden = !list.length;
  if (!list.length) return;
  const mine = ++turn;
  try {
    const parts = list.length === 1 ? oneLabel(list[0]) : comparison(await compare(list));
    if (mine === turn) $("result").replaceChildren(...parts);
  } catch (error) {
    if (mine === turn) $("result").replaceChildren(el("h2", { text: "The labels could not be compared" }), el("p", { class: "note error", text: error.message }));
  }
}
$("show-result").addEventListener("click", () => jumpTo($("result")));

function jumpTo(section) {
  section.scrollIntoView();
  section.focus({ preventScroll: true });
}

// ---------- Shared parts of a result ----------

const KINDS = {
  permitted_variation: "Permitted variation", ingredient_substitution: "Ingredient difference", wording_difference: "Different wording",
  nutritional_difference: "Nutrition difference", check_pack: "Check the pack", regulatory_non_compliance: "Rule not met",
  met: "Rule met", not_met: "Rule not met", cannot_check: "Can’t be confirmed", rule_not_verified: "Rule not verified yet", no_rule: "No rule in force",
};
const kind = (type) => el("span", { class: "kind " + type, text: KINDS[type] || capital(type.replaceAll("_", " ")) });
const facts = (rows) => el("dl", { class: "facts" }, ...rows.filter((row) => row && row[1]).map(([name, value, huge]) =>
  el("div", { class: huge && "huge" }, el("dt", { text: name }), el("dd", {}, value))));
const headRow = (names) => el("thead", {}, el("tr", {}, ...names.map((name, i) =>
  el("th", { scope: "col", class: i ? undefined : "name", colour: COLOURS[name] }, COLOURS[name] ? el("i") : null, name))));

// A table that says so when some columns are off the screen.
function table(names, rows, filter) {
  const scroll = el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": names[0] + " table" }, el("table", {}, headRow(names), el("tbody", {}, ...rows)));
  const box = el("div", { class: "scroll-box" + (filter ? " can-filter" : "") }, el("p", { class: "swipe", text: "Swipe the table to see every column →" }), scroll);
  const look = () => {
    const hidden = scroll.scrollWidth - scroll.clientWidth;
    box.classList.toggle("wide", hidden > 4);
    box.classList.toggle("more", hidden - scroll.scrollLeft > 4);
  };
  scroll.addEventListener("scroll", look, { passive: true });
  new ResizeObserver(look).observe(scroll);
  return box;
}

// Links to the parts of a long result. Each one is [text, id of its heading].
const jumpLinks = (parts) => el("nav", { class: "jump", "aria-label": "Parts of this result" }, ...parts.map(([text, id]) =>
  el("button", { type: "button", text, onclick: () => $(id).scrollIntoView({ block: "start" }) })));

function sourceLinks(sources) {
  const line = el("span");
  sources.forEach((s, i) => line.append(i ? ", " : "", link(s.name, s.url)));
  return line;
}

// "Total fat (g)" and 29 become ["Total fat", "29 g"].
function nutrient(row, country) {
  const [, name, unit] = row.Nutrient.match(/^(.*) \((.*)\)$/) || [0, row.Nutrient, ""];
  return { name, unit, value: row[country], text: row[country] === null ? "Not on label" : row[country] + " " + unit };
}

function ruleRow(check, title) {
  const law = el("p", { class: "note" }, check.rule_verified ? "Rule: " : "Rule, not verified yet: ", link(check.rule, check.url));
  return el("div", { class: "rule" }, el("div", {}, kind(check.status)), el("div", {}, el("strong", { text: title }), el("p", { text: check.summary }), law));
}

// ---------- Result for one country ----------

function oneLabel(country) {
  const label = everything.labels[country];
  const listed = everything.ingredients.filter((row) => row[country] !== null).sort((a, b) => a[country] - b[country]);
  const values = everything.nutrition.map((row) => nutrient(row, country)).filter((n) => n.value !== null);
  const find = (name) => values.find((n) => n.name === name);
  const doubts = everything.doubtful.filter((d) => d.country === country);
  const fats = listed.filter((row) => row.Type === "Vegetable fat").map((row) => row.Ingredient.toLowerCase());

  return [
    el("p", { class: "product", text: label.product }),
    el("h2", { text: country + ": what the label says" }),
    el("div", { class: "summary" },
      el("div", {},
        el("p", { text: `The ${label.product} label lists ${plural(listed.length, "ingredient")}, starting with ${inWords(listed.slice(0, 2).map((r) => r.Ingredient.toLowerCase()))}.` }),
        fats.length ? el("p", { text: `Next to cocoa butter, it lists vegetable fat: ${inWords(fats)}.` }) : null,
        el("p", { text: `Per 100 g it states ${find("Energy").text}, ${find("Total fat").text} of fat and ${find("Total sugars").text} of sugars.` }),
        el("p", { class: "note", text: label.verified ? "Checked on a real pack." : `Read from shop websites on ${longDate(label.retrieved)}. Not checked on a real pack yet.` })),
      facts([
        ["Energy", String(find("Energy").value) + " kcal", true],
        ["Pack", label.pack],
        ["Contains", label.contains?.length && capital(label.contains.join(", "))],
        ["May contain", label.may_contain?.length ? capital(label.may_contain.join(", ")) : "Not shown"],
        ["Fat statement", label.fat_statement],
        ["Sources", sourceLinks(label.sources)],
      ])),
    el("div", { class: "halves" },
      el("div", {}, el("h3", { text: "Ingredients" }),
        table(["Ingredient", "Type", "Place on label"], listed.map((row) => el("tr", {},
          el("th", { scope: "row", class: "name", text: row.Ingredient }), el("td", { text: row.Type }), el("td", { text: row[country] }))))),
      el("div", {}, el("h3", { text: "Nutrition per 100 g" }),
        table(["Nutrient", "Amount"], values.map((n) => {
          const doubt = doubts.find((d) => d.nutrient.startsWith(n.name));
          return el("tr", {}, el("th", { scope: "row", class: "name" }, n.name, doubt ? el("small", { text: doubt.reason }) : null),
            el("td", {}, n.text, doubt ? el("span", { class: "doubt", text: " doubtful" }) : null));
        })))),
    el("p", { class: "note", text: "Ingredients that share a bracket on the label share one place." + (label.notes?.length ? " " + label.notes.join(" ") : "") }),
    el("h3", { text: "Rule check" }),
    ...everything.rule_checks.filter((c) => c.country === country).map((c) => ruleRow(c, c.topic)),
    el("p", { class: "note", text: everything.review + " " + everything.disclaimer }),
  ];
}

// ---------- Result for two or more countries ----------

// The most useful thing to know comes first. Wording alone is the least important.
const ORDER = ["regulatory_non_compliance", "check_pack", "ingredient_substitution", "permitted_variation", "nutritional_difference", "wording_difference"];
const byImportance = (findings) => [...findings].sort((a, b) => ORDER.indexOf(a.type) - ORDER.indexOf(b.type) || (b.topic === "Vegetable fat") - (a.topic === "Vegetable fat"));
const isDoubtful = (data, country, row) => data.doubtful.some((d) => d.country === country && d.nutrient === row.Nutrient);

// The headline: the clearest finding, written from the data.
function mainFinding(data) {
  const names = data.countries;
  const say = (list, one, many) => inWords(list) + " " + (list.length === 1 ? one : many);
  const has = (country, test) => data.ingredients.some((row) => row[country] !== null && test(row));

  // 1. Some labels name their vegetable fat and others do not.
  const unnamed = names.filter((c) => has(c, (row) => row.Type === "Vegetable fat" && row.Ingredient.includes("source not named")));
  const named = names.filter((c) => !unnamed.includes(c) && has(c, (row) => row.Type === "Vegetable fat"));
  if (unnamed.length && named.length) return `${say(unnamed, "doesn’t", "don’t")} say which vegetable fat is used. ${say(named, "does", "do")}.`;

  // 2. An ingredient that is on some labels only. Milk and cocoa are left out: their names differ, which may be wording.
  const row = data.ingredients.find((r) => !["Dairy", "Cocoa"].includes(r.Type) && names.some((c) => r[c] === null)
    && data.findings.some((f) => f.type === "ingredient_substitution" && (f.sentence.startsWith(r.Ingredient) || f.topic === r.Type)));
  if (row) {
    const on = names.filter((c) => row[c] !== null), off = names.filter((c) => row[c] === null);
    return `${say(on, "lists", "list")} ${row.Ingredient.toLowerCase()}. ${say(off, "doesn’t", "don’t")}.`;
  }

  // 3. The largest nutrition gap that is not doubtful.
  const gaps = data.findings.filter((f) => f.type === "nutritional_difference").map((f) => {
    const line = data.nutrition.find((r) => r.Nutrient === f.topic);
    const order = names.filter((c) => line[c] !== null && !isDoubtful(data, c, line)).sort((a, b) => line[a] - line[b]);
    return order.length < 2 ? null : { name: nutrient(line, order[0]).name, low: order[0], high: order.at(-1), gap: 1 - line[order[0]] / line[order.at(-1)] };
  }).filter((g) => g && g.gap > 0).sort((a, b) => b.gap - a.gap);
  if (gaps.length) return `${gaps[0].name} is ${Math.round(gaps[0].gap * 100)}% lower in ${gaps[0].low} than in ${gaps[0].high}.`;
  return data.findings.length ? `Only the wording differs between ${inWords(names)}.` : `No differences found between ${inWords(names)}.`;
}

// One line from the lowest to the highest value, with a dot for each country.
function rangeLines(data) {
  const names = data.countries;
  const lines = data.findings.filter((f) => f.type === "nutritional_difference").map((f) => {
    const row = data.nutrition.find((r) => r.Nutrient === f.topic);
    const listed = names.filter((c) => row[c] !== null);
    const low = Math.min(...listed.map((c) => row[c])), high = Math.max(...listed.map((c) => row[c]));
    const { name, unit } = nutrient(row, names[0]);
    const line = el("span", { class: "line", role: "img", "aria-label": listed.map((c) => `${c} ${row[c]} ${unit}`).join(", ") });
    for (const c of listed) {
      const dot = el("i", { colour: colour(c), class: isDoubtful(data, c, row) ? "unsure" : undefined, title: `${c}: ${row[c]} ${unit}` });
      dot.style.left = (high === low ? 50 : 100 * (row[c] - low) / (high - low)) + "%";
      line.append(dot);
    }
    return el("div", { class: "range" }, el("b", { text: name }), el("span", { text: low }), line, el("span", { text: high + " " + unit }));
  });
  if (!lines.length) return null;
  const unsure = data.doubtful.some((d) => data.findings.some((f) => f.topic === d.nutrient));
  return el("div", { class: "facts-box" }, el("strong", { text: "Where nutrition differs, per 100 g" }), el("div", { class: "ranges" }, ...lines),
    el("div", { class: "key" }, ...names.map((c) => el("span", { text: c, colour: colour(c) }))),
    el("p", { class: "gap", text: "Each line runs from the lowest to the highest label." + (unsure ? " A hollow dot is a doubtful value." : "") }));
}

// What to write under a nutrition value: how far it is below the highest label.
function gapText(data, row, country) {
  const sure = data.countries.filter((c) => row[c] !== null && !isDoubtful(data, c, row));
  if (sure.length < 2 || !sure.includes(country)) return null;
  const top = Math.max(...sure.map((c) => row[c]));
  const gap = Math.round(100 * (1 - row[country] / top));
  if (row[country] === top) return el("span", { class: "gap highest", text: "Highest" });
  return el("span", { class: "gap", text: gap < 1 ? "Almost the same" : gap + "% lower" });
}

function differenceSwitch() {
  const box = el("input", { type: "checkbox" });
  box.checked = onlyDifferences;
  box.addEventListener("change", () => {
    onlyDifferences = box.checked;
    $("result").classList.toggle("only-differences", onlyDifferences);
    for (const other of $("result").querySelectorAll(".switch input")) other.checked = onlyDifferences;
  });
  return el("label", { class: "switch" }, box, "Only show differences");
}

function comparison(data) {
  const names = data.countries;
  const count = (type) => data.findings.filter((f) => f.type === type).length;
  const wording = count("wording_difference"), food = count("nutritional_difference"), total = data.findings.length;
  const fat = data.findings.find((f) => f.topic === "Vegetable fat");
  // Labels that print sodium instead of salt: the backend works the salt out.
  const fromSodium = names.filter((c) => {
    const printed = everything.labels[c].nutrition_per_100g;
    return printed.salt_g === undefined && printed.sodium_mg !== undefined;
  });

  $("result").classList.toggle("only-differences", onlyDifferences);

  return [
    el("p", { class: "product", text: `${everything.labels[names[0]].product}: ${inWords(names)}` }),
    el("h2", { text: mainFinding(data) }),
    jumpLinks([["Summary", "part-summary"], ["Differences", "part-differences"], ["Ingredients", "part-ingredients"], ["Nutrition", "part-nutrition"], ["Rules", "part-rules"]]),
    el("div", { class: "summary", id: "part-summary" },
      el("div", {},
        el("p", { text: `We found ${plural(total, "difference")}: ${total - wording - food} in ingredients, ${food} in nutrition and ${wording} in wording only.` }),
        fat ? el("p", { text: fat.sentence }) : null,
        wording ? el("p", { text: "Different wording alone does not show a different recipe." }) : null,
        el("p", { class: "note", text: data.review })),
      rangeLines(data)),

    el("h3", { id: "part-differences", text: "Every difference, with proof" }),
    ...byImportance(data.findings).map(findingRow),

    el("h3", { id: "part-ingredients", text: "Ingredients" }),
    differenceSwitch(),
    table(["Ingredient", ...names], data.ingredients.map((row) => el("tr", { class: names.some((c) => row[c] === null) ? "differs" : undefined },
      el("th", { scope: "row", class: "name" }, row.Ingredient, el("small", { text: row.Type })),
      ...names.map((c) => row[c] === null ? el("td", { class: "none", text: "Not listed" }) : el("td", { text: "Place " + row[c] })))), true),
    el("p", { class: "note", text: "The place is the ingredient’s position on the label. Shaded rows are not on every label. “Not listed” can also mean that the label uses another word, such as milk solids and milk powder." }),

    el("h3", { id: "part-nutrition", text: "Nutrition per 100 g" }),
    differenceSwitch(),
    table(["Nutrient", ...names], data.nutrition.filter((row) => names.some((c) => row[c] !== null)).map((row) => {
      const differs = data.findings.some((f) => f.type === "nutritional_difference" && f.topic === row.Nutrient);
      return el("tr", { class: differs ? "differs" : undefined }, el("th", { scope: "row", class: "name", text: nutrient(row, names[0]).name }),
        ...names.map((c) => {
          const n = nutrient(row, c);
          if (n.value === null) return el("td", { class: "none", text: n.text });
          return el("td", {}, n.text, isDoubtful(data, c, row) ? el("span", { class: "gap doubt", text: "Doubtful" }) : gapText(data, row, c));
        }));
    }), true),
    el("p", { class: "note", text: "Shaded rows differ by about 10% or more. “Lower” means compared with the highest label in the row. " + data.doubtful.map((d) => `${d.country}, ${d.nutrient}: ${d.reason}`).join(" ") }),

    fromSodium.length ? el("p", { class: "note", text: `Salt for ${inWords(fromSodium)} is worked out from sodium (sodium × 2.5).` }) : null,

    el("h3", { id: "part-rules", text: "Rule check" }),
    ...data.rule_checks.map((c) => ruleRow(c, c.country + ": " + c.topic.toLowerCase())),
    el("p", { class: "note", text: data.disclaimer }),
  ].filter(Boolean);
}

function findingRow(finding) {
  const proof = finding.evidence.map((e) => {
    const rule = finding.rules.find((r) => r.country === e.country);
    return el("div", { colour: colour(e.country) },
      el("strong", { text: e.country }),
      el("p", { text: "Label says: “" + e.label_text.join(", ") + "”" }),
      el("p", {}, "Source: ", sourceLinks(e.sources), ` (seen on ${longDate(everything.labels[e.country].retrieved)})`),
      rule ? el("p", { text: "Rule check: " + rule.summary }) : null,
      rule ? el("p", {}, rule.rule_verified ? "Rule: " : "Rule, not verified yet: ", link(rule.rule, rule.url)) : null);
  });
  return el("details", {},
    el("summary", {}, kind(finding.type), el("span", { class: "say", text: finding.sentence })),
    finding.note ? el("p", { class: "note", text: finding.note }) : null,
    el("div", { class: "proof" }, ...proof));
}

// ---------- AI search ----------

const EXAMPLES = ["Is vegetable fat allowed in India?", "Can ice cream in India contain palm oil?", "What is emulsifier 476?"];
$("examples").append(...EXAMPLES.map((text) => el("button", {
  type: "button", text, onclick: () => { $("ask-input").value = text; $("ask-form").requestSubmit(); },
})));

const SOURCE_NAMES = { label: "Label from a shop website", compare: "Our comparison", dictionary: "Our dictionary", app: "About this app" };

$("ask-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if ($("ask-button").disabled) return;   // one question at a time
  const question = $("ask-input").value.trim();
  $("ask-button").disabled = true;
  $("ask-button").textContent = "Searching";
  let parts;
  try {
    const data = await askQuestion(question);
    parts = [
      el("p", { class: "big", text: data.answer || data.message }),
      data.answer ? el("p", { class: "note", text: data.message }) : null,
      ...data.sources.map((s) => el("div", { class: "rule" },
        el("div", {}, el("span", { class: "kind" + (s.verified ? " verified" : ""),
          text: s.kind === "rule" ? (s.verified ? "Verified rule" : "Rule not verified yet") : SOURCE_NAMES[s.kind] || "Source" })),
        el("div", {}, el("strong", { text: `[${s.number}] ${s.title}` }), el("p", { text: s.text }), el("p", { class: "note" }, "Source: ", link(s.source, s.url))))),
      el("p", { class: "note", text: "This is not legal or health advice." }),
    ];
  } catch (error) {
    parts = [el("p", { class: "big error", text: error.message })];
  }
  $("answer").replaceChildren(el("h2", { text: question }), ...parts.filter(Boolean));
  $("answer").hidden = false;
  $("ask-button").disabled = false;
  $("ask-button").textContent = "Ask";
  jumpTo($("answer"));
});

// ---------- Upload and check a label ----------

$("upload-button").addEventListener("click", () => $("file").click());
$("drop").addEventListener("click", () => $("file").click());
$("photo-change").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", () => { useFile($("file").files[0]); $("file").value = ""; });
for (const area of [document.querySelector(".photo"), $("view-home")]) {
  area.addEventListener("dragover", (event) => { event.preventDefault(); area.classList.add("over"); });
  area.addEventListener("dragleave", () => area.classList.remove("over"));
  area.addEventListener("drop", (event) => { event.preventDefault(); area.classList.remove("over"); useFile(event.dataTransfer.files[0]); });
}

// Photo reading (OCR) is planned, not built. When the backend has it, send the file there
// and put the text it returns into #check-text, for the user to correct.
async function useFile(file) {
  if (!file) return;
  go("check");
  if (file.type.startsWith("text/") || file.name.endsWith(".txt")) {
    $("check-text").value = (await file.text()).trim().slice(0, 5000);
    $("photo-note").textContent = "Text loaded from " + file.name + ". Check it, then press “Check this label”.";
    return;
  }
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) {
    $("photo-note").textContent = "That file type can’t be shown. Use a JPG, PNG, WebP or .txt file.";
    return;
  }
  URL.revokeObjectURL($("photo").src);
  $("photo").src = URL.createObjectURL(file);
  $("photo").hidden = $("photo-change").hidden = false;
  $("drop").hidden = true;
  $("photo-note").textContent = "The app can’t read photos yet. Type or paste the ingredients you see in the photo. It stays on this device.";
}

$("check-sample").addEventListener("click", () => {
  const sample = { product: "ice_cream", text: "Milk solids, sugar, palm oil, emulsifier (471), stabilisers (412, 407), vanilla flavour", contains: "Milk", fat_g: 11, protein_g: 3.6 };
  $("check-text").value = sample.text;
  $("check-product").value = sample.product;
  $("check-contains").value = sample.contains;
  $("check-fat").value = sample.fat_g;
  $("check-protein").value = sample.protein_g;
  $("check-statement").value = "";
  $("check-form").requestSubmit();
});

$("check-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const list = [...$("check-countries").querySelectorAll("input:checked")].map((box) => box.value);
  const message = (text, wrong) => { $("check-message").textContent = text; $("check-message").classList.toggle("error", Boolean(wrong)); };
  if (!list.length) return message("Tick at least one country.", true);
  const number = (id) => $(id).value === "" ? null : Number($(id).value);
  const label = {
    text: $("check-text").value.trim(), product: $("check-product").value, contains: $("check-contains").value,
    fat_statement: $("check-statement").value, fat_g: number("check-fat"), protein_g: number("check-protein"),
  };
  $("check-button").disabled = true;
  message("Checking…");
  try {
    const answers = await Promise.all(list.map((country) => checkLabel(label, country)));
    $("check-result").replaceChildren(...checkedLabel(label, list, answers));
    $("check-result").hidden = false;
    message("");
    jumpTo($("check-result"));
  } catch (error) {
    $("check-result").hidden = true;
    message(error.message, true);
  }
  $("check-button").disabled = false;
});

function checkedLabel(label, list, answers) {
  const { ingredients, unknown, review, disclaimer } = answers[0];   // the reading is the same for every country
  const product = $("check-product").selectedOptions[0].text.toLowerCase();
  const topics = [...new Set(answers.flatMap((a) => a.rule_checks.map((c) => c.topic)))];
  return [
    el("h2", { text: `Your ${product} label in ${inWords(list)}` }),
    el("div", { class: "summary" },
      el("div", {},
        el("p", { text: `We read ${plural(ingredients.length, "ingredient")}.` + (unknown.length ? ` Our dictionary does not know ${inWords(unknown)}, so a person needs to check ${unknown.length === 1 ? "it" : "them"}.` : " Our dictionary knows them all.") }),
        el("p", { class: "note", text: review })),
      facts([["Ingredients read", String(ingredients.length), true], ["Not in our dictionary", String(unknown.length)],
        ["Total fat", label.fat_g !== null && label.fat_g + " g per 100 g"], ["Protein", label.protein_g !== null && label.protein_g + " g per 100 g"]])),
    el("h3", { text: "Country by country" }),
    table(["Rule", ...list], topics.map((topic) => el("tr", {}, el("th", { scope: "row", class: "name", text: topic }),
      ...answers.map((a) => { const c = a.rule_checks.find((r) => r.topic === topic); return el("td", {}, c ? kind(c.status) : "–"); })))),
    el("h3", { text: "Why" }),
    ...answers.flatMap((a, i) => a.rule_checks.map((c) => ruleRow(c, list[i] + ": " + c.topic.toLowerCase()))),
    el("h3", { text: "Ingredients we read" }),
    table(["Printed on the label", "Standard name", "Type"], ingredients.map((item) => el("tr", { class: item.known ? undefined : "differs" },
      el("th", { scope: "row", class: "name", text: item.text }),
      el("td", {}, item.known ? item.name : "Not known", item.suggestion ? el("span", { class: "note", text: " Did you mean " + item.suggestion + "?" }) : null),
      el("td", { text: item.type })))),
    el("p", { class: "note", text: disclaimer }),
  ];
}

// ---------- Start ----------

async function start() {
  let products;
  try {
    countries = await api("/api/countries");
    if (!Array.isArray(countries)) throw new Error();
    products = await api("/api/products");
  } catch {
    demo = await loadDemo();
    ({ countries, products } = demo);
    $("mode").textContent = "Preview: these are saved results from the CrossLabel backend, 1 January 2027. The labels come from shop websites and are not checked on real packs.";
  }
  $("mode").hidden = !demo;
  everything = await compare(countries.map((c) => c.country));
  $("check-product").append(...products.map((p) => el("option", { value: p.id, text: p.name })));
  $("check-countries").append(...countries.map((c) => {
    const box = el("input", { type: "checkbox", value: c.country, id: "pick-" + c.country.toLowerCase().replace(/\W+/g, "-") });
    box.checked = true;
    return el("label", {}, box, c.country);
  }));
  drawShelf();
  await update();
}
start().catch((error) => { $("show-result").textContent = "Labels could not be loaded"; $("result").replaceChildren(el("p", { class: "note error", text: error.message })); });

// The intro plays once a day. Open the page with #intro at the end to always see it, for example in a demo.
const today = new Date().toDateString();
let seen = null;
try { seen = localStorage.getItem("crosslabel-intro"); localStorage.setItem("crosslabel-intro", today); } catch { /* storage is off */ }
if (location.hash === "#intro" || (!location.hash && seen !== today)) playIntro(show, null);
else { $("intro").hidden = true; show(); }
