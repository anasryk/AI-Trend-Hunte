# Research Paper Clustering Report

## Method and evaluation

- Input: the existing sparse TF-IDF matrix; it was loaded as CSR and not regenerated.
- Algorithm: Scikit-learn `MiniBatchKMeans` with k-means++ initialization, fixed random seed 42, batch size 512, and 3 initializations.
- Candidate cluster counts: 5, 7, 8, 10, 12.
- Cosine silhouette is computed on a deterministic, fixed sample of 600 papers; it is a sample estimate, not the full-dataset score.
- Inertia is reported for each fit. It is expected to decrease as K increases and is not directly comparable as a standalone quality score.

| K | inertia | cosine silhouette (sample) | smallest cluster | largest cluster |
| --- | --- | --- | --- | --- |
| 5 | 24,418.85 | 0.0076 | 120 | 3345 |
| 7 | 24,281.30 | 0.0130 | 117 | 3144 |
| 8 | 24,238.70 | 0.0113 | 84 | 2952 |
| 10 | 24,165.44 | 0.0133 | 108 | 2371 |
| 12 | 24,029.87 | 0.0144 | 129 | 2352 |

### Final K: 12

The selected value maximizes sampled cosine silhouette, subject to a 0.01 score tolerance; within that tolerance, the candidate with the largest smallest cluster is preferred, then the smaller K. This balances sample separation with avoiding unnecessarily fragmented, tiny clusters. It is a transparent heuristic rather than proof of a uniquely correct topic count.

## Final clusters

Cluster names are deterministic keyword labels made from the first two unigram features among the highest-weight centroid terms. They are concise descriptors, not human- or LLM-invented topic claims.

