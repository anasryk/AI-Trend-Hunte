"""NLP skill extraction pipeline with maintained technology taxonomy and alias normalization."""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass
from typing import Any, Mapping

LOGGER = logging.getLogger("ai_trend_hunter.job_market.skill_extraction")


@dataclass(frozen=True)
class SkillEvidence:
    skill: str
    matched_alias: str
    source_field: str
    start: int
    end: int
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SkillExtractionResult:
    skills: list[str]
    evidence: list[SkillEvidence]
    categories: dict[str, list[str]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "skills": self.skills,
            "evidence": [e.to_dict() for e in self.evidence],
            "categories": self.categories,
        }


# Curated, maintained technology taxonomy
SKILL_TAXONOMY: dict[str, dict[str, Any]] = {
    # Programming Languages
    "Python": {
        "category": "Programming Languages",
        "aliases": [r"\bpython\b", r"\bpython3\b", r"\bpyspark\b"],
        "negative_lookahead": None,
    },
    "JavaScript": {
        "category": "Programming Languages",
        "aliases": [r"\bjavascript\b", r"\becmascript\b"],
        "negative_lookahead": None,
    },
    "TypeScript": {
        "category": "Programming Languages",
        "aliases": [r"\btypescript\b"],
        "negative_lookahead": None,
    },
    "Go": {
        "category": "Programming Languages",
        # Match 'golang', 'go / python', 'go developer', etc. Avoid common verb 'go'
        "aliases": [
            r"\bgolang\b",
            r"\bgo\s+programming\b",
            r"\bgo\s+language\b",
            r"\bgo\s+developer\b",
            r"\bgo\s+engineer\b",
            r"\bgo\s*[\/,]\s*(?:python|rust|c\+\+|java)\b",
            r"\b(?:python|rust|c\+\+|java)\s*[\/,]\s*go\b",
        ],
        "negative_lookahead": None,
    },
    "Rust": {
        "category": "Programming Languages",
        "aliases": [r"\brust\s+programming\b", r"\brustlang\b", r"\brust\b(?!\s+(?:belt|colored|proofing))"],
        "negative_lookahead": None,
    },
    "Java": {
        "category": "Programming Languages",
        # Word boundary, ensure not followed by script
        "aliases": [r"\bjava\b(?!\s*script)"],
        "negative_lookahead": None,
    },
    "C++": {
        "category": "Programming Languages",
        "aliases": [r"\bc\+\+\b", r"\bcpp\b"],
        "negative_lookahead": None,
    },
    "C#": {
        "category": "Programming Languages",
        "aliases": [r"\bc#\b", r"\bcsharp\b", r"\b\.net\b", r"\bdotnet\b"],
        "negative_lookahead": None,
    },
    "PHP": {
        "category": "Programming Languages",
        "aliases": [r"\bphp\b", r"\blaravel\b"],
        "negative_lookahead": None,
    },
    "Ruby": {
        "category": "Programming Languages",
        "aliases": [r"\bruby\s+on\s+rails\b", r"\bruby\b", r"\brails\b"],
        "negative_lookahead": None,
    },
    "SQL": {
        "category": "Programming Languages",
        "aliases": [r"\bsql\b", r"\bstructured\s+query\s+language\b", r"\bpl\/sql\b", r"\btsql\b"],
        "negative_lookahead": None,
    },
    "R": {
        "category": "Programming Languages",
        "aliases": [r"\br\s+programming\b", r"\br\s+language\b", r"\br-project\b"],
        "negative_lookahead": None,
    },
    "Kotlin": {
        "category": "Programming Languages",
        "aliases": [r"\bkotlin\b"],
        "negative_lookahead": None,
    },
    "Swift": {
        "category": "Programming Languages",
        "aliases": [r"\bswift\b(?!\s+(?:logistics|delivery|action))"],
        "negative_lookahead": None,
    },

    # Web & Frameworks
    "React": {
        "category": "Web & Frameworks",
        "aliases": [r"\breact(?:\.js|js)?\b(?!\s*native)", r"\breact\s+native\b"],
        "negative_lookahead": None,
    },
    "Node.js": {
        "category": "Web & Frameworks",
        "aliases": [r"\bnode(?:\.js|js)\b", r"\bnode\b(?=\s+backend|\s+developer|\s+server)"],
        "negative_lookahead": None,
    },
    "Next.js": {
        "category": "Web & Frameworks",
        "aliases": [r"\bnext(?:\.js|js)\b"],
        "negative_lookahead": None,
    },
    "Vue": {
        "category": "Web & Frameworks",
        "aliases": [r"\bvue(?:\.js|js)?\b"],
        "negative_lookahead": None,
    },
    "Angular": {
        "category": "Web & Frameworks",
        "aliases": [r"\bangular(?:js)?\b"],
        "negative_lookahead": None,
    },
    "Django": {
        "category": "Web & Frameworks",
        "aliases": [r"\bdjango\b"],
        "negative_lookahead": None,
    },
    "FastAPI": {
        "category": "Web & Frameworks",
        "aliases": [r"\bfastapi\b"],
        "negative_lookahead": None,
    },
    "Flask": {
        "category": "Web & Frameworks",
        "aliases": [r"\bflask\b"],
        "negative_lookahead": None,
    },
    "Spring Boot": {
        "category": "Web & Frameworks",
        "aliases": [r"\bspring\s+boot\b", r"\bspring\s+framework\b"],
        "negative_lookahead": None,
    },
    "GraphQL": {
        "category": "Web & Frameworks",
        "aliases": [r"\bgraphql\b"],
        "negative_lookahead": None,
    },
    "REST API": {
        "category": "Web & Frameworks",
        "aliases": [r"\brest\s+apis?\b", r"\brestful\b", r"\brest\s+web\s+services?\b"],
        "negative_lookahead": None,
    },
    "HTML/CSS": {
        "category": "Web & Frameworks",
        "aliases": [r"\bhtml5?\b", r"\bcss3?\b", r"\btailwind(?:css)?\b", r"\bbootstrap\b"],
        "negative_lookahead": None,
    },

    # Data, AI & Machine Learning
    "Machine Learning": {
        "category": "Data & AI",
        "aliases": [r"\bmachine\s+learning\b"],
        "negative_lookahead": None,
    },
    "Deep Learning": {
        "category": "Data & AI",
        "aliases": [r"\bdeep\s+learning\b"],
        "negative_lookahead": None,
    },
    "PyTorch": {
        "category": "Data & AI",
        "aliases": [r"\bpytorch\b"],
        "negative_lookahead": None,
    },
    "TensorFlow": {
        "category": "Data & AI",
        "aliases": [r"\btensorflow\b"],
        "negative_lookahead": None,
    },
    "scikit-learn": {
        "category": "Data & AI",
        "aliases": [r"\bscikit-learn\b", r"\bsklearn\b"],
        "negative_lookahead": None,
    },
    "Pandas": {
        "category": "Data & AI",
        "aliases": [r"\bpandas\b"],
        "negative_lookahead": None,
    },
    "NumPy": {
        "category": "Data & AI",
        "aliases": [r"\bnumpy\b"],
        "negative_lookahead": None,
    },
    "Natural Language Processing": {
        "category": "Data & AI",
        "aliases": [r"\bnatural\s+language\s+processing\b", r"\bnlp\b"],
        "negative_lookahead": None,
    },
    "Computer Vision": {
        "category": "Data & AI",
        "aliases": [r"\bcomputer\s+vision\b"],
        "negative_lookahead": None,
    },
    "Large Language Models": {
        "category": "Data & AI",
        "aliases": [r"\blarge\s+language\s+models?\b", r"\bllms?\b", r"\bgenerative\s+ai\b", r"\bgenai\b"],
        "negative_lookahead": None,
    },
    "MLOps": {
        "category": "Data & AI",
        "aliases": [r"\bmlops\b", r"\bmachine\s+learning\s+operations\b"],
        "negative_lookahead": None,
    },
    "Data Engineering": {
        "category": "Data & AI",
        "aliases": [r"\bdata\s+engineering\b", r"\bdata\s+pipelines?\b", r"\betl\b"],
        "negative_lookahead": None,
    },
    "Apache Spark": {
        "category": "Data & AI",
        "aliases": [r"\bapache\s+spark\b", r"\bspark\b(?=\s+cluster|\s+streaming|\s+sql|\s+dataframe)"],
        "negative_lookahead": None,
    },

    # Cloud, DevOps & Systems
    "AWS": {
        "category": "Cloud & DevOps",
        "aliases": [r"\baws\b", r"\bamazon\s+web\s+services\b"],
        "negative_lookahead": None,
    },
    "Azure": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bazure\b", r"\bmicrosoft\s+azure\b"],
        "negative_lookahead": None,
    },
    "GCP": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bgcp\b", r"\bgoogle\s+cloud(?:\s+platform)?\b"],
        "negative_lookahead": None,
    },
    "Docker": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bdocker\b", r"\bcontainers?\b(?=\s+(?:images|orchestration|runtime))"],
        "negative_lookahead": None,
    },
    "Kubernetes": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bkubernetes\b", r"\bk8s\b"],
        "negative_lookahead": None,
    },
    "CI/CD": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bci\/cd\b", r"\bcicd\b", r"\bcontinuous\s+integration\b"],
        "negative_lookahead": None,
    },
    "Terraform": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bterraform\b", r"\binfrastructure\s+as\s+code\b", r"\biac\b"],
        "negative_lookahead": None,
    },
    "Linux": {
        "category": "Cloud & DevOps",
        "aliases": [r"\blinux\b", r"\bubuntu\b", r"\bdebian\b", r"\bredhat\b", r"\bcentos\b"],
        "negative_lookahead": None,
    },
    "Git": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bgit\b", r"\bgithub\b", r"\bgitlab\b"],
        "negative_lookahead": None,
    },
    "Microservices": {
        "category": "Cloud & DevOps",
        "aliases": [r"\bmicroservices?\b", r"\bdistributed\s+systems?\b"],
        "negative_lookahead": None,
    },

    # Databases
    "PostgreSQL": {
        "category": "Databases",
        "aliases": [r"\bpostgresql\b", r"\bpostgres\b"],
        "negative_lookahead": None,
    },
    "MySQL": {
        "category": "Databases",
        "aliases": [r"\bmysql\b"],
        "negative_lookahead": None,
    },
    "MongoDB": {
        "category": "Databases",
        "aliases": [r"\bmongodb\b", r"\bmongo\b"],
        "negative_lookahead": None,
    },
    "Redis": {
        "category": "Databases",
        "aliases": [r"\bredis\b"],
        "negative_lookahead": None,
    },
    "Elasticsearch": {
        "category": "Databases",
        "aliases": [r"\belasticsearch\b"],
        "negative_lookahead": None,
    },
    "Snowflake": {
        "category": "Databases",
        "aliases": [r"\bsnowflake\b"],
        "negative_lookahead": None,
    },
}

