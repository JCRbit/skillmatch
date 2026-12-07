# E-06 Screening Efficiency Study

## Scope

Study for issue #80 / E-06: estimation of initial screening time reduction using the synthetic SkillMatch dataset.

- Comparison: manual screening vs. SkillMatch-assisted screening.
- Dataset: `data/synthetic/v2/`.
- Data: synthetic only; no real candidate data or personal information.
- Unit of analysis: one candidate-vacancy pair.
- Both scenarios must use exactly the same eligible pairs.
- The 60% reduction is an experimental hypothesis, not a verified result.

## Objective

Estimate the difference in screening effort between a manual review workflow and a workflow assisted by the SkillMatch fit card.

This study is a deterministic simulation based on explicit task-duration assumptions. It is not a measurement of human screening time, a usability study, or evidence of productivity gains in a real recruitment process.

## Dataset

Expected source data:

- 30 synthetic candidates.
- 14 synthetic vacancies.
- 32 synthetic projects.
- 420 possible candidate-vacancy pairs before eligibility checks.

The dataset declares all candidate profiles as `public` and uses `consent-v1`. This is treated only as a synthetic scenario assumption; it does not verify real consent or production authorization.

Project references are validated before the experiment. All 420 candidate-vacancy pairs are included because they pass the structural checks. Invalid references cause report generation to fail rather than silently excluding pairs.

## Eligibility criteria

The study includes all 420 possible candidate-vacancy pairs from the synthetic v2 dataset, subject to the following structural checks:

- Candidate profiles must have `visibility=public`.
- Candidate and vacancy records must contain all required fields.
- Candidate skill lists must not be empty.
- Vacancies must contain at least one essential requirement.
- Candidate project references and skill evidence references must resolve to existing projects belonging to the same candidate.
- Both screening scenarios must use exactly the same candidate-vacancy pairs.

### Data availability and evidence limitations

- All 30 candidate profiles meet the structural eligibility checks.
- All 14 vacancies meet the structural eligibility checks.
- The dataset contains 32 projects, of which 31 are referenced by candidate skills.
- Sixteen projects have `evidence_type=manual_portfolio` but no technical stack information.
- Fifteen other referenced projects have stack information but no `evidence_type`.
- One project (`prj-032`) has no technical stack and is not referenced by any candidate skill.

Project descriptions, declared skills, stack information and project references are synthetic profile information. Their presence does not establish independently verified technical competence.

The value `consent-v1` is treated as a synthetic dataset attribute, not as proof of active discovery consent or production authorization.

No candidate-vacancy pair is excluded solely because a project lacks a technical stack or an `evidence_type`. These limitations must be reflected in the study results.

The eligibility checks establish structural completeness only; they do not establish the validity of candidate skills, the quality of evidence, or real-world recruitment suitability.

## Comparison methodology

### Manual screening scenario

The simulated reviewer:

1. Opens the candidate and vacancy information.
2. Compares essential skills individually.
3. Reviews desirable skills.
4. Consults referenced projects and available evidence.
5. Checks objective conditions.
6. Records a human review conclusion.

### SkillMatch-assisted screening scenario

The simulated reviewer:

1. Opens the candidate-vacancy fit card.
2. Reviews essential requirement states.
3. Reviews desirable requirement states.
4. Consults the evidence and explanations provided by the fit card.
5. Checks objective conditions and pending information.
6. Records a human review conclusion.

Both scenarios represent the same review task and use the same underlying candidate and vacancy information.

The assisted scenario does not automate hiring decisions. `PENDING` means that information is unavailable or evidence is pending; it must not be interpreted as an automatic rejection.

### Project consultation counting

Project consultation time is counted once per unique project within each candidate-vacancy pair.

- Only projects referenced by candidate skills matching the vacancy's essential or desirable requirements are included.
- Projects referenced by multiple required skills are counted once.
- A project referenced by both essential and desirable skills is counted once.
- Projects unrelated to the vacancy requirements are excluded.
- The same set of project IDs is used in both manual and assisted scenarios.
- A project reference indicates a declared relationship between a skill and a project; it does not establish independently verified competence.

