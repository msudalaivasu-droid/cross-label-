# Vegetable fat in milk chocolate.
package crosslabel.chocolate

import data.crosslabel.lib
import rego.v1

rules := {
	"India": {
		"verified": true, "checked_on": "2026-12-29",
		"citation": "FSSAI Food Products Standards and Food Additives Regulations 2011, regulation 2.7.4 (Chocolate)",
		"url": "https://www.fssai.gov.in/upload/uploadfiles/files/Chapter%202_7%20(Sweets%20and%20Confectionary).pdf",
		"explain": "Milk chocolate in India may contain vegetable fat other than cocoa butter, up to 5% of the finished product. The label must say that it contains cocoa butter equivalent or vegetable fat in addition to cocoa butter.",
		"max_percent": 5,
		"permitted_fats": [], # the rule describes the kind of fat and names no list
		"statement": "Contains cocoa butter equivalent / vegetable fat in addition to cocoa butter",
		"statement_words": [["cocoa butter equivalent", "vegetable fat"], ["in addition to cocoa butter"]],
	},
	"United Kingdom": {
		"verified": true, "checked_on": "2026-12-29", # applies to England; other UK nations have their own versions
		"citation": "Cocoa and Chocolate Products (England) Regulations 2003, regulations 3, 6 and 7 and Schedule 2",
		"url": "https://www.legislation.gov.uk/uksi/2003/1659",
		"explain": "Milk chocolate in the UK may contain up to 5% of six named vegetable fats: illipe, palm oil, sal, shea, kokum and mango kernel. The label must say: contains vegetable fats in addition to cocoa butter.",
		"max_percent": 5,
		"permitted_fats": ["illipe_fat", "palm_fat", "sal_fat", "shea_fat", "kokum_fat", "mango_kernel_fat"],
		"statement": "Contains vegetable fats in addition to cocoa butter",
		"statement_words": [["vegetable fat"], ["in addition to cocoa butter"]],
	},
	"UAE": {
		"verified": false, "checked_on": "2027-01-01",
		"citation": "UAE.S GSO 567:2021, Cocoa and its products - chocolate",
		"url": "https://gso.org.sa/store/standards/GSO:781054/GSO%20567:2021?lang=en",
		"open_reason": "The standard is a paid document. We read its 2024 amendment, which says nothing about vegetable fat. We asked the UAE standards office on 1 January 2027.",
	},
	"Malaysia": {
		"verified": false, "checked_on": "2027-01-01",
		"citation": "Food Regulations 1985, regulations 279 (Chocolate) and 281 (Milk chocolate)",
		"url": "https://faolex.fao.org/docs/pdf/mal27305.pdf",
		"open_reason": "Regulation 279 has a 5 per cent limit for chocolate, but regulation 281 for milk chocolate does not mention vegetable fat. We asked the Ministry of Health of Malaysia on 1 January 2027 if the limit also covers milk chocolate.",
	},
}

rule := rules[input.country]

topic := "Vegetable fat"

fats := lib.vegetable_fats

unnamed := {"fractionated_fat", "unnamed_fat"} # the label does not say which plant the fat comes from

check := lib.note(topic, rule, "not_needed", "The label lists no vegetable fat, so this rule is not needed.") if {
	count(fats) == 0
	count(lib.unknown) == 0
}

# An unknown ingredient could be a vegetable fat, so we never say "no vegetable fat" here.
check := lib.note(topic, rule, "cannot_check", text) if {
	count(fats) == 0
	count(lib.unknown) > 0
	text := concat("", ["We found no vegetable fat, but our dictionary does not know: ", concat(", ", lib.unknown), ". A person needs to check these."])
}

check := lib.open_result(topic, rule) if {
	count(fats) > 0
	not rule.verified
}

check := object.union(lib.result(topic, rule, [amount, kind, statement]), {"limit": rule.max_percent}) if {
	count(fats) > 0
	rule.verified
}

# Fats of one group share one printed amount, so each place on the label counts once.
printed := sum([p | some p in {f.position: f.percent | some f in fats}]) if {
	every f in fats { is_number(f.percent) }
}

amount := {"check": "amount", "status": "met", "text": sprintf("The rule permits vegetable fat up to %v%%. The label prints %v%%.", [rule.max_percent, printed])} if {
	printed <= rule.max_percent
} else := {"check": "amount", "status": lib.problem, "text": sprintf("The rule permits vegetable fat up to %v%%. The label prints %v%%, which is above the limit.", [rule.max_percent, printed])} if {
	printed > rule.max_percent
} else := {"check": "amount", "status": "cannot_check", "text": sprintf("The rule permits vegetable fat up to %v%%. The label text does not print the amount.", [rule.max_percent])}

not_listed := [f.name | some f in fats; f.known; not f.key in unnamed; not f.key in rule.permitted_fats]

not_known := [f.text | some f in fats; not f.known]

kind := {"check": "kind of fat", "status": "cannot_check", "text": "The rule names no list of fats. It describes the kind of fat, which a label cannot show."} if {
	count(rule.permitted_fats) == 0
} else := {"check": "kind of fat", "status": lib.problem, "text": concat("", ["Not on the rule's list: ", concat(", ", not_listed), "."])} if {
	count(not_listed) > 0
} else := {"check": "kind of fat", "status": "check_pack", "text": concat("", ["Our dictionary does not know: ", concat(", ", not_known), ". A person needs to check it."])} if {
	count(not_known) > 0
} else := {"check": "kind of fat", "status": "cannot_check", "text": "The label does not name the source of its vegetable fat, so it cannot be matched to the rule's list."} if {
	some f in fats
	f.key in unnamed
} else := {"check": "kind of fat", "status": "met", "text": "Every vegetable fat named on the label is on the rule's list."}

has_statement if {
	every choices in rule.statement_words {
		some phrase in choices
		contains(lower(input.fat_statement), phrase)
	}
}

statement := {"check": "statement", "status": "met", "text": "The label carries the required statement."} if {
	has_statement
} else := {"check": "statement", "status": lib.problem, "text": sprintf("The required statement was not found: \"%s\".", [rule.statement])}
