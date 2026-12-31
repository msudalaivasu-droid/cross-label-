# What a food sold as "ice cream" must contain.
package crosslabel.ice_cream

import data.crosslabel.lib
import rego.v1

rules := {
	"India": {
		"verified": true, "checked_on": "2026-12-30",
		"citation": "FSSAI Food Products Standards and Food Additives Regulations 2011, regulation 2.1.14 (Ice Cream)",
		"url": "https://www.fssai.gov.in/upload/uploadfiles/files/Myth%20buster%20on%20Ice%20cream%20and%20frozen%20dessert%20.pdf",
		"explain": "Plain ice cream in India needs at least 10% milk fat and 3.5% milk protein. The standard does not include vegetable fat such as palm oil. A product made with vegetable fat has its own standard and name, frozen dessert.",
		"min_fat": 10, "min_protein": 3.5, # plain ice cream; medium fat and low fat types have other limits
	},
	"Malaysia": {
		"verified": true, "checked_on": "2026-12-30",
		"citation": "Food Regulations 1985, regulation 116 (Ice cream)",
		"url": "https://faolex.fao.org/docs/pdf/mal27305.pdf",
		"explain": "Ice cream in Malaysia needs at least 10% milk fat, vegetable fat such as palm oil, or a mix of both.",
		"min_fat": 10,
	},
	"United Kingdom": {
		"verified": true, "checked_on": "2026-12-30",
		"citation": "Food Labelling Regulations 1996, revoked by the Food Information Regulations 2014, Schedule 6",
		"explain": "The old UK minimum amounts for ice cream ended by 13 December 2018. We found no minimum amount of fat for ice cream in force now.",
		"url": "https://www.legislation.gov.uk/uksi/2014/1855",
	},
	"UAE": {
		"verified": false, "checked_on": "2026-12-30",
		"citation": "UAE.S GSO 457:2021, Edible Ices",
		"url": "https://uaelegislation.gov.ae/en/legislations/1758/download",
		"open_reason": "We found the name of the standard, but its text has not been read yet.",
	},
}

rule := rules[input.country]

topic := "Ice cream standard"

fats := [f.text | some f in lib.vegetable_fats]

check := lib.open_result(topic, rule) if not rule.verified

check := lib.note(topic, rule, "no_rule", "The old UK minimum amounts for ice cream ended by 13 December 2018. We found no minimum amounts in force now.") if {
	input.country == "United Kingdom"
}

check := lib.result(topic, rule, [india_vegetable_fat, india_fat, india_protein]) if input.country == "India"

check := lib.result(topic, rule, [malaysia_fat]) if input.country == "Malaysia"

india_vegetable_fat := {"check": "vegetable fat", "status": lib.problem, "text": concat("", ["The label lists vegetable fat (", concat(", ", fats), "). The rule makes ice cream from milk products; food with vegetable fat has its own standard, frozen dessert."])} if {
	count(fats) > 0
} else := {"check": "vegetable fat", "status": "cannot_check", "text": concat("", ["Our dictionary does not know: ", concat(", ", lib.unknown), ". A person needs to check these."])} if {
	count(lib.unknown) > 0
} else := {"check": "vegetable fat", "status": "met", "text": "The label lists no vegetable fat."}

# Milk fat can never be more than total fat, so a low total is a problem. A high total proves nothing.
india_fat := {"check": "milk fat", "status": lib.problem, "text": sprintf("Plain ice cream needs at least %v%% milk fat. The label prints %v g total fat per 100 g. Check if the pack says medium fat or low fat.", [rule.min_fat, input.nutrition.fat_g])} if {
	input.nutrition.fat_g < rule.min_fat
} else := {"check": "milk fat", "status": "cannot_check", "text": sprintf("Plain ice cream needs at least %v%% milk fat. The label text does not print milk fat separately.", [rule.min_fat])}

india_protein := {"check": "milk protein", "status": lib.problem, "text": sprintf("Plain ice cream needs at least %v%% milk protein. The label prints %v g total protein per 100 g. Check if the pack says low fat.", [rule.min_protein, input.nutrition.protein_g])} if {
	input.nutrition.protein_g < rule.min_protein
} else := {"check": "milk protein", "status": "cannot_check", "text": sprintf("Plain ice cream needs at least %v%% milk protein. The label text does not print milk protein separately.", [rule.min_protein])}

malaysia_fat := {"check": "fat", "status": "cannot_check", "text": sprintf("Ice cream needs at least %v%% milk fat, vegetable fat or both. No fat value was given.", [rule.min_fat])} if {
	object.get(input.nutrition, "fat_g", null) == null
} else := {"check": "fat", "status": lib.problem, "text": sprintf("Ice cream needs at least %v%% milk fat, vegetable fat or both. The label prints %v g total fat per 100 g.", [rule.min_fat, input.nutrition.fat_g])} if {
	input.nutrition.fat_g < rule.min_fat
} else := {"check": "fat", "status": "met", "text": sprintf("Ice cream needs at least %v%% milk fat, vegetable fat or both. The label prints %v g total fat per 100 g.", [rule.min_fat, input.nutrition.fat_g])}