The implementation must use unique project IDs when calculating consultation time to prevent double counting.

## Initial duration assumptions

The following values are proposed baseline assumptions, expressed in seconds. They are not observed human timings and must be treated as configurable simulation parameters.

| Task | Manual | Assisted |
|---|---:|---:|
| Open and prepare review | 60 | 30 |
| Review each essential requirement | 20 | 10 |
| Review each desirable requirement | 10 | 5 |
| Consult each referenced project | 45 | 25 |
| Review objective conditions | 20 | 10 |
| Record human conclusion | 30 | 30 |

The simulation must apply the same task definitions and pair-level input data to both scenarios.

## Metrics

For each eligible candidate-vacancy pair:

- Estimated manual screening time.
- Estimated assisted screening time.
- Estimated time difference.
- Estimated percentage reduction.

The percentage reduction is calculated as:

`((manual_time - assisted_time) / manual_time) * 100`

The report must include aggregate results and the number of eligible and excluded pairs.

## Sensitivity analysis

The sensitivity analysis evaluates how changes in the assumed manual and assisted task durations affect the estimated screening-time reduction.

Three scenarios will be calculated using the baseline task-duration assumptions:

| Scenario | Manual durations | Assisted durations | Interpretation |
|---|---:|---:|---|
| Conservative | -25% | +25% | Lower estimated time savings |
| Baseline | Unchanged | Unchanged | Central estimate |
| Optimistic | +25% | -25% | Higher estimated time savings |

For each scenario, the experiment will recalculate:

- Aggregate manual screening time.
- Aggregate assisted screening time.
- Estimated time difference.
- Estimated percentage reduction.

The conservative and optimistic scenarios are assumption stress tests, not confidence intervals or statistically observed outcomes.

The report must show the range of estimated reductions and explain whether the conclusion is sensitive to the assumed task durations.

## Results

The deterministic simulation generated the following results using all 420 structurally eligible candidate-vacancy pairs from synthetic v2.

| Metric | Baseline result |
|---|---:|
| Candidate-vacancy pairs | 420 |
| Estimated manual screening time | 140,070 seconds |
| Estimated assisted screening time | 77,250 seconds |
| Estimated time saved | 62,820 seconds |
| Estimated screening-time reduction | 44.85% |

### Sensitivity results

| Scenario | Estimated reduction |
|---|---:|
| Conservative | 8.08% |
| Baseline | 44.85% |
| Optimistic | 66.91% |

The estimated reduction varies substantially with the assumed task durations. The baseline simulation does not reach the 60% target.

These figures are modelled estimates, not observed human screening times. They must not be interpreted as proof that SkillMatch reduces real-world screening time by 44.85%, or that the 60% target has been achieved.

The generated machine-readable report is available at `data/evaluation/e06-screening-efficiency-study.json`.

## Reproducibility

The implementation must:

- Pin the input dataset version to synthetic v2.
- Validate required input files and references.
- Use deterministic calculations.
- Record the assumptions and dataset fingerprint in the generated report.
- Provide a check mode to detect stale generated artifacts.
- Include automated tests for calculations, input validation, reproducibility, and report consistency.

## Limitations

- Task durations are assumptions, not human observations.
- The dataset is synthetic and does not represent a real recruitment population.
- The simulation does not measure decision quality, fairness, usability, or hiring outcomes.
- The presence of a fit card does not prove that a reviewer can complete a task faster.
- Synthetic `consent-v1` does not verify real candidate consent or production authorization.
- The 60% reduction target remains unverified until an appropriately designed human evaluation provides observed timings.

## Acceptance checklist

- [x] Manual and assisted workflows are explicitly defined.
- [x] Both scenarios use the same eligible candidate-vacancy pairs.
- [x] Eligibility and exclusion reasons are documented.
- [x] Duration assumptions are explicit and configurable.
- [x] Estimated times and percentage reduction are calculated.
- [x] Sensitivity analysis is included.
- [x] Results are reproducible and covered by automated tests.
- [x] Limitations are clearly documented.
- [x] The 60% target is not presented as a verified result.
- [x] Requirements traceability remains `NOT_VERIFIED` for real screening-time reduction.
