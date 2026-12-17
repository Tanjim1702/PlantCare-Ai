"""Consultation layer: runs forward / backward reasoning and builds a diagnostic report.

This is the only module that knows both the generic engine and the plant domain.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from .engine import (USER, AskFunction, BackwardSession, FiredRule, QuestionRecord,
                     WorkingMemory)
from .explain import explain_how, explain_why_not
from .kb_loader import Domain

# finding statuses
SUPPORTED = "supported"          # a likely match
POSSIBLE = "possible"            # symptom pattern matches, but more information is needed
UNSUPPORTED = "unsupported"      # symptom pattern matches, but supporting evidence is absent/contradicted
NOT_INDICATED = "not_indicated"  # symptom pattern not matched

STATUS_TEXT = {
    SUPPORTED: "LIKELY MATCH",
    POSSIBLE: "POSSIBLE - more information needed",
    UNSUPPORTED: "symptoms match, but supporting evidence is missing or contradicted",
    NOT_INDICATED: "not indicated",
}


@dataclass
class Finding:
    key: str
    name: str
    status: str
    evidence_for: List[str] = field(default_factory=list)
    evidence_against: List[str] = field(default_factory=list)
    still_needed: List[str] = field(default_factory=list)     # questions never asked
    answered_unknown: List[str] = field(default_factory=list)
    recommendation: Optional[str] = None
    distinguish: str = ""


@dataclass
class ConsultationReport:
    mode: str
    findings: List[Finding]
    supported: List[str]
    outcome: str                      # "diagnosis" | "ambiguous" | "no_diagnosis"
    message: str
    memory: WorkingMemory
    questions: List[QuestionRecord] = field(default_factory=list)
    fired: List[FiredRule] = field(default_factory=list)
    rules_considered: int = 0         # rule evaluations (mode-specific meaning, see REPORT)
    user_facts_given: int = 0         # observations with a known (yes/no) value

    def finding(self, key: str) -> Finding:
        return next(f for f in self.findings if f.key == key)


# ---------------------------------------------------------------------------
def _user_evidence_in_chain(memory: WorkingMemory, fact: str, vocab, out: List[str], seen: set) -> None:
    rec = memory.record(fact)
    if rec is None or fact in seen:
        return
    seen.add(fact)
    if rec.origin == USER:
        if rec.value is True:
            out.append(vocab.label(fact))
        return
    for lit in rec.premises:
        if lit.positive:
            _user_evidence_in_chain(memory, lit.fact, vocab, out, seen)


def build_report(domain: Domain, memory: WorkingMemory, mode: str,
                 questions: Sequence[QuestionRecord] = (), fired: Sequence[FiredRule] = (),
                 rules_considered: int = 0) -> ConsultationReport:
    kb, vocab = domain.kb, domain.vocab
    findings: List[Finding] = []
    for d in domain.diseases:
        diag, susp = d["diagnosis"], d["suspect"]
        finding = Finding(d["key"], d["name"], NOT_INDICATED, distinguish=d["distinguish"])
        if memory.get(diag) is True:
            finding.status = SUPPORTED
            seen: set = set()
            _user_evidence_in_chain(memory, diag, vocab, finding.evidence_for, seen)
            for rec_fact, text in domain.recommendations.items():
                rec = memory.record(rec_fact)
                if rec and rec.value is True and any(l.fact == diag for l in rec.premises):
                    finding.recommendation = text
            # Rules that could not fire because of known-absent features
        elif memory.get(susp) is True:
            seen = set()
            _user_evidence_in_chain(memory, susp, vocab, finding.evidence_for, seen)
            unasked, unanswered = kb.open_facts(diag, memory)
            finding.still_needed = [vocab.question(f) for f in unasked]
            finding.answered_unknown = [vocab.label(f) for f in unanswered]
            finding.status = POSSIBLE if (unasked or unanswered) else UNSUPPORTED
        # evidence against: known-false literals that block this disease's diagnosis
        if finding.status in (POSSIBLE, UNSUPPORTED):
            for leaf, rule_id in kb.violations(diag, memory):
                rule = next(r for r in kb.rules if r.id == rule_id)
                lit = next(l for l in rule.premises if l.fact == leaf)
                if lit.positive:
                    text = f"{vocab.label(leaf)}: reported absent (needed by {rule_id})"
                else:
                    text = f"{vocab.label(leaf)}: reported present, which argues against it ({rule_id})"
                if text not in finding.evidence_against:
                    finding.evidence_against.append(text)
        findings.append(finding)

    supported = [f.key for f in findings if f.status == SUPPORTED]
    possible = [f for f in findings if f.status == POSSIBLE]
    if len(supported) == 1:
        outcome = "diagnosis"
        name = next(f.name for f in findings if f.key == supported[0])
        message = f"One likely match: {name}. Confirm with an expert before acting."
    elif len(supported) > 1:
        outcome = "ambiguous"
        names = ", ".join(f.name for f in findings if f.key in supported)
        message = (f"Ambiguous: more than one disease is supported ({names}). "
                   "The observations overlap; do not pick one without further checks.")
    else:
        outcome = "no_diagnosis"
        if possible:
            names = ", ".join(f.name for f in possible)
            message = (f"No disease is supported yet. Possible: {names}. "
                       "More information is needed (see 'still needed').")
        else:
            message = ("No disease in this rule base is supported by the observations. "
                       "This does not mean the plant is healthy; the problem may be outside the covered diseases.")
    given = sum(1 for v in memory.user_facts().values() if v is not None)
    return ConsultationReport(mode, findings, supported, outcome, message, memory,
                              list(questions), list(fired), rules_considered, given)


# ---------------------------------------------------------------------------
def run_forward(domain: Domain, observations: Dict[str, Optional[bool]]) -> ConsultationReport:
    """Forward chaining from a set of reported observations."""
    memory = WorkingMemory(observations)
    result = domain.kb.forward_chain(memory)
    return build_report(domain, memory, "forward", fired=result.fired,
                        rules_considered=result.rules_evaluated)


def run_backward(domain: Domain, ask: AskFunction,
                 targets: Optional[Sequence[str]] = None,
                 initial: Optional[Dict[str, Optional[bool]]] = None) -> ConsultationReport:
    """Backward chaining: try to establish each target diagnosis, asking only what is needed.

    ``targets`` are disease keys (default: all diseases, in file order).
    """
    memory = WorkingMemory(initial)
    session = BackwardSession(domain.kb, memory, ask)
    keys = list(targets) if targets else [d["key"] for d in domain.diseases]
    for key in keys:
        session.prove(domain.disease(key)["diagnosis"])
    # Recommendations follow from diagnoses already proven; never ask anything new for them.
    for rec_fact in domain.recommendations:
        if any(domain.kb.rule_status(r, memory) is True for r in domain.kb.rules_for(rec_fact)):
            session.prove(rec_fact)
    return build_report(domain, memory, "backward", session.questions, session.fired,
                        session.rules_considered)


class NeedAnswer(Exception):
    """Raised by ``step_backward`` when a question must be put to the user."""

    def __init__(self, fact: str, why):
        super().__init__(fact)
        self.fact = fact
        self.why = why


def step_backward(domain: Domain, answers: Dict[str, Optional[bool]],
                  targets: Optional[Sequence[str]] = None):
    """Stateless stepping for UIs (e.g. Streamlit).

    Re-runs the consultation from scratch using ``answers`` collected so far.
    Returns ``(NeedAnswer, None)`` if another question is needed, otherwise
    ``(None, report)``.  Deterministic reasoning makes the replay identical.
    """
    def ask(fact, why):
        if fact in answers:
            return answers[fact]
        raise NeedAnswer(fact, why)

    try:
        return None, run_backward(domain, ask, targets)
    except NeedAnswer as need:
        return need, None


# ---------------------------------------------------------------------------
def format_report(domain: Domain, report: ConsultationReport, explain: bool = False) -> str:
    vocab = domain.vocab
    out: List[str] = []
    out.append("=" * 72)
    out.append(f"DIAGNOSTIC REPORT  (mode: {report.mode} chaining)")
    out.append("=" * 72)
    out.append(report.message)
    out.append("")
    order = {SUPPORTED: 0, POSSIBLE: 1, UNSUPPORTED: 2, NOT_INDICATED: 3}
    for f in sorted(report.findings, key=lambda x: order[x.status]):
        if f.status == NOT_INDICATED:
            continue
        out.append(f"* {f.name}: {STATUS_TEXT[f.status]}")
        if f.evidence_for:
            out.append("    evidence for      : " + "; ".join(f.evidence_for))
        if f.evidence_against:
            out.append("    evidence against  : " + "; ".join(f.evidence_against))
        if f.answered_unknown:
            out.append("    answered 'unknown': " + "; ".join(f.answered_unknown))
        if f.still_needed:
            out.append("    still needed      : " + " | ".join(f.still_needed[:4])
                       + (" ..." if len(f.still_needed) > 4 else ""))
        if f.status in (SUPPORTED,) and f.recommendation:
            out.append("    next step         : " + f.recommendation)
        if f.status in (SUPPORTED, POSSIBLE) and f.distinguish:
            out.append("    how to tell apart : " + f.distinguish)
    if not any(f.status != NOT_INDICATED for f in report.findings):
        out.append("(no candidate diseases)")
    if explain:
        for f in report.findings:
            if f.status == SUPPORTED:
                out.append("")
                out.append(f"HOW was '{f.name}' reached?")
                out.append(explain_how(report.memory, domain.disease(f.key)["diagnosis"], vocab))
            elif f.status == UNSUPPORTED:
                out.append("")
                out.append(f"WHY NOT '{f.name}'?")
                out.append(explain_why_not(domain.kb, domain.disease(f.key)["diagnosis"], report.memory, vocab))
    out.append("")
    out.append("Rules fired: " + (", ".join(r.rule_id for r in report.fired) or "none")
               + f"   |   questions asked: {len(report.questions)}")
    out.append("")
    out.append(domain.disclaimer)
    return "\n".join(out)
