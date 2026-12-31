# Product standards for biscuits. Most limits need a laboratory, so a label cannot show them.
package crosslabel.biscuit

import data.crosslabel.lib
import rego.v1

rules := {
	"India": {
		"verified": true, "checked_on": "2026-12-30",
		"citation": "FSSAI Food Products Standards and Food Additives Regulations 2011, regulation 2.4.15(1) (Biscuit)",
		"url": "https://fssai.gov.in/upload/uploadfiles/files/Chapter%202_4_Cereals_and_Cereal_products.pdf",
		"explain": "The biscuit rule in India limits acid-insoluble ash to 0.1% and the acidity of the extracted fat to 2.0%. Only a laboratory can measure these.",
	},
	"Malaysia": {
		"verified": true, "checked_on": "2026-12-30",
		"citation": "Food Regulations 1985, regulation 135 (Flour confection)",
		"url": "https://faolex.fao.org/docs/pdf/mal27305.pdf",
		"explain": "In Malaysia, biscuits come under flour confection. We found no amount in this rule that a label can show. The chocolate on a coated biscuit must follow regulation 279.",
	},
	"United Kingdom": {
		"verified": false, "checked_on": "2026-12-30",
		"citation": "No product standard for biscuits found",
		"url": "https://www.legislation.gov.uk/uksi/2014/1855",
		"open_reason": "We found no UK product standard for biscuits. General labelling rules still apply.",
	},
	"UAE": {
		"verified": false, "checked_on": "2026-12-30",
		"citation": "UAE.S GSO 989/2015, Biscuits",
		"url": "https://uaelegislation.gov.ae/en/legislations/3202/regulations/1535/download",
		"open_reason": "We found the name of the standard, but its text has not been read yet.",
	},
}

rule := rules[input.country]

topic := "Biscuit standard"

check := lib.note(topic, rule, "cannot_check", rule.explain) if rule.verified

check := lib.open_result(topic, rule) if not rule.verified