# Precompile regex patterns for performance and thread safety
_COMPILED_PATTERNS: list[tuple[str, str, re.Pattern[str], float]] = []

for skill_name, info in SKILL_TAXONOMY.items():
    category = info["category"]
    for alias_pattern in info["aliases"]:
        # Assign confidence: exact skill name regex is 1.0, aliases are 0.95
        confidence = 1.0 if alias_pattern.strip(r"\b").casefold() == skill_name.casefold() else 0.95
        compiled = re.compile(alias_pattern, re.IGNORECASE)
        _COMPILED_PATTERNS.append((skill_name, category, compiled, confidence))


def extract_skills_from_text(
    text: str, *, source_field: str = "text"
) -> SkillExtractionResult:
    """Extract and normalize technical skills from raw text with span evidence."""
    if not text or not text.strip():
        return SkillExtractionResult(skills=[], evidence=[], categories={})

    evidence_list: list[SkillEvidence] = []
    found_skills: dict[str, SkillEvidence] = {}
    categories_map: dict[str, set[str]] = {}

    for skill_name, category, pattern, base_confidence in _COMPILED_PATTERNS:
        for match in pattern.finditer(text):
            span_start, span_end = match.span()
            matched_text = match.group(0)

            # Extra safety: if matched text is exact canonical name, boost to 1.0
            confidence = 1.0 if matched_text.strip().casefold() == skill_name.casefold() else base_confidence

            evidence = SkillEvidence(
                skill=skill_name,
                matched_alias=matched_text,
                source_field=source_field,
                start=span_start,
                end=span_end,
                confidence=confidence,
            )
            evidence_list.append(evidence)

            if skill_name not in found_skills or confidence > found_skills[skill_name].confidence:
                found_skills[skill_name] = evidence

            if category not in categories_map:
                categories_map[category] = set()
            categories_map[category].add(skill_name)

    sorted_skills = sorted(found_skills.keys())
    structured_categories = {
        cat: sorted(list(skills_set)) for cat, skills_set in categories_map.items()
    }

    return SkillExtractionResult(
        skills=sorted_skills,
        evidence=evidence_list,
        categories=structured_categories,
    )


def extract_skills_from_job(job_data: Mapping[str, Any]) -> SkillExtractionResult:
    """Extract skills from a job's title, description, and qualifications."""
    title = str(job_data.get("title") or "")
    desc = str(job_data.get("description") or "")
    exp = str(job_data.get("experience_level") or "")

    title_res = extract_skills_from_text(title, source_field="title")
    desc_res = extract_skills_from_text(f"{desc} {exp}", source_field="description")

    all_evidence = list(title_res.evidence) + list(desc_res.evidence)
    combined_skills = sorted(list(set(title_res.skills + desc_res.skills)))

    combined_categories: dict[str, list[str]] = {}
    for skill in combined_skills:
        cat = SKILL_TAXONOMY.get(skill, {}).get("category", "Other")
        if cat not in combined_categories:
            combined_categories[cat] = []
        combined_categories[cat].append(skill)

    for cat in combined_categories:
        combined_categories[cat].sort()

    return SkillExtractionResult(
        skills=combined_skills,
        evidence=all_evidence,
        categories=combined_categories,
    )
