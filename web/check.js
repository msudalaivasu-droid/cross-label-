// The "check a label" page. The backend reads the text and checks the rule.

const form = document.getElementById("check-form");
const button = document.getElementById("check-button");
const result = document.getElementById("result");
const country = document.getElementById("country");
const text = document.getElementById("text");
const statement = document.getElementById("statement");

// What each answer of the backend means, in plain words.
const STATUS = {
  met: "Passes the checks we can make",
  cannot_check: "A label cannot show everything",
  check_pack: "Look at the real pack",
  not_met: "Rule not met",
  rule_not_verified: "Rule not verified yet",
  not_needed: "No vegetable fat listed",
};
const CHECK_NAMES = { "amount": "Amount", "kind of fat": "Kind of fat", "statement": "Sentence on the pack" };
const CHECK_RESULT = { met: "OK", cannot_check: "cannot be checked", check_pack: "look at the pack", not_met: "not met" };

function showRule(check) {
  const card = make("article", undefined, "card");
  card.append(make("span", STATUS[check.status], "badge " + check.status));
  if (check.checks.length) {
    const list = make("ul", undefined, "checks");
    for (const item of check.checks) {
      const line = make("li");
      line.append(make("strong", CHECK_NAMES[item.check] + ": " + CHECK_RESULT[item.status]), item.text);
      list.append(line);
    }
    card.append(list);
  } else {
    card.append(make("h3", check.summary));
  }
  const law = make("p", check.rule_verified ? "Rule: " : "Rule, not verified yet: ", "note");
  law.append(makeLink(check.rule, check.url));
  card.append(law);
  document.getElementById("rule-card").replaceChildren(card);
}

// Fats of one group share one printed amount, so we say "together".
function printedAmount(item, all) {
  if (!item.declared) return "";
  const shared = all.filter((other) => other.position === item.position).length > 1;
  return " (" + item.declared + (shared ? " together)" : ")");
}

function showIngredients(data) {
  document.getElementById("unknown").textContent = data.unknown.length
    ? "Not in our dictionary: " + data.unknown.join(", ") + ". We do not guess these."
    : "Every ingredient is in our dictionary.";
  document.getElementById("table-head").replaceChildren(makeHeadRow(["Place", "On the label", "Standard name", "Type"]));
  document.getElementById("table-body").replaceChildren(...data.ingredients.map((item) => {
    const row = make("tr", undefined, item.known ? "" : "differs");
    row.append(make("td", item.position), make("td", item.text + printedAmount(item, data.ingredients)));
    if (item.known) row.append(make("td", item.name));
    else row.append(make("td", item.suggestion ? "Unknown. Did you mean " + item.suggestion + "?" : "Unknown", "missing"));
    row.append(make("td", item.type));
    return row;
  }));
}

form.addEventListener("input", () => { result.hidden = true; say(""); });   // the old result no longer fits

document.getElementById("example-button").addEventListener("click", () => {
  text.value = "Sugar, milk powder, cocoa butter, cocoa mass, vegetable fats (palm, shea) (4%), emulsifier (E442), flavouring";
  statement.value = "Contains vegetable fats in addition to cocoa butter";
  country.value = "United Kingdom";
  result.hidden = true;
  say("This is a made-up label, not a real product.");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  say("Checking…");
  try {
    const data = await ask("/api/check-label", { country: country.value, text: text.value, fat_statement: statement.value });
    showRule(data.rule_check);
    showIngredients(data);
    document.getElementById("review").textContent = data.review;
    document.getElementById("disclaimer").textContent = data.disclaimer;
    result.hidden = false;
    say("");
    result.scrollIntoView({ behavior: "smooth" });
  } catch (error) {
    result.hidden = true;
    say(error.message, true);
  }
  button.disabled = false;
});

async function start() {
  try {
    for (const item of await ask("/api/countries")) country.append(new Option(item.country));
    button.disabled = false;
  } catch (error) {
    say(error.message, true);
  }
}

start();
