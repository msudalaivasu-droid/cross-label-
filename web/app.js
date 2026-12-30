// The page only shows things. All comparing is done by the Python backend.

const form = document.getElementById("compare-form");
const button = document.getElementById("compare-button");
const message = document.getElementById("message");
const result = document.getElementById("result");

// Make one HTML element with text in it.
function make(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;   // textContent never runs code hidden in the data
  if (className) element.className = className;
  return element;
}

function say(text, isError = false) {
  message.textContent = text;
  message.classList.toggle("error", isError);
}

// Ask the backend a question and return its answer.
async function ask(address) {
  let response;
  try {
    response = await fetch(address);
  } catch {
    throw new Error("The server is not answering. Is uvicorn running?");
  }
  if (!response.ok) throw new Error("The server could not answer (error " + response.status + ").");
  return response.json();
}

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
  const headRow = make("tr");
  for (const title of ["Ingredient", "Type", ...data.countries]) {
    const cell = make("th", title);
    cell.scope = "col";
    headRow.append(cell);
  }
  document.getElementById("table-head").replaceChildren(headRow);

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
  result.hidden = false;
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
    showIngredients(await ask("/api/compare?" + question));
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
