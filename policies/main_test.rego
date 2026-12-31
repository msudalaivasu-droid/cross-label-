# Run with the OPA program: opa test policies
package crosslabel_test

import data.crosslabel
import rego.v1

palm(percent) := {"key": "palm_fat", "known": true, "name": "Palm fat", "text": "palm", "position": 1, "family": "vegetable_fat", "allergen": "", "percent": percent}

label(country, product, percent) := {
	"country": country, "product": product, "label_verified": true, "contains": [], "nutrition": {"fat_g": 11},
	"fat_statement": "Contains vegetable fats in addition to cocoa butter", "ingredients": [palm(percent)],
}

test_at_the_limit_passes if crosslabel.product_check.status == "met" with input as label("United Kingdom", "milk_chocolate", 5)

test_above_the_limit_fails if crosslabel.product_check.status == "not_met" with input as label("United Kingdom", "milk_chocolate", 5.1)

# The same ice cream: allowed in Malaysia, not in India.
test_ice_cream_malaysia if crosslabel.product_check.status == "met" with input as label("Malaysia", "ice_cream", null)

test_ice_cream_india if crosslabel.product_check.status == "not_met" with input as label("India", "ice_cream", null)
