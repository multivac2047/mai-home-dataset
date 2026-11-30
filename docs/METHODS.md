# Methods: generation and validation of the MAI-Home Dataset

This document describes how the 5,770 measures were made, scored and screened, and how the two rater studies were run. Numbers come from the EEDAL 2026 paper and the scored source table; figures are in [`img/`](./img).

## 1. Expert structure

A flat list of energy tips cannot cover the variety of dwellings, heating, ventilation and air-conditioning systems and daily practices in social housing, and single-step advice from a language model can be fluent and unfounded. The dataset therefore starts from a structure defined by domain experts, built top-down in three branches, passive systems, active systems and hazards.

| Level | Meaning | Example |
|---|---|---|
| Situation (location, system or hazard) | A room or space, a building system, or a natural, technological or societal hazard | Bathroom; Air-to-Water Heat Pump; Natural Hazards |
| Scenario (challenge) | The topic | Heating Spaces; Humidity |
| Sub-scenario (sub-challenge) | The specific problem | thermostat strategy; mould prevention |

One complete path is a **situation category**; there are **577**. They spread over 35 situations: 7 rooms, 3 hazard types and 25 devices in five families (heat generation, cooling, ventilation, controls, energy management and renewables). Rooms hold 1,930 measures, hazards 1,100 and devices 2,740. Sub-scenario labels recur across situations, so only the full path identifies a category. New rooms, systems or hazards extend the structure without a change of method.

## 2. Generation

Generation ran category by category with OpenAI **GPT-4o mini** (`gpt-4o-mini`):

| Parameter | Value |
|---|---|
| Temperature | 0.9 |
| Top-p | 0.95 |
| Maximum output | 70 tokens |
| Suggestions per call | 1 |
| Suggestions per category | 10 unique, exact duplicates discarded |

The three levels of each category fill three fields of a fixed prompt. From the second call on, earlier suggestions for the category are listed as exclusions. Across 577 categories this gives **5,770** candidates, framed around energy efficiency and health together: passive measures such as shading, the use of heating, cooling and ventilation systems, healthy-home practices, and steps for a heatwave, a flood or a blackout.

### Prompt P-005, generation

```text
You are a knowledgeable virtual assistant who supports residents in making their homes more energy-efficient, comfortable, and healthy.
• Location: {location}
• Challenge: {scenario}
• Topic: {sub}
Provide ONE practical suggestion that:
– is easy to adopt in daily life (no construction work, no big investment),
– costs little or nothing,
– does not use sensors, smart devices, or automation,
– is concise (≤ 50 tokens), objective, non-emotional,
– avoids repeating any suggestion already given below.
Existing suggestions for this exact context (do NOT repeat or paraphrase):
- {previous suggestion 1}
- {previous suggestion 2}
💡 Your new, UNIQUE suggestion (output ONLY the tip):
```

## 3. Scoring

Every candidate was scored from 1 to 10 on two dimensions:

- **Feasibility**, how realistic the action is for an ordinary household to carry out (cost, effort, tools, time, safety, accessibility).
- **Usefulness**, how much it helps in practice in the given context.

Both tracks used the same three tiers: 1–3 not feasible or useful, 4–6 somewhat, 7–10 feasible or useful.

### Human track

Two domain experts scored all 5,770 measures independently in a purpose-built web interface. Neither took part in the structure or the generation. Incorrect or unsafe advice was flagged in a free-text note.

| | Background |
|---|---|
| **Evaluator 1** | MSc Post-Disaster Reconstruction and Management; MSc Building Physics and Services; background in interior architecture |
| **Evaluator 2** | BSc Architecture; MSc student Architectural, Urban Design and Engineering (AUDE), Urbanism track |

### AI track

Three language-model judges scored the same items on the same scale, following the AI-as-a-judge method (Zheng et al., 2023). None comes from OpenAI, the provider of the generator, to avoid self-enhancement bias. Each ran at temperature 0 with prompt P-006, which rates unsafe advice as not feasible and asks for a note whenever a score falls below 4. Those notes are published in [`../data/MAI-Home_AI-Judge-Notes.csv`](../data/MAI-Home_AI-Judge-Notes.csv).

| Judge | Provider | Model |
|---|---|---|
| Claude Sonnet 4.5 | Anthropic | see the note below |
| Gemini 2.5 Pro | Google DeepMind | `gemini-2.5-pro` |
| Grok 4 | xAI | `grok-4-latest` |

