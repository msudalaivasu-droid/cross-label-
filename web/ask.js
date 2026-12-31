// The Ask page. The backend searches the sources and checks the AI's answer.

const form = document.getElementById("ask-form");
const button = document.getElementById("ask-button");
const question = document.getElementById("question");
const result = document.getElementById("result");

const EXAMPLES = [
  "Can ice cream in India contain palm oil?",
  "How much vegetable fat can UK milk chocolate have?",
  "Which allergens must a label in Malaysia show?",
];

for (const text of EXAMPLES) {
  const example = make("button", text, "plain");
  example.type = "button";
  example.addEventListener("click", () => { question.value = text; form.requestSubmit(); });
  document.getElementById("examples").append(example);
}

function makeSource(source) {
  const card = make("article", undefined, "card");
  const status = source.kind === "label" ? "Label from a shop website" : source.verified ? "Verified rule" : "Rule not verified yet";
  card.append(make("span", status, "badge" + (source.kind === "rule" && source.verified ? " verified" : "")));
  card.append(make("h3", "[" + source.number + "] " + source.title), make("p", source.text, "note"));
  const link = make("p", "Source: ", "note");
  link.append(makeLink(source.source, source.url));
  card.append(link);
  return card;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (button.disabled) return;   // one question at a time
  button.disabled = true;
  result.hidden = true;
  say("Searching our sources…");
  try {
    const data = await ask("/api/ask", { question: question.value });
    document.getElementById("answer").textContent = data.answer || data.message;
    document.getElementById("answer-note").textContent = data.answer ? data.message : "";
    document.getElementById("sources-title").hidden = data.sources.length === 0;
    document.getElementById("cards").replaceChildren(...data.sources.map(makeSource));
    result.hidden = false;
    say("");
  } catch (error) {
    say(error.message, true);
  }
  button.disabled = false;
});
