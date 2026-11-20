# TF-IDF Feature Engineering Report

## Input and output

- Input: `data/processed/arxiv_papers_cleaned.csv` (5,000 papers).
- Sparse matrix: `data/processed/tfidf_matrix.npz` (CSR format).
- Fitted field-aware vectorizer: `models/tfidf_vectorizer.joblib`.
- Row-order metadata with paper IDs: `data/processed/tfidf_matrix_metadata.json`.
- Preprocessed input SHA-256: `146681cdee06d99fa4d2d6c38b6a1f618a5928545973fc6795143a0d7714f684`.
- Original raw CSV SHA-256 (read-only): `295828976e65aacd904c06a8f579bf761ac831cd0009d17b2549beec5e12b534`.

## Weighting and vectorizer configuration

- Title and abstract are transformed by separate TF-IDF branches, then concatenated in a sparse matrix; title feature values are multiplied by **2** and abstract feature values by **1** (a 2:1 title-to-abstract branch weight).
- Separate branches make field weighting explicit and allow features to retain `title__` or `abstract__` prefixes. No dense matrix conversion is used.
- N-gram range: `1–2`; minimum document frequency: `2`; maximum document frequency: `98%`; maximum frequency-selected features: `50,000` per field.
- Sublinear term frequency is enabled (`1 + log(tf)`); IDF uses smoothing; each field-specific document vector is L2-normalized before the branch weight is applied.
- The TF-IDF vocabulary is learned from the cleaned title and abstract columns. Source-present protected terminology is explicitly added if it falls below the document-frequency or feature-selection cutoffs.

## Validation results

- Matrix shape: **5,000 rows × 55,284 features**.
- Vocabulary size: **55,284 field-qualified features**.
- Matrix storage: **CSR sparse**, 583,249 non-zero values (0.2110% density; 3,026,362 bytes on disk).
- Non-zero values per paper: min **13**, median **117**, mean **116.6**, max **211**.
- NaN / infinite stored values: **0 / 0**.
- Paper IDs unique and mapped to rows in input order: **True** (metadata sidecar stores IDs in that order).
- Sparse matrix and fitted vectorizer save/reload verification: **passed**.

### Protected technical-term coverage

| field | source-present terms | vocabulary-missing terms |
| --- | --- | --- |
| cleaned_title | ai, bert, cnn, cnns, diffusion, gpt, gpt-4, llama, llm, llms, ml, nlp, retrieval, rnn, rnns, robotics, transformer, transformers, yolo, yolov8 | none |
| cleaned_abstract | ai, bert, cnn, cnns, diffusion, gpt, gpt-4, llama, llm, llms, ml, nlp, retrieval, rnn, rnns, robotics, transformer, transformers, yolo, yolov8 | none |

### Top TF-IDF features in five sample papers

| row | paper_id | title | top TF-IDF features |
| --- | --- | --- | --- |
| 0 | 2201.00080 | patchtrack multiple object tracking frame patches | title__multiple object (0.896), title__object tracking (0.842), title__patches (0.842), title__frame (0.806), title__multiple (0.675), title__tracking (0.623), title__object (0.534), abstract__current frame (0.266) |
| 1 | 2201.00083 | automated fake news detection cross-checking reliable sources | title__sources (0.834), title__fake news (0.792), title__fake (0.792), title__news detection (0.776), title__reliable (0.705), title__news (0.692), title__automated (0.563), title__detection (0.393) |
| 2 | 2201.00084 | performance comparison deep learning architectures artifact removal gastrointestinal endoscopic imag | title__gastrointestinal (0.684), title__endoscopic (0.684), title__comparison deep (0.684), title__learning architectures (0.661), title__artifact (0.615), title__removal (0.605), title__architectures (0.553), title__comparison (0.553) |
| 3 | 2201.00087 | persistent homological state-space estimation functional human brain networks rest | title__brain networks (0.910), title__state-space (0.819), title__persistent (0.791), title__functional (0.780), title__brain (0.677), title__human (0.558), title__estimation (0.542), title__networks (0.451) |
| 4 | 2201.00093 | distributed evolution strategies tpus meta-learning | title__tpus (1.056), title__meta-learning (0.933), title__evolution (0.854), title__strategies (0.812), title__distributed (0.790), abstract__tpus (0.212), abstract__evolution strategies (0.212), abstract__meta-learning (0.207) |

## Limitations and next-stage notes

- TF-IDF values are relative to this 5,000-paper corpus; they are not semantic embeddings or evidence of research importance.
- Title and abstract vocabularies are field-specific. Similar terms in the two fields occupy distinct prefixed features.
- The 2:1 branch weighting is a documented starting strategy and should be validated against downstream clustering goals.
- The dataset was curated as a fixed, year-balanced sample; it is not representative of overall arXiv publication volume.
- No clustering, trend detection, trend scoring, or opportunity scoring was performed.
