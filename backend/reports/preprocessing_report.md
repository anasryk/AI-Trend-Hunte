# Text Preprocessing Report

## Dataset and output

- Input: `data/raw/arxiv_papers.csv` (5,000 source records).
- Output: `data/processed/arxiv_papers_cleaned.csv`.
- Source columns retained in order: `paper_id`, `title`, `abstract`, `published`, `updated`, `authors`, `categories`, `paper_url`.
- Added columns: `cleaned_title`, `cleaned_abstract`, `title_tokens`, `abstract_tokens`.
- Token columns are JSON arrays of normalized, stopword-filtered, lemmatized tokens; cleaned text columns are those tokens joined with spaces.

## Methods

- Text is normalized with Unicode NFKC and lowercase conversion; HTML entities and visible HTML text are decoded/extracted, script/style content and URL strings are removed, and LaTeX command names are dropped.
- Tokenization retains alphanumeric technical tokens, numbers, acronyms and selected internal forms such as `C++`, `C#`, and hyphenated model names. Other punctuation is used as a separator.
- English stopwords and common academic filler words are removed. A protected terminology set prevents the requested AI/ML/NLP/LLM/GPT/CNN/RNN/YOLO/transformer/diffusion/retrieval terms from being discarded or altered by lemmatization.
- WordNet lemmatization: **unavailable; safe identity fallback used**.
- WordNet availability detail: Error loading wordnet: [ASN1] nested asn1 error (_ssl.c:4027)
- WordNet fallback occurred for 10,000 of 10,000 text fields.
- Stopword-empty fallback retained original normalized tokens in 0 fields rather than producing an empty cleaned value.
- Source text columns were copied through unchanged; all normalization is stored in separate derived columns.

## Validation

- Exactly 5,000 rows preserved: **True** (5,000 output rows).
- All paper IDs unique: **True** (0 duplicate-ID rows).
- Paper IDs preserved in original order: **True**.
- All original columns retained: **True**.
- Empty cleaned abstracts with non-empty source: **0**.
- Requested technical terms missing from produced tokens, when present in the normalized input vocabulary: **none**.

### Text-length comparison

| Field | Source characters | Cleaned characters | Character retention | Source tokens | Cleaned tokens | Token retention | Median source chars | Median cleaned chars |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Title | 405,537 | 355,712 | 87.71% | 50,012 | 38,485 | 76.95% | 80 | 70 |
| Abstract | 6,563,136 | 4,854,893 | 73.97% | 909,856 | 548,784 | 60.32% | 1322 | 970 |

### Excessive-removal check

- Text fields with more than 80% of lexical tokens removed: **0**.
- No field crossed the excessive-removal threshold.

## Before/after examples

### Example 1: `2201.00080`

- **Title before:** PatchTrack: Multiple Object Tracking Using Frame Patches
- **Title after:** patchtrack multiple object tracking frame patches
- **Abstract before (1,240 characters):** Object motion and object appearance are commonly used information in multiple object tracking (MOT) applications, either for associating detections across frames in tracking-by-detection methods or direct track predictio
- **Abstract after (790 characters):** object motion object appearance commonly information multiple object tracking mot applications associating detections frames tracking-by-detection direct track predictions joint-detection-and-tracking types information c

### Example 2: `2201.00083`

- **Title before:** Automated Fake News Detection using cross-checking with reliable sources
- **Title after:** automated fake news detection cross-checking reliable sources
- **Abstract before (1,236 characters):** Over the past decade, fake news and misinformation have turned into a major problem that has impacted different aspects of our lives, including politics and public health. Inspired by natural human behavior, we present a
- **Abstract after (826 characters):** past decade fake news misinformation turned major problem impacted different aspects lives including politics public health inspired natural human behavior automates detection fake news natural human behavior cross-check

### Example 3: `2201.00084`

- **Title before:** Performance Comparison of Deep Learning Architectures for Artifact Removal in Gastrointestinal Endoscopic Imaging
- **Title after:** performance comparison deep learning architectures artifact removal gastrointestinal endoscopic imaging
- **Abstract before (652 characters):** Endoscopic images typically contain several artifacts. The artifacts significantly impact image analysis result in computer-aided diagnosis. Convolutional neural networks (CNNs), a type of deep learning, can removes such
- **Abstract after (482 characters):** endoscopic images typically contain artifacts artifacts significantly impact image analysis computer-aided diagnosis convolutional neural networks cnns type deep learning removes artifacts various architectures cnns accu

### Example 4: `2201.00087`

- **Title before:** Persistent Homological State-Space Estimation of Functional Human Brain Networks at Rest
- **Title after:** persistent homological state-space estimation functional human brain networks rest
- **Abstract before (949 characters):** We introduce an innovative, data-driven topological data analysis (TDA) technique for estimating the state spaces of dynamically changing functional human brain networks at rest. Our method utilizes the Wasserstein dista
- **Abstract after (697 characters):** introduce innovative data-driven topological data analysis tda technique estimating state spaces dynamically changing functional human brain networks rest utilizes wasserstein distance measure topological differences ena

### Example 5: `2201.00093`

- **Title before:** Distributed Evolution Strategies Using TPUs for Meta-Learning
- **Title after:** distributed evolution strategies tpus meta-learning
- **Abstract before (1,282 characters):** Meta-learning traditionally relies on backpropagation through entire tasks to iteratively improve a model's learning dynamics. However, this approach is computationally intractable when scaled to complex tasks. We propos
- **Abstract after (951 characters):** meta-learning traditionally relies backpropagation entire iteratively improve model s learning dynamics computationally intractable scaled complex distributed evolutionary meta-learning strategy tensor processing units t

## Limitations

- WordNet is a general English lexical resource and may lemmatize domain-specific words imperfectly; explicitly protected technical terms are left intact.
- The NLTK WordNet corpus may need a one-time network download. If unavailable, preprocessing continues with identity lemmatization and this report records the fallback.
- Cleaning is intended for future text analysis, not human-readable abstract presentation. Original title and abstract fields remain available in the output.
- Stopword removal and lemmatization can discard distinctions that matter for specialized tasks; the produced token arrays make the transformation auditable.
