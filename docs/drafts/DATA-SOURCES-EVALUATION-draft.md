# Data Sources Evaluation (draft)

> **Status:** DRAFT — for team/PO review. No external data imported into the product.
> **Date:** 2026-12-01
> **Related:** REUSE_REGISTER.csv, legacy audit, DataScope (separate project), Tecnoempleo (legacy reference)

## 1) Scope

Evaluate whether external data sources (TinderJobs/Tecnoempleo legacy, DataScope) can be used for SkillMatch: synthetic generation, pseudoanonymization, or model training.

## 2) Sources evaluated

| Source | Type | Evidence | License/ToS | Risk | Recommendation |
|---|---|---|---|---|---|
| Tecnoempleo scraped data (TinderJobs legacy) | Real job postings scraped into CSV | `docs/legacy-audit/01-repository-inventory.md`, `02-architecture-and-data-flow.md`, `03-dependencies-and-licensing.md`; robots.txt checked 2026-12-01 | ToS/permission not verified; robots.txt exists but does not grant scraping/reuse permission | **High** | **DO_NOT_REUSE** raw data. At most reference aggregated patterns; do not import into product. |
| DataScope `linkedin_data_normalized.csv` / postings | Real LinkedIn-derived postings (company, description, URLs) | https://github.com/juandelaf1/DataScope inspected 2026-12-01 | DataScope repo MIT, but underlying data sources have separate terms/ToS; LinkedIn ToS risk | **High** | **Do not import** raw postings. No pseudoanonymization as shortcut. |
| DataScope aggregated salary datasets (Kaggle DS, Spain unified, Eurostat PPP/GDP) | Aggregated/public/third-party datasets | DataScope README/data inspected 2026-12-01 | Mixed: verify per source (Kaggle, Manfred, Glassdoor, Eurostat) | **Medium** | Use only as **parameter reference** for synthetic generation (ranges/distributions), with source attribution and license check. |
| Eurostat PPP/population/GDP | Public statistical data | DataScope `data/eurostat/` | Verify Eurostat reuse terms | **Low-Medium** | Preferred reference for macro/salary normalization if terms allow. |

## 3) Tecnoempleo robots.txt (checked 2026-12-01)

- URL: https://www.tecnoempleo.com/robots.txt
- Observed: `User-agent: *` disallows specific paths (`/graficos_estadisticas/`, `/imagenes/`, `/politicas/`, `/profesionales/`, `/matomo/`, etc.); does not explicitly blanket-disallow all listing pages. Blocks some AI bots (AnthropicBot, Claude*, GPTBot). Bingbot crawl-delay 5. Sitemap declared.
- **Interpretation:** robots.txt is not legal permission to scrape/reuse. ToS/legal review still required. Do not use scraped Tecnoempleo data in SkillMatch.

## 4) Recommendation for SkillMatch

1. **Do not import** raw Tecnoempleo or LinkedIn posting data into SkillMatch.
2. **Do not rely on pseudoanonymization** of real postings as a safe shortcut.
3. **Allowed direction:** generate **100% synthetic** datasets parameterized by aggregated, licit statistics (role/seniority/salary ranges, modality distributions), with seed, manifest, quality report, and source attribution.
4. **If training/evaluation:** prefer synthetic + curated gold set; any real external data requires explicit license, provenance, and PO/legal approval.
5. **Traceability:** update `docs/REUSE_REGISTER.csv` / decision log only after human review.

## 5) Open decisions (need PO/team)

- [ ] Confirm whether any aggregated DataScope source has approved license for parameter extraction.
- [ ] Confirm Tecnoempleo ToS/legal position before any reuse, even aggregated.
- [ ] Decide if a synthetic v3 dataset calibrated by approved aggregates is worth creating for M4 demo.
