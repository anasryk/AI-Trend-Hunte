"""Association rule mining for technology skill co-occurrence (Support, Confidence, Lift)."""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Sequence

LOGGER = logging.getLogger("ai_trend_hunter.job_market.association_mining")


@dataclass(frozen=True)
class AssociationRule:
    antecedent: str
    consequent: str
    support: float
    confidence: float
    lift: float
    pair_count: int
    antecedent_count: int
    consequent_count: int
    total_baskets: int
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AssociationMiningResult:
    total_baskets: int
    total_rules: int
    rules: list[dict[str, Any]]
    definitions: dict[str, str]
    limitations: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def mine_skill_associations(
    baskets: Sequence[Sequence[str]],
    *,
    min_support: float = 0.02,
    min_confidence: float = 0.20,
    min_lift: float = 1.0,
    max_rules: int = 50,
) -> AssociationMiningResult:
    """Mine association rules A -> B between co-occurring technology skills."""
    # Filter to baskets with at least 1 skill
    valid_baskets = [list(set(b)) for b in baskets if b]
    total_baskets = len(valid_baskets)
    if total_baskets < 2:
        return AssociationMiningResult(
            total_baskets=total_baskets,
            total_rules=0,
            rules=[],
            definitions=_definitions(),
            limitations=["Insufficient vacancies with multiple extracted skills to mine association rules."],
        )

    # 1. Single item counts
    item_counts: Counter[str] = Counter()
    for basket in valid_baskets:
        for item in basket:
            item_counts[item] += 1

    # 2. Pair counts (ordered pairs for directional rules A -> B)
    pair_counts: Counter[tuple[str, str]] = Counter()
    for basket in valid_baskets:
        if len(basket) < 2:
            continue
        for i in range(len(basket)):
            for j in range(len(basket)):
                if i != j:
                    pair_counts[(basket[i], basket[j])] += 1

    # 3. Compute metrics for each directional pair
    rules_list: list[AssociationRule] = []

    for (antecedent, consequent), pair_cnt in pair_counts.items():
        ant_cnt = item_counts[antecedent]
        con_cnt = item_counts[consequent]

        support = pair_cnt / total_baskets
        confidence = pair_cnt / ant_cnt
        consequent_support = con_cnt / total_baskets
        lift = confidence / consequent_support if consequent_support > 0 else 0.0

        if support >= min_support and confidence >= min_confidence and lift >= min_lift:
            explanation = (
                f"Jobs requiring {antecedent} also require {consequent} "
                f"{confidence * 100:.1f}% of the time "
                f"({lift:.2f}x more likely than random baseline)."
            )
            rule = AssociationRule(
                antecedent=antecedent,
                consequent=consequent,
                support=round(support, 4),
                confidence=round(confidence, 4),
                lift=round(lift, 3),
                pair_count=pair_cnt,
                antecedent_count=ant_cnt,
                consequent_count=con_cnt,
                total_baskets=total_baskets,
                explanation=explanation,
            )
            rules_list.append(rule)

    # Sort rules primarily by lift descending, then confidence descending
    rules_list.sort(key=lambda r: (r.lift, r.confidence, r.support), reverse=True)
    selected_rules = rules_list[:max_rules]

    limitations = [
        f"Mined across {total_baskets} tech job postings containing extracted skills.",
        "Rules reflect co-occurrence affinity in job descriptions, not absolute causal learning dependencies.",
        f"Filtered by min_support={min_support}, min_confidence={min_confidence}, min_lift={min_lift}.",
    ]

    return AssociationMiningResult(
        total_baskets=total_baskets,
        total_rules=len(selected_rules),
        rules=[r.to_dict() for r in selected_rules],
        definitions=_definitions(),
        limitations=limitations,
    )


def _definitions() -> dict[str, str]:
    return {
        "support": "The percentage of all vacancies in the dataset that require both skills simultaneously.",
        "confidence": "The probability that a vacancy requires Skill B given that it already requires Skill A.",
        "lift": "The ratio of observed co-occurrence over expected co-occurrence if the two skills were independent. Lift > 1.0 indicates strong complementary synergy.",
    }
