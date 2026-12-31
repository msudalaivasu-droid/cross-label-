# Helpers that every policy uses.
package crosslabel.lib

import rego.v1

# A problem seen in a shop listing or a pasted text may be missing or old text.
# So only a label that was checked on a real pack can give "not met".
default problem := "check_pack"

problem := "not_met" if input.label_verified

# The most serious result wins.
order := ["not_met", "check_pack", "cannot_check", "met"]

overall(checks) := [s | some s in order; some c in checks; c.status == s][0]

summary(checks) := concat(" ", [c.text | some c in checks])

vegetable_fats := [i | some i in input.ingredients; i.family == "vegetable_fat"]

unknown := [i.text | some i in input.ingredients; not i.known]

# The rule is known, but we could not read or confirm it.
open_result(topic, rule) := {
	"topic": topic, "country": input.country, "rule": rule.citation, "url": rule.url,
	"rule_verified": false, "checked_on": rule.checked_on, "status": "rule_not_verified",
	"summary": sprintf("The rule for %s is not verified yet. %s", [input.country, rule.open_reason]), "checks": [],
}

result(topic, rule, checks) := {
	"topic": topic, "country": input.country, "rule": rule.citation, "url": rule.url,
	"rule_verified": true, "checked_on": rule.checked_on, "status": overall(checks),
	"summary": summary(checks), "checks": checks,
}

note(topic, rule, status, text) := {
	"topic": topic, "country": input.country, "rule": rule.citation, "url": rule.url,
	"rule_verified": true, "checked_on": rule.checked_on, "status": status, "summary": text, "checks": [],
}
