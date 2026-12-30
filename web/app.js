// The compare page. It only shows things: all comparing is done by the Python backend.

const form = document.getElementById("compare-form");
const button = document.getElementById("compare-button");
const result = document.getElementById("result");

function chosenCountries() {
  return [...form.querySelectorAll("input:checked")].map((box) => box.value);
}

// Part 2: one tick box for each country.
function showCountries(countries) {
  for (const item of countries) {
    const label = make("label", undefined, "country");
    const box = make("input");
    box.type = "checkbox";
    box.value = item.country;
    const words = make("div");
    words.append(make("strong", item.country), make("span", item.pack));
    words.append(make("span", item.verified ? "Checked on a real pack" : "From shop websites, pack not checked"));
    label.append(box, words);
    document.getElementById("countries").append(label);
  }
}

// Part 3: the button works only when two countries are ticked.
function updateButton() {
  const count = chosenCountries().length;
  button.disabled = count < 2;
  say(count < 2 ? "Tick at least two countries." : count + " countries chosen.");
}

// Part 4: one row for each ingredient, one column for each country.
function showIngredients(data) {
  document.getElementById("table-head").replaceChildren(makeHeadRow(["Ingredient", "Type", ...data.countries]));

  const rows = data.ingredients.map((item) => {
    const row = make("tr");
    const name = make("th", item.Ingredient);
    name.scope = "row";
    row.append(name, make("td", item.Type));
    for (const country of data.countries) {
      const place = item[country];
      row.append(place === null ? make("td", "Not listed", "missing") : make("td", place));
    }
    if (data.countries.some((country) => item[country] === null)) row.className = "differs";
    return row;
  });
  document.getElementById("table-body").replaceChildren(...rows);
  document.getElementById("disclaimer").textContent = data.disclaimer;
}

// Part 5: one card for each difference, with its proof inside.
const TYPE_NAMES = {
  permitted_variation: "Permitted variation",
  ingredient_substitution: "Ingredient difference",
  wording_difference: "Different wording",
  check_pack: "Check the pack",
  regulatory_non_compliance: "Rule not met",
};

// The proof for one country: label text, source, date, and the rule if there is one.
function makeProof(proof, rule, label) {
  const box = make("div");
  box.append(make("h4", proof.country));
  box.append(make("p", "Label says: “" + proof.label_text.join(", ") + "”"));
  const source = make("p", "Source: ");
  proof.sources.forEach((item, index) => source.append(index ? ", " : "", makeLink(item.name, item.url)));
  source.append(" (seen on " + label.retrieved + ")");
  box.append(source);
  if (rule) {
    box.append(make("p", "Rule check: " + rule.summary));
    const law = make("p", rule.rule_verified ? "Rule: " : "Rule, not verified yet: ");
    law.append(makeLink(rule.rule, rule.url));
    box.append(law);
  }
  return box;
}

function makeCard(finding, labels) {
  const card = make("article", undefined, "card");
  card.append(make("span", TYPE_NAMES[finding.type] || finding.type, "badge " + finding.type));
  card.append(make("h3", finding.sentence));
  if (finding.note) card.append(make("p", finding.note, "note"));
  const details = make("details");
  const proofs = make("div", undefined, "proof");
  for (const proof of finding.evidence) {
    const rule = finding.rules.find((item) => item.country === proof.country);
    proofs.append(makeProof(proof, rule, labels[proof.country]));
  }
  details.append(make("summary", "See the proof"), proofs);
  card.append(details);
  return card;
}

function showDifferences(data) {
  // Nutrition has its own table: see Part 6.
  const findings = data.findings.filter((finding) => finding.type !== "nutritional_difference");
  document.getElementById("review").textContent = findings.length + " found in the ingredients. " + data.review;
  document.getElementById("cards").replaceChildren(...findings.map((finding) => makeCard(finding, data.labels)));
}

// Part 6: one row for each nutrient. The backend decides which gaps are large and which values are doubtful.
function showNutrition(data) {
  const largeGaps = data.findings.filter((f) => f.type === "nutritional_difference").map((f) => f.topic);
  const isDoubtful = (country, nutrient) =>
    data.doubtful.some((item) => item.country === country && item.nutrient === nutrient);

  document.getElementById("nutrition-head").replaceChildren(makeHeadRow(["Nutrient", ...data.countries]));
  const rows = [];
  for (const item of data.nutrition) {
    if (data.countries.every((country) => item[country] === null)) continue;   // no label prints it
    const row = make("tr");
    const name = make("th", item.Nutrient);
    name.scope = "row";
    row.append(name);
    for (const country of data.countries) {
      if (item[country] === null) row.append(make("td", "Not found", "missing"));
      else if (isDoubtful(country, item.Nutrient)) row.append(make("td", item[country] + " (doubtful)", "doubtful"));
      else row.append(make("td", item[country]));
    }
    if (largeGaps.includes(item.Nutrient)) row.className = "differs";
    rows.push(row);
  }
  document.getElementById("nutrition-body").replaceChildren(...rows);

  const notes = data.doubtful.map((item) => item.country + ", " + item.nutrient + ": doubtful. " + item.reason);
  const fromSodium = data.countries.filter((country) => {
    const printed = data.labels[country].nutrition_per_100g;
    return printed.salt_g === undefined && printed.sodium_mg !== undefined;
  });
  if (fromSodium.length) notes.push("Salt for " + fromSodium.join(", ") + " is worked out from sodium (sodium × 2.5).");
  document.getElementById("nutrition-notes").replaceChildren(...notes.map((text) => make("p", text, "small")));

  const proofs = data.countries.map((country) => {
    const label = data.labels[country];
    const box = make("div");
    box.append(make("h4", country));
    for (const source of label.sources) {
      if (!/nutrition|saturated fat|salt/.test(source.used_for)) continue;   // this source gave other facts
      const line = make("p");
      line.append(makeLink(source.name, source.url), " (for " + source.used_for + ")");
      box.append(line);
    }
    box.append(make("p", "Seen on " + label.retrieved));
    return box;
  });
  document.getElementById("nutrition-proof").replaceChildren(...proofs);
}

form.addEventListener("change", () => {
  result.hidden = true;   // the old result does not match the new choice
  updateButton();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();   // stop the browser from reloading the page
  const question = new URLSearchParams(chosenCountries().map((country) => ["countries", country]));
  button.disabled = true;
  say("Comparing…");
  try {
    const data = await ask("/api/compare?" + question);
    showDifferences(data);
    showIngredients(data);
    showNutrition(data);
    result.hidden = false;
    updateButton();
    result.scrollIntoView({ behavior: "smooth" });
  } catch (error) {
    button.disabled = false;
    say(error.message, true);
  }
});

async function start() {
  try {
    showCountries(await ask("/api/countries"));
    updateButton();
  } catch (error) {
    say(error.message, true);
  }
}

start();