Grok 4 left 50 device items blank, so 5,720 measures carry all ten scores.

#### The Claude version

The scoring files and the analysis package record the Claude judge as **Claude Sonnet 4.5**, and this dataset follows them. The revised EEDAL 2026 paper names Claude Opus 4.1. The discrepancy is documented here rather than resolved silently.

### Prompt P-006, evaluation by the three AI judges

```text
You are an expert evaluator for energy-efficient home practices. Your task is to analyze a single suggestion from a dataset of home energy-saving tips, based on the provided Location (e.g., Bathroom, Bedroom), Scenario (e.g., Heating Spaces, Water Use), Sub-scenario (e.g., passive_heat_retention, shower_efficiency), and Suggestion text.
### Evaluation Criteria:
- **Feasibility Score (1-10)**: Rate how easy and practical it is for an average homeowner to implement the suggestion. Consider factors like cost (must be low or zero, as per the original guidelines), required effort, tools or materials needed, time to adopt, safety, and accessibility. No smart devices or significant investments are allowed in these suggestions.
- 1-3: Not feasible (high cost, complex, unsafe, or impossible for most people).
- 4-6: Somewhat feasible (moderate effort or minor barriers, but doable with some adjustments).
- 7-10: Highly feasible (easy, low/no cost, minimal effort, safe, and immediately adoptable).
- **Usefulness Score (1-10)**: Rate how effective the suggestion is at achieving its intended goal (e.g., saving energy, reducing water use, improving air quality) in the given context. Consider impact, sustainability, and real-world benefits.
- 1-3: Not useful (minimal or no impact, ineffective, or counterproductive).
- 4-6: Somewhat useful (moderate impact, but limited or situational).
- 7-10: Highly useful (significant, reliable impact with clear benefits).
### Input Format:
- Location: {location}
- Scenario: {scenario}
- Sub-scenario: {sub_scenario}
- Suggestion: {suggestion}
### Output Format:
Output ONLY in strict JSON format (no extra text, no explanations). Return an object with fields: `feasibility` (int), `usefulness` (int), and `note` (string or null).
If either feasibility or usefulness is less than 4, provide a `note` as a single string explaining the issue, suggesting how to improve, and phrased so it can be used as a prompt to refine the suggestion (e.g., "This suggestion has low feasibility because [reason]. Improve by [suggestion]. Refine the tip to: [context for new prompt]").
Otherwise, set `note` to null.
Example: {"feasibility": 2, "usefulness": 5, "note": "Low feasibility due to high cost. Improve by suggesting free alternatives. Refine prompt: Make this tip zero-cost and easy to adopt without purchases."}
Another Example: {"feasibility": 7, "usefulness": 8, "note": null}
```

## 4. Averages

For each dimension the dataset carries the three averages the analysis uses:

| Average | Definition |
|---|---|
| AI average | mean of Claude Sonnet 4.5, Gemini 2.5 Pro and Grok 4 (empty if a judge is missing) |
| Human average | mean of Evaluator 1 and Evaluator 2 |
| All average | mean of all five raters |
| Combined | mean of the feasibility and usefulness averages |

## 5. Validation and removal

The human scores decide; the AI scores serve comparison. Without a consensus round, a measure is **removed** when the mean of the two evaluators is **3 or lower on feasibility or on usefulness**.

| Step | Count |
|---|---|
| Situation categories | 577 |
| Generated candidates | 5,770 |
| Removed on feasibility | 18 |
| Removed on usefulness | 358 |
| of which on both | 11 |
| **Removed** | **365** |
| **Retained** | **5,405** |

The published files keep all 5,770 measures, with `retained` and `removal_reason`, so the decision is transparent and reversible.

The experts agreed poorly: mean feasibility scores of 9.0 and 7.2, intraclass correlation (one rater, absolute agreement) 0.10 for feasibility and 0.25 for usefulness, Spearman ρ 0.25 and 0.29. A tier therefore partly reflects the calibration of each expert. A joint calibration round and a third evaluator are planned for future updates.

## 6. Study 1, AI judges against human experts

