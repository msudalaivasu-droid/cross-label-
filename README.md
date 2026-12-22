# CrossLabel

**Same brand. Different country. Different quality?**

CrossLabel compares the labels of one packaged food across countries and shows where ingredients and nutrition differ under the same brand name. Each difference comes with proof: the exact label line, the country's food rule, and its source.

> **Status:** 🚧 Early development (internship project). The design is final and the code is being built in phases; see [Roadmap](#roadmap).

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

Pick a product and the countries to compare. CrossLabel reads each label, compares the ingredients and nutrition, and reports four types of finding:

| Finding | Meaning |
|---|---|
| **Nutrition difference** | Values differ on the nutrition panel (compared per 100 g). |
| **Ingredient substitution** | One country uses a different ingredient. |
| **Permitted variation** | A difference the local rule allows, shown with its citation. Used only when that country's rule is verified. |
| **Rule not met** | A label does not meet a verified local rule. |

Planned features:

- Product and country selection
- Side-by-side ingredient and nutrition comparison
- Evidence card for every finding (label line, rule, source, date)
- **Paste a label**: run the same checks on any milk chocolate label

**Core principle:** no claim without a label line or a cited rule. Finding text comes only from fixed, neutral templates.

## How it works

```
Label files ──► Validate ──► Parse ──► Normalize ──► Compare ──► Apply rules ──► Findings + evidence ──► Web app
  (YAML)                                                            ▲
                                       Ingredient dictionary ───────┤
                                       Country rules ───────────────┘
```

1. **Parse**: split the ingredient list (including nested brackets and percentages) and keep the original text.
2. **Normalize**: map every spelling to one standard name and class (for example, `E442`, `Emulsifier (442)` and `ammonium phosphatide` → one ingredient).
3. **Classify**: apply the country's milk-chocolate rules.
4. **Show the proof**: build each finding with its label line, rule and source.

The system is **data-driven**: labels, ingredient names and country rules live in data files, so adding a new label or country needs no code changes.

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| Language | Python 3.10+ | One language for data, rules, app and tests |
| Data storage | YAML + PyYAML | Human-readable, easy to review, clear git diffs |
| Processing | Python, pandas | Parsing, normalisation and comparison tables |
| Matching | rapidfuzz (suggestions only) | Flags near-matching ingredient names for human approval |
| Web app | Streamlit | Interactive UI in pure Python |
| Testing | pytest | Unit tests and golden tests on every verified label |
| Optional | Neo4j | "Why" trail from a finding to its rule and source |

## Project structure

Planned layout:

```
cross-label-/
├── data/
│   ├── labels/              # one YAML file per label (product + country + version)
│   ├── ingredients.yaml     # ingredient dictionary: spellings → standard name + class
│   ├── rules/               # one YAML file per country (with verified: true/false)
│   └── sources.yaml         # URL, retrieval date and evidence type for every label
├── src/
│   ├── loader.py            # load and validate data files
│   ├── parser.py            # split ingredient text
│   ├── normalizer.py        # map ingredients to standard names
│   ├── nutrition.py         # unit conversion and per-100 g comparison
│   ├── rules.py             # apply country rules
│   ├── findings.py          # build findings from fixed templates
│   └── models.py            # data classes
├── app/
│   └── streamlit_app.py     # web app
├── tests/                   # pytest unit and golden tests
├── requirements.txt
└── README.md
```

## Getting started

> These steps will work once Phase 0 (setup) is merged.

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
streamlit run app/streamlit_app.py
```

## Data sources

Labels are collected from public sources in this order of preference: **pack photo → manufacturer website → retailer listing → crowd-sourced record**. Every label is stored with its source URL and retrieval date.

| Country | Label source | Local rule | Rule status |
|---|---|---|---|
| India | Blinkit, Swiggy Instamart | FSSAI Regulation 2.7.4; FSSAI Labelling & Display 5(2)(b) | Verified |
| United Kingdom | cadbury.co.uk | Under research (EU Directive 2000/36/EC as reference) | Open |
| UAE | Carrefour UAE | Under research | Open |
| Malaysia | Open Food Facts | Not yet checked | Open |

Until a country's rule is verified, its findings stay neutral ("ingredient substitution").

**Licence credit:** Malaysian label data comes from [Open Food Facts](https://world.openfoodfacts.org), licensed under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). Any data derived from it is shared under the same licence.

## Scope

**In scope (MVP):** plain milk chocolate · Cadbury Dairy Milk · India, UK, UAE, Malaysia · four finding types · paste a label.

**Not included:** photo scanning (OCR) · health scores or diet advice · legal judgements · staple foods.

## Roadmap

| Phase | Goal | Status |
|---|---|---|
| 0. Setup | Repository, environment, project structure | ⬜ To do |
| 1. Data | Data schema, validator, first verified labels | ⬜ To do |
| 2. Parse & normalise | Clean, standardised ingredient lists | ⬜ To do |
| 3. Compare & rules | Four finding types with evidence | ⬜ To do |
| 4. Integrate | End-to-end Streamlit app and paste a label | ⬜ To do |
| 5. Polish | Tests, documentation, demo | ⬜ To do |

**After the MVP:** more milk chocolates → more labels and countries → new food types (biscuits, ice creams) → an API for nutrition and shopping apps.

## Team

| Member | Role |
|---|---|
| [m.sudalai] | Backend and data engineering |
| [Mathan kumar ] | Frontend and application development |
| [anusha ] | Integration, testing and documentation |

Internship project (ANUDIP).

## Disclaimer

CrossLabel is based on product labels as listed on the retrieval date shown for each label. Findings describe what labels state and which country rules apply; they are **not legal findings or health advice**. Recipes may have changed since. All product names and trademarks belong to their owners.
