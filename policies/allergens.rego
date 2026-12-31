# Allergens that must be shown on the label of any packed food.
package crosslabel.allergens

import data.crosslabel.lib
import rego.v1

rules := {
	"India": {
		"verified": true, "checked_on": "2026-12-30", "how": "separate",
		"citation": "FSSAI Labelling and Display Regulations 2020, regulation 5(14)",
		"url": "https://www.fssai.gov.in/docs/food-law/regulations/Comp_Labelling_Display_Version_IX_04_12_2026.pdf",
		"explain": "A food label in India must declare these allergens separately, for example in a Contains line: gluten cereals such as wheat, crustaceans, milk, egg, fish, peanuts, tree nuts, soybeans and sulphites.",
		"allergens": ["gluten", "crustacean", "milk", "egg", "fish", "peanut", "nut", "soya", "sulphite"],
	},
	"United Kingdom": {
		"verified": true, "checked_on": "2026-12-30", "how": "emphasis",
		"citation": "Regulation (EU) No 1169/2011 as kept in UK law, Article 21 and Annex II",
		"url": "https://www.legislation.gov.uk/eur/2011/1169/annex/II",
		"explain": "A food label in the UK must make 14 allergens stand out in the ingredient list, for example in bold: gluten cereals such as wheat, crustaceans, eggs, fish, peanuts, soybeans, milk, tree nuts, celery, mustard, sesame, sulphites, lupin and molluscs.",
		"allergens": ["gluten", "crustacean", "egg", "fish", "peanut", "soya", "milk", "nut", "celery", "mustard", "sesame", "sulphite", "lupin", "mollusc"],
	},
	"UAE": {
		"verified": false, "checked_on": "2026-12-30",
		"citation": "GSO 2810:2025, Declaration of Food Allergens on Prepackaged Food Labels",
		"url": "https://www.gso.org.sa/store/standards/GSO:948494/GSO%202810:2025?lang=en",
		"open_reason": "The standard is a paid document, and its use in the UAE is not confirmed.",
	},
	"Malaysia": {
		"verified": true, "checked_on": "2026-12-30", "how": "declared",
		"citation": "Food Regulations 1985, regulation 11(1)(ea) and 11(5)",
		"url": "https://faolex.fao.org/docs/pdf/mal27305.pdf",
		"explain": "A food label in Malaysia must declare these allergens: gluten cereals such as wheat, nuts including peanut and soybean, fish, milk and egg.",
		"allergens": ["gluten", "nut", "peanut", "soya", "fish", "milk", "egg"],
	},
}

rule := rules[input.country]

topic := "Allergens"

# Allergens that we know are in the listed ingredients, and that this country's rule names.
found contains i.allergen if {
	some i in input.ingredients
	i.allergen in rule.allergens
}

check := lib.open_result(topic, rule) if not rule.verified

check := lib.note(topic, rule, "not_needed", "We found no ingredient that this rule names as an allergen.") if {
	rule.verified
	count(found) == 0
	count(lib.unknown) == 0
}

check := lib.result(topic, rule, array.concat([one(a) | some a in rule.allergens; a in found], unknown_check)) if {
	rule.verified
	count(found) + count(lib.unknown) > 0
}

one(a) := {"check": a, "status": "met", "text": sprintf("The ingredients include %s, and the label declares it.", [a])} if {
	a in input.contains
} else := {"check": a, "status": lib.problem, "text": sprintf("The ingredients include %s. We did not find it in a separate \"Contains\" line.", [a])} if {
	rule.how == "separate"
} else := {"check": a, "status": "cannot_check", "text": sprintf("The ingredients include %s. It must stand out in the ingredient list, for example in bold, and plain text cannot show this.", [a])} if {
	rule.how == "emphasis"
} else := {"check": a, "status": "cannot_check", "text": sprintf("The ingredients include %s. The text does not show a separate declaration.", [a])}

unknown_check := [{"check": "unknown ingredients", "status": "cannot_check", "text": concat("", ["Our dictionary does not know: ", concat(", ", lib.unknown), ". A person needs to check these for allergens."])}] if {
	count(lib.unknown) > 0
} else := []
