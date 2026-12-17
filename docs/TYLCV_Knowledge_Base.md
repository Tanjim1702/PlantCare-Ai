# Tomato Yellow Leaf Curl Disease (TYLCV) — Knowledge Base Addition

## 1. Disease profile

- **Common name:** Tomato yellow leaf curl disease
- **Abbreviation:** TYLCV
- **Category:** Viral disease
- **Main host in this project:** Tomato
- **Causal agent:** Tomato yellow leaf curl virus, a begomovirus in the family Geminiviridae
- **Known vector:** Whiteflies, especially the *Bemisia tabaci* species complex

## 2. Symptoms represented in the system

The rule base asks about these field observations:

1. Young leaves curl upward and inward.
2. Young leaves show yellowing between veins or along margins.
3. New leaves are unusually small, crumpled or wrinkled.
4. The plant is stunted or less vigorous than healthy plants of the same age.
5. Spaces between leaves (internodes) are shortened.
6. Flowers fall before fruit set.
7. Whiteflies are observed on the plant.

TYLCV symptoms can vary with plant age and cultivar. Whitefly presence is epidemiological support only: it does not prove that a plant is infected. Leaf curl and yellowing can also result from physiological stress, nutrient disorders or other pathogens.

## 3. Observable knowledge-base facts

| Fact key | User-facing meaning | Purpose |
|---|---|---|
| `leaves_curl_upward_inward` | Leaves curl upward and inward | Primary symptom |
| `young_leaves_interveinal_yellowing` | Young leaves yellow between veins / at margins | Primary symptom |
| `leaves_small_crumpled` | Leaves are small and crumpled | Supporting symptom |
| `plant_stunted` | Plant growth is stunted | Supporting whole-plant symptom |
| `internodes_shortened` | Short spaces between leaves | Supporting whole-plant symptom |
| `flower_drop` | Flowers drop before fruit set | Supporting reproductive symptom |
| `whiteflies_observed` | Whiteflies are present | Vector evidence only |

Each fact has a question in `plant_expert/data/facts.json`. The consultation interface supports Yes, No and Unknown; Unknown must not be treated as No.

## 4. IF–THEN rules

**R40 — Initial suspicion**

IF `leaves_curl_upward_inward` AND `young_leaves_interveinal_yellowing`
THEN `suspect_tomato_yellow_leaf_curl`.

**R41 — Small, crumpled leaves support**

IF `suspect_tomato_yellow_leaf_curl` AND `leaves_small_crumpled`
THEN `support_tomato_yellow_leaf_curl`.

**R42 — Stunting and short internodes support**

IF `suspect_tomato_yellow_leaf_curl` AND `plant_stunted` AND `internodes_shortened`
THEN `support_tomato_yellow_leaf_curl`.

**R43 — Vector evidence support**

IF `suspect_tomato_yellow_leaf_curl` AND `whiteflies_observed`
THEN `support_tomato_yellow_leaf_curl`.

Whiteflies are a known vector, but this rule is deliberately only supporting evidence; it is not a stand-alone diagnosis.

**R44 — Likely-match conclusion**

IF `support_tomato_yellow_leaf_curl` AND `flower_drop`
THEN `diagnosis_tomato_yellow_leaf_curl`.

**R45 — Cautious next step**

IF `diagnosis_tomato_yellow_leaf_curl`
THEN `rec_viral_confirmation`.

## 5. Diagnosis logic

1. The user reports observations in the consultation page.
2. Working Memory stores Yes / No / Unknown values.
3. The inference engine applies R40 to identify the characteristic leaf symptom combination.
4. If suspicion is established, R41, R42 or R43 can add supporting evidence.
5. R44 requires flower drop in addition to support before the system returns a likely-match conclusion.
6. R45 adds a cautious recommendation to seek confirmation from an agricultural extension service or plant diagnostic laboratory.

The diagnosis is a rule-based likely match, not a confirmed laboratory diagnosis. If key information is absent or Unknown, the system should remain cautious and may report a possible candidate or insufficient evidence.

## 6. Example explanation shown by the reasoning trace

For a sample with upward/inward leaf curl = Yes, young-leaf yellowing = Yes, stunting = Yes, shortened internodes = Yes, flower drop = Yes:

- R40 infers that TYLCV is suspected from the characteristic leaf pattern.
- R42 adds support because the plant is stunted and internodes are shortened.
- R44 infers a likely match because flowers are dropping before fruit set.
- R45 recommends local expert or laboratory confirmation.

The Explanation Module traces these inferred facts back to the user's original answers and identifies the rules that fired.

## 7. References

- **S5 — University of California Statewide IPM Program.** “Tomato Yellow Leaf Curl.” https://ipm.ucanr.edu/agriculture/tomato/tomato-yellow-leaf-curl/
- **S6 — NC State Extension.** “Tomato Yellow Leaf Curl Virus Plant Disease Factsheet.” https://content.ces.ncsu.edu/tomato-yellow-leaf-curl-virus
- **S7 — Agriculture Victoria.** “Tomato yellow leaf curl virus.” https://agriculture.vic.gov.au/biosecurity/plant-diseases/vegetable-diseases/tomato-yellow-leaf-curl-virus

These references support the symptom pattern, vector information and differential-diagnosis cautions. They do not make the prototype a validated field diagnostic tool. Rules should be reviewed by a plant pathologist or local extension specialist before real-world use.
