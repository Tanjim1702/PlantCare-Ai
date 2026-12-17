"""Human-readable explanations: 'why was this asked?' and 'how was this concluded?'."""
from __future__ import annotations

from typing import Dict, List, Optional

from .engine import INFERRED, USER, KnowledgeBase, Literal, Rule, WorkingMemory, Why


class Vocabulary:
    """Maps fact names to readable labels and question texts."""

    def __init__(self, labels: Optional[Dict[str, str]] = None,
                 questions: Optional[Dict[str, str]] = None):
        self.labels = labels or {}
        self.questions = questions or {}

    def label(self, fact: str) -> str:
        return self.labels.get(fact) or fact.replace("_", " ")

    def question(self, fact: str) -> str:
        return self.questions.get(fact) or f"Is this true: {self.label(fact)}?"

    def literal(self, lit: Literal) -> str:
        text = self.label(lit.fact)
        return text if lit.positive else f"NOT ({text})"

    def rule(self, rule: Rule) -> str:
        cond = " AND ".join(self.literal(l) for l in rule.premises)
        return f"{rule.id}: IF {cond} THEN {self.label(rule.conclusion)}"


def _yn(value: Optional[bool]) -> str:
    return {True: "yes", False: "no", None: "unknown"}[value]


def explain_why(why: Why, vocab: Vocabulary) -> str:
    """Why is the engine asking about ``why.fact``?"""
    lines: List[str] = []
    if why.rule is None:
        lines.append(f"You asked about '{vocab.label(why.fact)}' directly, so it is being asked as the goal itself.")
        return "\n".join(lines)
    rule = why.rule
    lit = next(l for l in rule.premises if l.fact == why.fact)
    lines.append(f"I am asking about '{vocab.label(why.fact)}' because rule {rule.id} needs it:")
    lines.append(f"    {vocab.rule(rule)}")
    if why.chain:
        lines.append("This rule is part of the following line of reasoning (top goal first):")
        for depth, (rule_id, goal) in enumerate(why.chain):
            lines.append(f"    {'  ' * depth}-> trying to establish '{vocab.label(goal)}' (via {rule_id})")
    if lit.positive:
        lines.append("Effect of your answer: 'yes' satisfies this condition; 'no' or 'unknown' means "
                     f"{rule.id} cannot fire.")
    else:
        lines.append("Effect of your answer: this condition requires the feature to be ABSENT. 'no' satisfies it; "
                     f"'yes' blocks {rule.id}; 'unknown' leaves it unresolved (the rule cannot fire).")
    return "\n".join(lines)


def explain_how(memory: WorkingMemory, fact: str, vocab: Vocabulary,
                indent: int = 0, _seen: Optional[set] = None) -> str:
    """How was ``fact`` concluded?  Shows the rule chain down to user-reported facts."""
    seen = _seen if _seen is not None else set()
    pad = "  " * indent
    rec = memory.record(fact)
    label = vocab.label(fact)
    if rec is None:
        return f"{pad}- {label}: not established"
    if rec.origin == USER:
        return f"{pad}- {label}: {_yn(rec.value)}   [reported by user]"
    if rec.value is not True:
        why_not = f" ({rec.note})" if rec.note else ""
        return f"{pad}- {label}: {_yn(rec.value)}   [inferred]{why_not}"
    extra = f" (also derivable via {', '.join(rec.alt_rules)})" if rec.alt_rules else ""
    lines = [f"{pad}- {label}: TRUE   [inferred by {rec.rule_id}]{extra}"]
    if fact in seen:
        return "\n".join(lines)
    seen = seen | {fact}
    for lit in rec.premises:
        if lit.positive:
            lines.append(explain_how(memory, lit.fact, vocab, indent + 1, seen))
        else:
            sub = memory.record(lit.fact)
            lines.append(f"{pad}  - required ABSENT: {vocab.label(lit.fact)}: {_yn(sub.value if sub else None)}"
                         f"   [{'reported by user' if sub and sub.origin == USER else 'not recorded'}]")
    return "\n".join(lines)


def explain_why_not(kb: KnowledgeBase, goal: str, memory: WorkingMemory, vocab: Vocabulary) -> str:
    """Why has ``goal`` NOT been concluded?  One block per candidate rule."""
    lines = [f"'{vocab.label(goal)}' was not concluded:"]
    rules = kb.rules_for(goal)
    if not rules:
        lines.append("  (no rule concludes this fact; it is an observation)")
    for rule in rules:
        lines.append(f"  {vocab.rule(rule)}")
        for lit in rule.premises:
            value = memory.get(lit.fact)
            state = lit.evaluate(value)
            if state is True:
                mark = "met"
            elif state is False:
                mark = "NOT met (known: " + _yn(value) + ")"
            else:
                mark = "unresolved (unknown or not asked)"
            lines.append(f"      * {vocab.literal(lit)}: {mark}")
    return "\n".join(lines)
