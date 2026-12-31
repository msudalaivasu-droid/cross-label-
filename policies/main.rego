# The one question that Python asks: which checks apply to this label, and what is the result?
package crosslabel

import data.crosslabel.allergens
import data.crosslabel.biscuit
import data.crosslabel.chocolate
import data.crosslabel.ice_cream
import rego.v1

product_check := chocolate.check if input.product == "milk_chocolate"

product_check := ice_cream.check if input.product == "ice_cream"

product_check := biscuit.check if input.product == "biscuit"

checks := [product_check, allergens.check]

# For each country: is the chocolate rule verified?
chocolate_rules := {country: rule.verified | some country, rule in chocolate.rules}