| cluster | name | papers | percent | top 15 centroid terms |
| --- | --- | --- | --- | --- |
| 0 | learning / machine | 518 | 10.36% | title__learning (0.306), title__machine learning (0.112), title__machine (0.112), title__representation (0.052), title__federated (0.045), title__representation learning (0.045), title__federated learning (0.044), abstract__learning (0.042), title__contrastive (0.031), title__self-supervised (0.030), title__contrastive learning (0.029), title__data (0.026), abstract__data (0.026), title__framework (0.022), title__graph (0.022) |
| 1 | reinforcement / learning | 129 | 2.58% | title__reinforcement (0.493), title__reinforcement learning (0.482), title__learning (0.288), title__deep reinforcement (0.133), title__deep (0.089), title__multi-agent (0.072), abstract__reinforcement (0.065), abstract__reinforcement learning (0.064), title__offline (0.063), title__multi-agent reinforcement (0.057), title__offline reinforcement (0.053), abstract__rl (0.048), abstract__learning (0.040), abstract__policy (0.035), abstract__reward (0.032) |
| 2 | generation / text | 181 | 3.62% | title__generation (0.354), title__text (0.102), title__artificial intelligence (0.059), title__artificial (0.057), title__intelligence (0.053), title__video generation (0.050), title__retrieval-augmented (0.049), title__video (0.048), title__retrieval-augmented generation (0.046), abstract__generation (0.043), title__scene (0.034), title__framework (0.030), title__text generation (0.026), abstract__text (0.026), title__image generation (0.025) |
| 3 | image / segmentation | 194 | 3.88% | title__image (0.456), title__image segmentation (0.091), title__medical image (0.080), title__segmentation (0.075), title__medical (0.071), abstract__image (0.069), title__image super-resolution (0.051), title__super-resolution (0.047), title__image classification (0.046), abstract__images (0.040), title__classification (0.039), title__diffusion (0.038), title__models (0.037), title__diffusion models (0.035), title__deep (0.033) |
| 4 | optimization / llm | 2352 | 47.04% | title__optimization (0.021), title__llm (0.020), title__llms (0.016), abstract__model (0.016), title__prediction (0.015), abstract__models (0.015), title__framework (0.015), title__semantic (0.015), title__efficient (0.015), abstract__data (0.014), title__reasoning (0.014), title__video (0.014), title__evaluation (0.013), title__segmentation (0.013), title__recognition (0.013) |
| 5 | deep / learning | 172 | 3.44% | title__deep (0.395), title__deep learning (0.264), title__learning (0.185), abstract__deep (0.049), title__classification (0.041), title__analysis (0.036), abstract__deep learning (0.033), abstract__learning (0.032), title__deep learning-based (0.028), title__networks (0.027), title__data (0.027), title__learning-based (0.026), title__segmentation (0.026), abstract__data (0.023), title__detection (0.023) |
| 6 | model / language | 208 | 4.16% | title__model (0.456), title__language model (0.180), title__language (0.136), title__large (0.114), title__large language (0.094), title__foundation model (0.051), title__foundation (0.049), abstract__model (0.037), title__diffusion model (0.036), title__multimodal (0.032), title__diffusion (0.032), title__data (0.031), abstract__models (0.028), title__training (0.028), title__vision-language model (0.027) |
| 7 | language / models | 209 | 4.18% | title__language models (0.430), title__language (0.405), title__models (0.350), title__large language (0.302), title__large (0.296), abstract__llms (0.053), abstract__language (0.048), abstract__language models (0.044), abstract__models (0.039), title__reasoning (0.038), abstract__large language (0.034), abstract__large (0.032), title__multimodal large (0.028), abstract__models llms (0.027), title__multimodal (0.025) |
| 8 | network / 3d | 253 | 5.06% | title__network (0.271), title__3d (0.142), title__neural network (0.121), title__neural (0.108), title__gaussian (0.051), title__reconstruction (0.046), title__graph (0.044), title__gaussian splatting (0.044), title__splatting (0.044), title__segmentation (0.043), title__3d gaussian (0.038), abstract__3d (0.034), title__human (0.033), title__object (0.032), title__video (0.032) |
| 9 | networks / neural | 136 | 2.72% | title__neural networks (0.470), title__networks (0.458), title__neural (0.422), title__graph neural (0.139), title__graph (0.117), title__deep neural (0.082), title__convolutional neural (0.066), title__convolutional (0.066), abstract__neural (0.057), title__deep (0.057), abstract__networks (0.054), abstract__neural networks (0.050), title__spiking neural (0.043), title__spiking (0.043), title__physics-informed (0.034) |
| 10 | detection / ai | 306 | 6.12% | title__detection (0.295), title__ai (0.146), title__anomaly (0.079), title__anomaly detection (0.076), title__object detection (0.074), title__object (0.067), abstract__detection (0.052), title__framework (0.039), title__data (0.028), abstract__ai (0.025), title__unsupervised (0.022), title__agents (0.021), title__autonomous (0.021), title__ai systems (0.020), abstract__data (0.019) |
| 11 | models / data | 342 | 6.84% | title__models (0.226), title__data (0.115), title__generative (0.108), title__diffusion (0.073), title__time (0.061), title__series (0.054), title__time series (0.053), title__diffusion models (0.047), title__vision-language (0.047), title__foundation models (0.047), title__foundation (0.043), title__vision-language models (0.041), title__generative models (0.033), abstract__models (0.032), title__latent (0.031) |

### Representative papers nearest each centroid

#### Cluster 0: learning / machine

- `2201.01289` — Self-directed Machine Learning (distance 2.0171)
- `2412.20588` — Kryptonite-N: Machine Learning Strikes Back (distance 2.0231)
- `2212.13985` — Persistence-based operators in machine learning (distance 2.0848)

#### Cluster 1: reinforcement / learning

- `2611.16228` — Indic-Task Gains and Regressions after Reinforcement Learning (distance 1.6172)
- `2401.00916` — Data Assimilation in Chaotic Systems Using Deep Reinforcement Learning (distance 1.8340)
- `2601.00324` — Multiagent Reinforcement Learning for Liquidity Games (distance 1.8409)

#### Cluster 2: generation / text

- `2301.02299` — Sequentially Controlled Text Generation (distance 2.1062)
- `2501.00309` — Retrieval-Augmented Generation with Graphs (GraphRAG) (distance 2.1112)
- `2501.00332` — MAIN-RAG: Multi-Agent Filtering Retrieval-Augmented Generation (distance 2.1188)

#### Cluster 3: image / segmentation

- `2611.15760` — Image Deblending with Diffusion Models (distance 2.0544)
- `2512.23990` — GCA-ResUNet: Medical Image Segmentation Using Grouped Coordinate Attention (distance 2.0604)
- `2401.00456` — Double-well Net for Image Segmentation (distance 2.0669)

#### Cluster 4: optimization / llm

