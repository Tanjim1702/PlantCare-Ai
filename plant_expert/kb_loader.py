"""Load the plant-disease domain (rules + vocabulary + disease metadata) from JSON."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .engine import KnowledgeBase, KnowledgeBaseError, Rule
from .explain import Vocabulary

DATA_DIR = Path(__file__).parent / "data"


@dataclass
class Domain:
    kb: KnowledgeBase
    vocab: Vocabulary
    observations: Dict[str, dict]        # leaf fact -> {category, label, question}
    diseases: List[dict]
    recommendations: Dict[str, str]
    sources: Dict[str, str]
    disclaimer: str
    rule_meta: dict

    def disease(self, key: str) -> dict:
        for d in self.diseases:
            if d["key"] == key:
                return d
        raise KeyError(f"unknown disease '{key}'. Known: {[d['key'] for d in self.diseases]}")

    def categories(self) -> Dict[str, List[str]]:
        """Observation facts grouped by category, in file order."""
        groups: Dict[str, List[str]] = {}
        for fact, meta in self.observations.items():
            groups.setdefault(meta["category"], []).append(fact)
        return groups


def _read(path: Path) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_domain(data_dir: Optional[Path] = None) -> Domain:
    data_dir = Path(data_dir) if data_dir else DATA_DIR
    rules_doc = _read(data_dir / "rules.json")
    facts_doc = _read(data_dir / "facts.json")
    diseases_doc = _read(data_dir / "diseases.json")
    sources_doc = _read(data_dir / "sources.json")

    rules = [Rule.from_dict(r) for r in rules_doc["rules"]]
    kb = KnowledgeBase(rules)

    observations = facts_doc["observations"]
    missing_q = sorted(kb.leaves - set(observations))
    if missing_q:
        raise KnowledgeBaseError(f"observable facts without a question in facts.json: {missing_q}")
    unused = sorted(set(observations) - kb.leaves)
    if unused:
        raise KnowledgeBaseError(f"facts.json lists observations no rule uses: {unused}")

    sources = sources_doc["sources"]
    for rule in rules:
        for ref in rule.sources:
            if ref not in sources:
                raise KnowledgeBaseError(f"{rule.id}: unknown source '{ref}'")

    for d in diseases_doc["diseases"]:
        for slot in ("suspect", "support", "diagnosis"):
            if d[slot] not in kb.derived:
                raise KnowledgeBaseError(f"disease {d['key']}: '{d[slot]}' is not derived by any rule")
    for rec in diseases_doc["recommendations"]:
        if rec not in kb.derived:
            raise KnowledgeBaseError(f"recommendation '{rec}' is not derived by any rule")

    labels = {f: m["label"] for f, m in observations.items()}
    labels.update(facts_doc["derived"])
    questions = {f: m["question"] for f, m in observations.items()}
    vocab = Vocabulary(labels, questions)

    return Domain(
        kb=kb,
        vocab=vocab,
        observations=observations,
        diseases=diseases_doc["diseases"],
        recommendations=diseases_doc["recommendations"],
        sources=sources,
        disclaimer=diseases_doc["disclaimer"],
        rule_meta={k: v for k, v in rules_doc.items() if k != "rules"},
    )
