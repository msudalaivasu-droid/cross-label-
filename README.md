# CrossLabel

**Same brand. Different country. Different quality?**

CrossLabel compares the labels of one packaged food across countries and shows where ingredients and nutrition differ under the same brand name. Each difference comes with proof: the exact label line, the country's food rule, and its source.

**Try the app:** https://crosslabel.onrender.com (the first start can take about one minute)

> **Status:** Online (internship project). The comparison of four Dairy Milk labels, the label check and the AI search work. The labels are not yet checked against real packs. The UAE rules and the Malaysia milk chocolate rule are still open. See [Roadmap](#roadmap).

**Latest documents:** [Presentation](docs/CrossLabel_Presentation.pdf) · [Technical documentation](docs/CrossLabel_Technical.pdf) · [Workflow document](docs/CrossLabel_Workflow.pdf) · [all files](docs/README.md)

---

## Table of contents

- [The problem](#the-problem)
- [What CrossLabel does](#what-crosslabel-does)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Data sources](#data-sources)
- [Scope](#scope)
- [Roadmap](#roadmap)
- [Team](#team)
- [Disclaimer](#disclaimer)

---

## The problem

A brand can sell a product under the same name with different ingredients and nutrition in each country. Shoppers can't easily tell because:

- each country's label sits on a different website, in a different format;
- each country has its own food rules (for example, on vegetable fat in milk chocolate);
- no tool shows the labels side by side, with proof.

**Starting question:** Is Cadbury Dairy Milk in India the same as in the UK, UAE and Malaysia?

## What CrossLabel does

Pick a product and the countries to compare. CrossLabel reads each label, compares the ingredients and nutrition, and reports these types of finding:

| Finding | Meaning |
|---|---|
| **Nutrition difference** | Values differ on the nutrition panel (compared per 100 g). |
| **Ingredient substitution** | One country uses a different ingredient. |
| **Permitted variation** | A difference the local rule allows, shown with its citation. Used only when that country's rule is verified. |
| **Rule not met** | A label does not meet a verified local rule. Given only when the label was checked on a real pack. |
| **Different wording** | The labels use different words for the same kind of ingredient, such as milk solids and milk powder. |
| **Check the pack** | A shop listing shows a possible problem that needs a look at a real pack. |

Features:

- Product and country selection
- Side-by-side ingredient and nutrition comparison
- Evidence card for every finding (label line, rule, source, date)
- **Check a label**: type or paste any milk chocolate, ice cream or biscuit label and check it against one or more countries' rules. A photo can be shown next to the form, but the app cannot read it yet
- **Ask AI**: type a question in the search box; AI answers only from the data in this app: products, comparisons, ingredients, rules and the app itself, with links (RAG)

**Core principle:** no claim without a label line or a cited rule. Finding text comes only from fixed, neutral templates. The Rego rules decide; the AI only explains.

## How it works

```
Label files ──► Validate ──► Parse ──► Normalize ──► Compare ──► Apply rules ──► Findings + evidence ──► Web app
  (YAML)                                                            ▲
                                       Ingredient dictionary ───────┤
                                       Country rules ───────────────┘
```

1. **Parse**: split the ingredient list (including nested brackets and percentages) and keep the original text.
2. **Normalize**: map every spelling to one standard name and class (for example, `E442`, `Emulsifier (442)` and `ammonium phosphatide` → one ingredient).
3. **Apply the rules**: ask the Rego policies which of the country's rules the label meets.
4. **Show the proof**: build each finding with its label line, rule and source.

Labels and ingredient names live in YAML files, and country rules live in Rego files. The rules can be changed without touching the Python code.

The **AI search** works separately: it searches the app's own data, the AI writes an answer from only what was found, and the code checks the source numbers and figures in that answer (RAG).

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| Language | Python 3.11+ | One language for data, rules, app and tests |
| Data storage | YAML + PyYAML | Labels and ingredient names that people can read and correct |
| Processing | Python | Parsing, normalisation and comparison tables |
| Matching | difflib (suggestions only) | Suggests a near-matching name for a person to approve |
| Rule engine | Rego (the policy language of Open Policy Agent), run with regopy | Rules are separate from the Python code and can be tested alone |
| Search for AI answers | BM25, written in Python | Finds the right rule or label; small and easy to explain |
| AI answers | Any OpenAI-style API, Google Gemini by default | Explains what the search found; never decides a rule |
| Backend API | FastAPI | Sends the comparison to the front-end as JSON |
| Front-end | HTML, CSS, JavaScript | Our own design, with full control |
| Testing | pytest | Checks the parser, comparison, rules, API and AI answer checks |

## Project structure

Current layout:

```
cross-label-/
├── data/
│   ├── labels/              # one YAML file per country label, with its sources
│   ├── app_info.yaml        # what the AI search may say about the app
│   └── ingredients.yaml     # ingredient dictionary: spellings → standard name
├── policies/                # the rules, in Rego: chocolate, ice cream, biscuit, allergens
├── src/
│   ├── loader.py            # load and check data files
│   ├── parser.py            # split ingredient text
│   ├── normalizer.py        # match ingredients to standard names
│   ├── compare.py           # ingredient and nutrition tables
│   ├── policy.py            # ask the Rego policies which rules a label meets
│   ├── findings.py          # findings with proof, from fixed sentences
│   ├── library.py           # everything the AI search may use, and the search
│   ├── ask.py               # the AI answer, and the check of that answer
│   ├── limit.py             # limits the AI questions, to protect the free quota
│   └── api.py               # backend API for the front-end
├── web/                     # front-end
│   ├── index.html           # sign-in, compare and check a label
│   ├── app.js               # shows the backend's answers
│   ├── intro.js             # the logo intro
│   ├── demo-data.js         # saved answers, used when the backend is off
│   └── style.css            # the design
├── tests/                   # pytest tests
├── docs/                    # latest presentation and documents
├── .env.example             # copy to .env for AI answers
├── pytest.ini
├── render.yaml              # settings for hosting on Render
├── requirements.txt
└── README.md
```

## API

| Address | What it gives |
|---|---|
| `GET /api/countries` | Countries, pack, and whether the label and the rule are verified |
| `GET /api/compare?countries=India&countries=UAE` | Ingredient table, findings with proof, rule checks, nutrition |
| `POST /api/read-label` | The ingredients of a pasted label |
| `GET /api/products` | The products that have rules |
| `POST /api/check-label` | A pasted label checked against one country's rules |
| `POST /api/ask` | An answer from our own sources, or "no verified source" |

Try them at `http://localhost:8000/docs`.

## Getting started

Needs Python 3.11 or newer.

```bash
# 1. Clone the repository
git clone https://github.com/msudalaivasu-droid/cross-label-.git
cd cross-label-

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the tests
pytest

# 5. Start the app
uvicorn src.api:app --reload
# then open http://localhost:8000 (API guide: http://localhost:8000/docs)
```

### Turn on AI answers (optional)

1. Get a free key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Copy `.env.example`, name the copy `.env`, and put the key after `LLM_API_KEY=`.
3. Restart the server.

If the first AI model is busy, the app tries a second one. The server window shows the real reason of a problem.

Never share the key or upload `.env`. Without a key, the AI search still shows the matching sources. Do not type personal data into the search box: on the free plan, Google may use the text to improve its products.

### Put it online

`render.yaml` holds the settings for [Render](https://render.com). Create a Blueprint from this repository and enter the AI key when Render asks for it. Never write the key in a file. One visitor can ask 5 AI questions a minute, and all visitors together 150 a day.

### Sign-in

The sign-in screen is a design preview. There are no accounts yet: nothing typed there is checked, saved or sent. Every button on it opens the app.

## Data sources

Labels are collected from public sources in this order of preference: **pack photo → manufacturer website → retailer listing → crowd-sourced record**. Every label is stored with its source URL and retrieval date.

| Country | Label source | Local rule (vegetable fat) | Rule status |
|---|---|---|---|
| India | bigbasket, Open Food Facts | FSSAI Regulation 2.7.4 | Verified |
| United Kingdom | Sainsbury's, Asda | Cocoa and Chocolate Products (England) Regulations 2003 | Verified |
| UAE | Spinneys, Lulu, Carrefour UAE, noon | UAE.S GSO 567:2021 | Open: paid document; standards office asked on 1 January 2027 |
| Malaysia | Lotus's, Vodus | Food Regulations 1985, regulations 279 and 281 | Open: regulation 281 for milk chocolate does not mention vegetable fat; Ministry of Health asked on 1 January 2027 |

### Rules by product

| Rule | India | United Kingdom | UAE | Malaysia |
|---|---|---|---|---|
| Vegetable fat in milk chocolate | ✅ Up to 5%, with a statement | ✅ Up to 5%, six named fats, with a statement | ⬜ GSO 567:2021 not read | ⬜ Not clear for milk chocolate |
| Ice cream | ✅ 10% milk fat, 3.5% milk protein, no vegetable fat (plain type) | ✅ No minimum found in force | ⬜ GSO 457:2021 not read | ✅ 10% milk fat, vegetable fat or both |
| Biscuit | ✅ Laboratory limits only | ⬜ No product standard found | ⬜ GSO 989/2015 not read | ✅ No amount that a label can show |
| Allergens | ✅ Regulation 5(14) | ✅ Annex II, 14 allergens | ⬜ GSO 2810:2025 not read | ✅ Regulation 11(5) |

✅ read on an official site · ⬜ open. Links are in the files in `policies/`.

"Verified" means that we read the rule on an official site. A food technologist has not reviewed the findings yet.

Until a country's rule is verified, its findings stay neutral ("ingredient substitution").

**Licence credit:** The allergen data for India comes from [Open Food Facts](https://world.openfoodfacts.org), licensed under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). Any data derived from it is shared under the same licence.

## Scope

**In scope (MVP):** comparing Cadbury Dairy Milk in India, UK, UAE and Malaysia · checking a pasted milk chocolate, ice cream or biscuit label.

**Not included:** real user accounts · photo scanning (OCR) · health scores or diet advice · legal judgements · staple foods.

## Roadmap

| Phase | Goal | Status |
|---|---|---|
| 0. Setup | Repository, environment, project structure | ✅ Done |
| 1. Data | Data schema, validator, first labels | 🟡 Data collected; packs not verified |
| 2. Parse & normalise | Clean, standardised ingredient lists | ✅ Done for four labels |
| 3. Compare & rules | Findings with evidence | 🟡 Built; UAE rules and Malaysia milk chocolate rule open |
| 4. Integrate | Backend API and our own front-end | ✅ Done |
| 5. AI | AI search with RAG and an AI model | ✅ Done |
| 6. Polish | Tests, documentation, demo | 🟡 206 tests pass; documentation in progress |
| 7. Deploy | Put the app online | ✅ Done: [crosslabel.onrender.com](https://crosslabel.onrender.com) |

**After the MVP:** more milk chocolates → country comparisons for biscuits and ice creams → more countries → an API for nutrition and shopping apps.

## Team

| Member | Role | Responsible for |
|---|---|---|
| [M. Sudalai](https://github.com/msudalaivasu-droid) | Team leader, technical | Backend, rule engine, AI, integration, GitHub |
| [Mathan Kumar M](https://github.com/mathan2206) | Front-end design | Page design, screens, phone view, demo screens |
| [Anusha](https://github.com/aanushaanusha021-code) | Database manager | Label data, ingredient dictionary, sources, data checks |

Testing and documentation are shared by all three members.

Internship project (ANUDIP).

## Disclaimer

CrossLabel is based on product labels as listed on the retrieval date shown for each label. Findings describe what labels state and which country rules apply; they are **not legal findings or health advice**. Recipes may have changed since. All product names and trademarks belong to their owners.
