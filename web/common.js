// Small helpers that both pages use.

// Make one HTML element with text in it.
function make(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;   // textContent never runs code hidden in the data
  if (className) element.className = className;
  return element;
}

// Show a message under the button.
function say(text, isError = false) {
  const message = document.getElementById("message");
  message.textContent = text;
  message.classList.toggle("error", isError);
}

// Ask the backend a question and return its answer. With "data", it is sent as a POST.
async function ask(address, data) {
  const options = data && {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
  let response;
  try {
    response = await fetch(address, options);
  } catch {
    throw new Error("The server is not answering. Is uvicorn running?");
  }
  if (response.ok) return response.json();
  const problem = await response.json().catch(() => ({}));
  throw new Error(typeof problem.detail === "string" ? problem.detail + "."
    : "The server could not answer (error " + response.status + ").");
}

function makeLink(text, address) {
  const link = make("a", text);
  link.href = address;
  link.target = "_blank";
  link.rel = "noopener";
  return link;
}

// The top row of a table.
function makeHeadRow(titles) {
  const row = make("tr");
  for (const title of titles) {
    const cell = make("th", title);
    cell.scope = "col";
    row.append(cell);
  }
  return row;
}
