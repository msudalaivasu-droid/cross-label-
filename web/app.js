// Step 1: ask the backend for the countries and show them on the page.
async function showCountries() {
  const message = document.getElementById("message");
  try {
    const response = await fetch("/api/countries");
    if (!response.ok) throw new Error("The server answered " + response.status);
    const countries = await response.json();
    message.textContent = countries.length + " countries loaded";
    for (const item of countries) {
      const line = document.createElement("li");
      line.textContent = item.country + " (" + item.pack + ")";
      document.getElementById("countries").append(line);
    }
  } catch (error) {
    message.textContent = "Could not load the countries. " + error.message;
  }
}

showCountries();
