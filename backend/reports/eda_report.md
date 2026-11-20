# Exploratory Data Analysis: arXiv Research Papers

## Dataset overview

- **Source file:** `data/raw/arxiv_papers.csv` (read-only during this analysis).
- **Records and fields:** 5,000 rows × 8 source fields.
- **Publication date range:** 2022-01-01 to 2026-11-12.
- **Parsed source dtypes:** `paper_id`: string, `title`: string, `abstract`: string, `published`: str, `updated`: str, `authors`: string, `categories`: string, `paper_url`: string.
- `paper_id` was loaded as text to preserve identifiers exactly; parsed date columns and analysis-only year/month columns were added in memory.
- Sample records: `2201.00080` — PatchTrack: Multiple Object Tracking Using Frame Patches; `2201.00083` — Automated Fake News Detection using cross-checking with reliable sources; `2201.00084` — Performance Comparison of Deep Learning Architectures for Artifact Removal in Gastrointestinal Endos.

## Data quality

- Exact duplicate rows across source fields: **0**.
- Duplicate paper IDs (records participating): **0**; duplicate rows beyond the first ID occurrence: **0**.
- Invalid-format paper IDs: **0**.
- Invalid `published` / `updated` timestamps: **0 / 0**.
- Publication dates outside 2022–2026: **0**.
- Malformed records (missing required content, malformed ID, invalid date, or out-of-range year): **0**.

| field | missing | percent |
| --- | --- | --- |
| paper_id | 0 | 0.0 |
| title | 0 | 0.0 |
| abstract | 0 | 0.0 |
| published | 0 | 0.0 |
| updated | 0 | 0.0 |
| authors | 0 | 0.0 |
| categories | 0 | 0.0 |
| paper_url | 0 | 0.0 |

## Research activity

### Papers by publication year

| year | papers |
| --- | --- |
| 2022 | 1000 |
| 2023 | 1000 |
| 2024 | 1000 |
| 2025 | 1000 |
| 2026 | 1000 |

The yearly counts describe this curated sample, not the full arXiv publication volume. The collector selected a fixed quota per year, and **2026 is incomplete** through the latest records in this dataset; neither yearly counts nor monthly totals should be interpreted as population growth.

### Category activity

Category counts are multi-label paper assignments: one paper may count in several categories, so category totals can exceed the dataset size.

| category | paper-category assignments |
| --- | --- |
| cs.LG | 2255 |
| cs.AI | 1743 |
| cs.CV | 1693 |
| cs.CL | 884 |
| cs.RO | 430 |
| stat.ML | 269 |
| eess.IV | 234 |
| cs.CR | 197 |
| cs.IR | 182 |
| cs.CY | 139 |
| eess.SY | 135 |
| cs.HC | 122 |
| eess.SP | 106 |
| math.OC | 104 |
| eess.AS | 100 |

### Monthly publication pattern

The highest-count calendar month in the sampled records is **January** (the sample design and incomplete 2026 limit seasonality inference).

### Authors

| author name | paper count |
| --- | --- |
| Wei Zhang | 16 |
| Yang Liu | 14 |
| Yong Liu | 14 |
| Wei Wang | 12 |
| Zhangyang Wang | 12 |
| Cheng Li | 12 |
| Jian Yang | 10 |
| Xiang Li | 10 |
| Bo Li | 10 |
| Hao Chen | 10 |

Author counts split the API's semicolon-delimited names and do not resolve homonyms, spelling variants, initials, or name changes; treat rankings as approximate.

## Text analysis

Title and abstract lengths below are character counts. Token analysis lowercases text, removes English stopwords plus common abstract boilerplate, and preserves domain vocabulary (for example AI/ML, neural, transformer, diffusion, and retrieval). The source titles and abstracts were not edited.

| text field | mean characters | median characters | 90th percentile |
| --- | --- | --- | --- |
| Title | 81.1 | 80 | 112 |
| Abstract | 1312.6 | 1322 | 1766 |

### Most frequent meaningful terms

| term | occurrences |
| --- | --- |
| models | 5062 |
| model | 4797 |
| learning | 4735 |
| data | 4427 |
| training | 2264 |
| framework | 2261 |
| language | 2016 |
| image | 1732 |
| information | 1678 |
| neural | 1634 |
| datasets | 1570 |
| network | 1556 |
| large | 1435 |
| detection | 1415 |
| deep | 1401 |
| dataset | 1380 |
| accuracy | 1376 |
| features | 1309 |
| images | 1271 |
| systems | 1263 |

### Most frequent bigrams

| bigram | occurrences |
| --- | --- |
| language models | 960 |
| large language | 802 |
| machine learning | 705 |
| neural networks | 704 |
| deep learning | 651 |
| reinforcement learning | 492 |
| neural network | 457 |
| models llms | 367 |
| available https | 364 |
| natural language | 295 |
| time series | 281 |
| language model | 257 |
| training data | 245 |
| learning models | 226 |
| code available | 213 |