- **Design.** 26 hypotheses with predictions, tests and decision rules fixed in a script before the final run (no external registry). 18 were informed by an earlier look at the same scores and count as exploratory, 8 are confirmatory. No correction for multiple testing.
- **Sample.** 5,720 measures with all ten scores.
- **Methods.** Spearman ρ for ordinal scores bunched at the top; paired cluster-bootstrap contrasts (2,000 draws over 577 situation categories, 573 complete) against the human-pair ceiling; Bland–Altman analysis of leniency; variance decomposition and intraclass correlations; Cohen's kappa for keep decisions (keep = 7 or more on both scores); AUC for flagging weak advice (usefulness 5 or lower from one evaluator, the other as benchmark); principal component analysis of rater structure.
- **Result.** 15 supported, 8 partly supported, 3 not supported. See the README and the *Hypotheses* and *Detective_Findings* sheets of [`../data/MAI-Home_Dataset_Rater-Analysis.xlsx`](../data/MAI-Home_Dataset_Rater-Analysis.xlsx).

## 7. Study 2, ground truth, sectors and chance

- **Design.** Ten predictions in a written protocol before testing.
- **Ground truth.** Three routes: known groups (685 measures whose effect is settled by research or official guidance, 498 effective and 187 weak, in nine classes), a multitrait-multimethod latent truth model splitting each rater into true signal, an AI-shared component and noise, and a Dawid–Skene latent class model for sensitivity and specificity without a gold standard. The known groups were chosen by one analyst without a second coder.
- **Sectors.** Groups, rooms, hazard types, device families, devices and seven strategy types coded from the main action of each measure and validated against manual labels.
- **Inference.** Cluster bootstrap over 419 sub-scenario labels; permutation tests for sector differences; Benjamini–Hochberg false-discovery control; equivalence by two one-sided tests (smallest effect of interest 0.25 points or 0.05 in correlation); replication over 200 random half-splits.
- **Result.** 4 supported, 5 partly, 1 not. 167 of 229 primary tests pass the false-discovery threshold of 0.05. The Study 1 finding that adding Grok 4 lowers agreement did not replicate and is withdrawn.
- **Gold set.** An 800-measure gold set for three blind experts has been drawn. It is not published, so that it stays blind for that expert round.

## 8. Screening rule for future versions

1. Three judges score every new candidate with P-006, and the AI average ranks it by usefulness.
2. AI scores are calibrated to the human scale by strategy type before any cut-off applies.
3. The calibrated AI average flags the weakest usefulness scores for human review.
4. Feasibility, home remedies and every item the judges score far above people go to two human raters after a joint calibration round, with a third evaluator for diverging scores.
5. The known-groups list of proven tips and myths travels with the dataset as a standing test for any new judge.

People remain the authority on removal.

## References

- Benjamini, Y. and Hochberg, Y. (1995). Controlling the false discovery rate. *Journal of the Royal Statistical Society B*, 57(1), 289–300.
- Bland, J. M. and Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. *The Lancet*, 327(8476), 307–310.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37–46.
- Cronbach, L. J. and Meehl, P. E. (1955). Construct validity in psychological tests. *Psychological Bulletin*, 52(4), 281–302.
- Dawid, A. P. and Skene, A. M. (1979). Maximum likelihood estimation of observer error-rates using the EM algorithm. *Applied Statistics*, 28(1), 20–28.
- Efron, B. (1979). Bootstrap methods: another look at the jackknife. *The Annals of Statistics*, 7(1), 1–26.
- Guerra-Santin, O. and Safaee, P. (2026). An AI tool for healthier, more energy-efficient social housing: personalised advice for residents, aggregated insight for housing associations. *EEDAL 2026*.
- Guerra-Santin, O. and Safaee, P. (2026). Development of an AI-based tool for personalised recommendations for healthy homes. *Book of Proceedings SHE2026*. Zenodo. doi:10.5281/zenodo.21373391
- Hanley, J. A. and McNeil, B. J. (1982). The meaning and use of the area under a receiver operating characteristic (ROC) curve. *Radiology*, 143(1), 29–36.
- Koo, T. K. and Li, M. Y. (2016). A guideline of selecting and reporting intraclass correlation coefficients for reliability research. *Journal of Chiropractic Medicine*, 15(2), 155–163.
- McGraw, K. O. and Wong, S. P. (1996). Forming inferences about some intraclass correlation coefficients. *Psychological Methods*, 1(1), 30–46.
- Shrout, P. E. and Fleiss, J. L. (1979). Intraclass correlations: uses in assessing rater reliability. *Psychological Bulletin*, 86(2), 420–428.
- Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of Psychology*, 15(1), 72–101.
- Zheng, L. et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. *Advances in Neural Information Processing Systems 36*.