- `2301.01219` — Task-Guided IRL in POMDPs that Scales (distance 0.9990)
- `2512.24880` — mHC: Manifold-Constrained Hyper-Connections (distance 1.0038)
- `2501.01992` — Disagree and Commit: Degrees of Argumentation-based Agreements (distance 1.0045)

#### Cluster 5: deep / learning

- `2601.00417` — Deep Delta Learning (distance 1.8893)
- `2301.00314` — Causal Deep Learning (distance 1.9309)
- `2412.20724` — Soft Diamond Regularizers for Deep Learning (distance 1.9629)

#### Cluster 6: model / language

- `2611.15814` — Large Payments Model (distance 1.9259)
- `2401.00504` — HSC-GPT: A Large Language Model for Human Settlements Construction (distance 1.9984)
- `2401.10334` — DrugAssist: A Large Language Model for Molecule Optimization (distance 2.0061)

#### Cluster 7: language / models

- `2501.00885` — Representation in large language models (distance 1.6951)
- `2401.00642` — Predicting Anti-microbial Resistance using Large Language Models (distance 1.7463)
- `2312.17295` — Optimizing watermarks for large language models (distance 1.7747)

#### Cluster 8: network / 3d

- `2212.13709` — PersonaSAGE: A Multi-Persona Graph Neural Network (distance 2.0398)
- `2201.01190` — Two-level Graph Neural Network (distance 2.0411)
- `2401.02092` — k-Winners-Take-All Ensemble Neural Network (distance 2.0628)

#### Cluster 9: networks / neural

- `2401.01874` — Graph Neural Networks for Surfactant Multi-Property Prediction (distance 1.7636)
- `2201.00115` — Toward the Analysis of Graph Neural Networks (distance 1.7644)
- `2501.01564` — Semialgebraic Neural Networks: From roots to representations (distance 1.7646)

#### Cluster 10: detection / ai

- `2212.14143` — Multimodal Wildland Fire Smoke Detection (distance 2.0957)
- `2512.24290` — Fast reconstruction-based ROI triggering via anomaly detection in the CYGNO optical TPC (distance 2.1143)
- `2401.01010` — Unsupervised Continual Anomaly Detection with Contrastively-learned Prompt (distance 2.1173)

#### Cluster 11: models / data

- `2611.16934` — Time Flies When You Parallelise: Pareto-efficient Time Series Foundation Models with Linear Recurrences (distance 2.1288)
- `2512.24165` — DiffThinker: Towards Generative Multimodal Reasoning with Diffusion Models (distance 2.1327)
- `2501.00889` — Evaluating Time Series Foundation Models on Noisy Periodic Time Series (distance 2.1379)

## Validation

- Every input paper receives exactly one integer cluster label.
- Cluster labels have no missing values and all final clusters are non-empty.
- Paper IDs and matrix row order are preserved in `data/processed/clustered_papers.csv`.
- Reloaded saved model reproduces all final assignments: **True**.
- Input matrix SHA-256: `0e9adee9c4fb79d5e53c6ae051230638de74b5f17509a10586fe4c1836dda841`.
- Metadata SHA-256: `72b712cb3662b667fcc511076efdda95de79a7d1b54c27afabde506aa709efbb`.
- Raw dataset SHA-256 (unchanged): `295828976e65aacd904c06a8f579bf761ac831cd0009d17b2549beec5e12b534`.
- Preprocessed dataset SHA-256 (unchanged): `146681cdee06d99fa4d2d6c38b6a1f618a5928545973fc6795143a0d7714f684`.

## Visualizations

- Cluster counts and percentages: `reports/figures/cluster_distribution.png`.
- Top centroid keywords by cluster: `reports/figures/cluster_keywords.png`.

## Limitations

- The source corpus is a fixed 5,000-paper sample with a quota per publication year, assembled from records at the start and end of each year's submission ordering. It is not a representative random sample of all arXiv papers.
- 2026 is incomplete, so comparisons that use its papers should not be interpreted as full-year distributions.
- K-means optimizes Euclidean within-cluster distances on weighted TF-IDF vectors. Cosine silhouette is only estimated on a sample and may vary with sample composition.
- TF-IDF clusters describe lexical similarity. Top terms and nearest-centroid examples support interpretation but do not establish causal themes, novelty, importance, or emerging trends.
- The selected K and keyword-derived names are exploratory. Validate stability and domain coherence before using clusters downstream.
- No trend detection or opportunity scoring was performed.