### Most frequent trigrams

| trigram | occurrences |
| --- | --- |
| large language models | 670 |
| language models llms | 362 |
| code available https | 174 |
| natural language processing | 136 |
| deep neural networks | 125 |
| large language model | 122 |
| deep learning models | 109 |
| graph neural networks | 98 |
| machine learning models | 97 |
| reinforcement learning rl | 86 |
| convolutional neural networks | 81 |
| deep reinforcement learning | 76 |
| artificial intelligence ai | 70 |
| machine learning ml | 62 |
| convolutional neural network | 60 |

## Category and keyword insights

### Frequent terms within the six focus categories

| category | sample papers | common terms |
| --- | --- | --- |
| cs.AI | 1743 | models, model, learning, data, language, framework, training, ai |
| cs.LG | 2255 | learning, data, models, model, training, neural, framework, deep |
| cs.CV | 1693 | model, models, image, data, learning, images, training, video |
| cs.RO | 430 | robot, learning, control, model, robots, framework, data, planning |
| cs.CL | 884 | models, language, model, llms, data, large, training, reasoning |
| cs.IR | 182 | models, model, data, retrieval, recommendation, information, user, search |

### Frequent terms by year

| year | most frequent terms |
| --- | --- |
| 2022 | learning, data, model, models, neural, network, deep, image |
| 2023 | learning, data, models, model, training, information, image, network |
| 2024 | models, model, data, learning, language, framework, training, image |
| 2025 | models, model, data, learning, framework, language, training, llms |
| 2026 | models, model, data, learning, framework, training, language, accuracy |

### Terms with higher sample prevalence in 2025 than 2022

| term | 2022 papers | 2025 papers | change (pp) |
| --- | --- | --- | --- |
| models | 327 | 551 | 22.4 |
| language | 98 | 294 | 19.6 |
| framework | 217 | 402 | 18.5 |
| large | 121 | 268 | 14.7 |
| introduce | 133 | 278 | 14.5 |
| address | 116 | 256 | 14.0 |
| generation | 63 | 175 | 11.2 |
| diverse | 46 | 152 | 10.6 |
| reasoning | 21 | 123 | 10.2 |
| enabling | 27 | 121 | 9.4 |
| significant | 111 | 200 | 8.9 |
| critical | 41 | 129 | 8.8 |

This exploratory comparison counts how many sampled papers contain each token (rather than raw repetitions); only terms occurring in at least 5 sampled 2022 papers and 10 sampled 2025 papers are shown. These are **candidates for later validation, not evidence that a technology is emerging**. Equal-sized yearly quotas help the descriptive comparison, but selection from the earliest and latest submissions within each year remains biased and 2026 is excluded because it is partial.

## Visualizations

- Yearly publication count: [`reports/figures/yearly_publications.png`](figures/yearly_publications.png).
- Category distribution: [`reports/figures/category_distribution.png`](figures/category_distribution.png).
- Category-by-year comparison: [`reports/figures/category_by_year.png`](figures/category_by_year.png).
- Monthly publication pattern: [`reports/figures/monthly_publications.png`](figures/monthly_publications.png).
- Title length distribution: [`reports/figures/title_length_distribution.png`](figures/title_length_distribution.png).
- Abstract length distribution: [`reports/figures/abstract_length_distribution.png`](figures/abstract_length_distribution.png).
- Top keywords: [`reports/figures/top_keywords.png`](figures/top_keywords.png).
- Top bigrams: [`reports/figures/top_bigrams.png`](figures/top_bigrams.png).
- Top trigrams: [`reports/figures/top_trigrams.png`](figures/top_trigrams.png).
- Word cloud: [`reports/figures/word_cloud.png`](figures/word_cloud.png).

## Limitations and possible data bias

- The 5,000 records are a deliberately fixed, year-balanced sample, not a census or random sample of arXiv papers. The collector takes records from both ends of each year's submission-date ordering, which over-represents temporal extremes and omits much of the middle of each year.
- Category membership is multi-label. Included entries may also carry categories outside the six target categories.
- `cs.*` categories are arXiv subject classifications and do not capture every relevant paper from other disciplines or every AI-related paper.
- 2026 contains only records available in this snapshot through the maximum observed publication date and is not a complete year.
- Author strings are not disambiguated; keyword counts depend on tokenization, stopword selection, and the sampled titles/abstracts. Repeated terms do not establish novelty, quality, or research impact.
- This report is descriptive only. No preprocessing corpus, TF-IDF, clustering, trend scoring, or inferential claims are produced.

## Guidance for subsequent stages

- Keep the original metadata and abstract text immutable; create any normalized text in derived columns or separate outputs.
- Preserve paper IDs as strings and parse timestamps with explicit UTC handling.
- Expand or stratify the sample before treating yearly rates or seasonal/category differences as representative of arXiv-wide activity.
- Normalize author identities and validate candidate technical terms against context before trend analysis.
