"""Domain-independent rule-based inference engine.

This module knows nothing about plants.  It provides:

* ``Literal`` / ``Rule``      - rule representation (IF premises THEN conclusion)
* ``WorkingMemory``           - facts with provenance (user-reported vs inferred)
* ``KnowledgeBase``           - rule index, validation, forward chaining
* ``BackwardSession``         - goal-driven backward chaining with question asking

Truth values are three-valued: ``True``, ``False`` and ``None`` (unknown).
"Unknown" (the user could not tell, or the fact was never established) is
deliberately different from "False" (the user reported that it is absent).

Conventions
-----------
* A premise written ``"not x"`` is satisfied only when ``x`` is *known* to be
  false.  An unknown ``x`` does not satisfy it.
* A fact that is the conclusion of at least one rule is *derived*.  Every other
  fact that appears in a premise is a *leaf* (an observation that can be asked
  of the user).  Negation is only allowed on leaves.
* Conclusions are always positive (``fact = True``).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

USER = "user"
INFERRED = "inferred"


class KnowledgeBaseError(ValueError):
    """Raised when a rule base is malformed."""


# --------------------------------------------------------------------------
# Rules
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Literal:
    """A fact name with a polarity (``positive=False`` means ``NOT fact``)."""

    fact: str
    positive: bool = True

    @classmethod
    def parse(cls, text: str) -> "Literal":
        text = text.strip()
        if text.lower().startswith("not "):
            return cls(text[4:].strip(), False)
        return cls(text, True)

    def evaluate(self, value: Optional[bool]) -> Optional[bool]:
        """Truth of the literal given the fact's value (None stays None)."""
        if value is None:
            return None
        return value == self.positive

    def __str__(self) -> str:
        return self.fact if self.positive else f"NOT {self.fact}"


@dataclass(frozen=True)
class Rule:
    id: str
    premises: Tuple[Literal, ...]
    conclusion: str
    priority: int = 0
    sources: Tuple[str, ...] = ()
    note: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "Rule":
        try:
            return cls(
                id=str(data["id"]),
                premises=tuple(Literal.parse(p) for p in data["if"]),
                conclusion=str(data["then"]),
                priority=int(data.get("priority", 0)),
                sources=tuple(data.get("sources", ())),
                note=str(data.get("note", "")),
            )
        except KeyError as exc:  # pragma: no cover - message path
            raise KnowledgeBaseError(f"rule is missing key {exc}: {data}") from exc

    def __str__(self) -> str:
        cond = " AND ".join(str(p) for p in self.premises)
        return f"{self.id}: IF {cond} THEN {self.conclusion}"


# --------------------------------------------------------------------------
# Working memory
# --------------------------------------------------------------------------
@dataclass
class FactRecord:
    name: str
    value: Optional[bool]
    origin: str                                  # USER or INFERRED
    rule_id: Optional[str] = None                # rule that produced it
    premises: Tuple[Literal, ...] = ()           # premises of that rule
    alt_rules: List[str] = field(default_factory=list)  # other rules that also fired
    order: int = 0                               # insertion order
    note: str = ""


class WorkingMemory:
    """Facts established during one consultation, with provenance."""

    def __init__(self, initial: Optional[Dict[str, Optional[bool]]] = None):
        self._records: Dict[str, FactRecord] = {}
        self._counter = 0
        self.conflicts: List[str] = []
        for name, value in (initial or {}).items():
            self.set_user(name, value)

    # -- writing ---------------------------------------------------------
    def set_user(self, name: str, value: Optional[bool]) -> bool:
        return self._store(FactRecord(name, value, USER))

    def set_inferred(
        self,
        name: str,
        value: Optional[bool],
        rule_id: Optional[str] = None,
        premises: Sequence[Literal] = (),
        note: str = "",
    ) -> bool:
        return self._store(
            FactRecord(name, value, INFERRED, rule_id, tuple(premises), note=note)
        )

    def _store(self, rec: FactRecord) -> bool:
        """Store a record.  Returns True only if working memory gained information."""
        old = self._records.get(rec.name)
        if old is None or old.value is None:
            self._counter += 1
            rec.order = self._counter
            self._records[rec.name] = rec
            return rec.value is not None or old is None
        if old.value == rec.value:                 # duplicate conclusion
            if rec.rule_id and rec.rule_id != old.rule_id and rec.rule_id not in old.alt_rules:
                old.alt_rules.append(rec.rule_id)
            return False
        # contradictory: keep the first value, remember the conflict
        self.conflicts.append(
            f"{rec.name}: kept {old.value} ({old.origin}"
            f"{'/' + old.rule_id if old.rule_id else ''}), ignored {rec.value}"
            f" ({rec.origin}{'/' + rec.rule_id if rec.rule_id else ''})"
        )
        return False

    # -- reading ---------------------------------------------------------
    def get(self, name: str) -> Optional[bool]:
        rec = self._records.get(name)
        return rec.value if rec else None

    def record(self, name: str) -> Optional[FactRecord]:
        return self._records.get(name)

    def is_recorded(self, name: str) -> bool:
        """True if the fact has been asked/derived, even if the answer was 'unknown'."""
        return name in self._records

    def records(self) -> List[FactRecord]:
        return sorted(self._records.values(), key=lambda r: r.order)

    def user_facts(self) -> Dict[str, Optional[bool]]:
        return {r.name: r.value for r in self.records() if r.origin == USER}

    def true_facts(self) -> List[str]:
        return [r.name for r in self.records() if r.value is True]

    def __contains__(self, name: str) -> bool:
        return self.is_recorded(name)

    def __len__(self) -> int:
        return len(self._records)


# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------
@dataclass
class FiredRule:
    rule_id: str
    conclusion: str
    new_fact: bool          # False if the conclusion was already in memory
    step: int


@dataclass
class ForwardResult:
    memory: WorkingMemory
    fired: List[FiredRule]
    rules_evaluated: int
    stopped_reason: str     # "fixpoint" or "max_firings"

    @property
    def new_facts(self) -> List[str]:
        return [f.conclusion for f in self.fired if f.new_fact]


@dataclass(frozen=True)
class Why:
    """Context for a question: which rule needs the fact, and for which goal."""

    fact: str
    rule: Optional[Rule]
    goal: str
    chain: Tuple[Tuple[str, str], ...]   # (rule_id, goal) frames, top goal first


@dataclass
class QuestionRecord:
    number: int
    fact: str
    answer: Optional[bool]
    why: Why


AskFunction = Callable[[str, Why], Optional[bool]]


# --------------------------------------------------------------------------
# Knowledge base + forward chaining
# --------------------------------------------------------------------------
class KnowledgeBase:
    def __init__(self, rules: Sequence[Rule], allow_cycles: bool = False):
        ids = [r.id for r in rules]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise KnowledgeBaseError(f"duplicate rule ids: {sorted(dupes)}")
        self.rules: Tuple[Rule, ...] = tuple(rules)
        self._by_conclusion: Dict[str, List[Rule]] = {}
        for rule in self.rules:
            self._by_conclusion.setdefault(rule.conclusion, []).append(rule)
        for lst in self._by_conclusion.values():
            lst.sort(key=self._order_key)
        self.derived = frozenset(self._by_conclusion)
        premise_facts = {l.fact for r in self.rules for l in r.premises}
        self.leaves = frozenset(premise_facts - self.derived)
        self._validate(allow_cycles)

    @staticmethod
    def _order_key(rule: Rule):
        """Conflict-resolution order: priority, then specificity, then id."""
        return (-rule.priority, -len(rule.premises), rule.id)

    def _validate(self, allow_cycles: bool) -> None:
        for rule in self.rules:
            if not rule.premises:
                raise KnowledgeBaseError(f"{rule.id}: rule has no premises")
            names = {l.fact for l in rule.premises}
            if rule.conclusion in names:
                raise KnowledgeBaseError(f"{rule.id}: conclusion appears in its own premises")
            for lit in rule.premises:
                if not lit.positive and lit.fact in self.derived:
                    raise KnowledgeBaseError(
                        f"{rule.id}: negation of derived fact '{lit.fact}' is not allowed "
                        "(negate observable facts only)"
                    )
        if not allow_cycles:
            cycle = self.find_cycle()
            if cycle:
                raise KnowledgeBaseError("cyclic rules: " + " -> ".join(cycle))

    def find_cycle(self) -> Optional[List[str]]:
        """Return one dependency cycle among derived facts, or None."""
        state: Dict[str, int] = {}
        path: List[str] = []

        def visit(fact: str) -> Optional[List[str]]:
            state[fact] = 1
            path.append(fact)
            for rule in self._by_conclusion.get(fact, []):
                for lit in rule.premises:
                    if lit.fact not in self.derived:
                        continue
                    if state.get(lit.fact) == 1:
                        return path[path.index(lit.fact):] + [lit.fact]
                    if state.get(lit.fact) is None:
                        found = visit(lit.fact)
                        if found:
                            return found
            path.pop()
            state[fact] = 2
            return None

        for fact in sorted(self.derived):
            if state.get(fact) is None:
                found = visit(fact)
                if found:
                    return found
        return None

    # -- queries ---------------------------------------------------------
    def rules_for(self, goal: str) -> List[Rule]:
        return list(self._by_conclusion.get(goal, ()))

    def rule_status(self, rule: Rule, memory: WorkingMemory) -> Optional[bool]:
        """True: all premises hold. False: some premise is known not to hold.
        None: no premise is violated but at least one is unknown."""
        unknown = False
        for lit in rule.premises:
            result = lit.evaluate(memory.get(lit.fact))
            if result is False:
                return False
            if result is None:
                unknown = True
        return None if unknown else True

    def reachable_leaves(self, goal: str) -> List[str]:
        """Every observation that any chain of rules for ``goal`` could consult."""
        out: List[str] = []
        seen = set()

        def visit(fact: str) -> None:
            if fact in seen:
                return
            seen.add(fact)
            if fact not in self.derived:
                out.append(fact)
                return
            for rule in self.rules_for(fact):
                for lit in rule.premises:
                    visit(lit.fact)

        visit(goal)
        return out

    def open_facts(self, goal: str, memory: WorkingMemory) -> Tuple[List[str], List[str]]:
        """Observations that could still change the status of ``goal``.

        Returns ``(unasked, unanswered)``: leaves never asked, and leaves the user
        answered 'unknown'.  Rules that are already violated are ignored.
        """
        unasked: List[str] = []
        unanswered: List[str] = []
        seen = set()

        def visit(fact: str) -> None:
            if fact in seen:
                return
            seen.add(fact)
            for rule in self.rules_for(fact):
                if self.rule_status(rule, memory) is False:
                    continue
                for lit in rule.premises:
                    if lit.evaluate(memory.get(lit.fact)) is True:
                        continue
                    if lit.fact in self.derived:
                        visit(lit.fact)
                    elif not memory.is_recorded(lit.fact):
                        if lit.fact not in unasked:
                            unasked.append(lit.fact)
                    elif memory.get(lit.fact) is None and lit.fact not in unanswered:
                        unanswered.append(lit.fact)

        visit(goal)
        return unasked, unanswered

    def violations(self, goal: str, memory: WorkingMemory) -> List[Tuple[str, str]]:
        """Known-false literals blocking ``goal``: list of ``(leaf_fact, rule_id)``."""
        out: List[Tuple[str, str]] = []
        seen = set()

        def visit(fact: str) -> None:
            if fact in seen:
                return
            seen.add(fact)
            for rule in self.rules_for(fact):
                for lit in rule.premises:
                    value = memory.get(lit.fact)
                    if lit.fact in self.derived:
                        if value is not True:
                            visit(lit.fact)
                    elif lit.evaluate(value) is False and (lit.fact, rule.id) not in out:
                        out.append((lit.fact, rule.id))

        visit(goal)
        return out

    # -- forward chaining ------------------------------------------------
    def forward_chain(self, memory: WorkingMemory, max_firings: int = 10_000) -> ForwardResult:
        """Recognise-act cycle until no un-fired rule is applicable.

        Conflict resolution: among applicable rules pick the highest priority,
        then the most specific (most premises), then the lowest id.  Refraction:
        a rule fires at most once.  Termination is therefore guaranteed (finite
        rules), even for cyclic rule sets.
        """
        fired_ids = set()
        fired: List[FiredRule] = []
        evaluated = 0
        reason = "fixpoint"
        while True:
            agenda: List[Rule] = []
            for rule in self.rules:
                if rule.id in fired_ids:
                    continue
                evaluated += 1
                if self.rule_status(rule, memory) is True:
                    agenda.append(rule)
            if not agenda:
                break
            if len(fired) >= max_firings:
                reason = "max_firings"
                break
            rule = min(agenda, key=self._order_key)
            fired_ids.add(rule.id)
            new = memory.set_inferred(rule.conclusion, True, rule.id, rule.premises)
            fired.append(FiredRule(rule.id, rule.conclusion, new, len(fired) + 1))
        return ForwardResult(memory, fired, evaluated, reason)


# --------------------------------------------------------------------------
# Backward chaining
# --------------------------------------------------------------------------
class BackwardSession:
    """Goal-driven reasoning that asks the user only for missing observations.

    One session can prove several goals; facts already asked or derived are
    shared, so nothing is ever asked twice.
    """

    def __init__(self, kb: KnowledgeBase, memory: WorkingMemory, ask: AskFunction):
        self.kb = kb
        self.memory = memory
        self.ask = ask
        self.questions: List[QuestionRecord] = []
        self.fired: List[FiredRule] = []
        self.rules_considered = 0
        self._stack: List[Tuple[Rule, str]] = []
        self._active: set = set()
        self._cycle_hits = 0

    def prove(self, goal: str) -> Optional[bool]:
        """Return True / False / None (unknown) for ``goal``."""
        mem = self.memory
        if mem.is_recorded(goal):
            return mem.get(goal)
        if goal not in self.kb.derived:
            return self._ask(goal)
        if goal in self._active:                 # cycle guard
            self._cycle_hits += 1
            return None

        self._active.add(goal)
        hits_before = self._cycle_hits
        try:
            saw_unknown = False
            for rule in self.kb.rules_for(goal):
                self.rules_considered += 1
                status = self._try_rule(rule, goal)
                if status is True:
                    new = mem.set_inferred(goal, True, rule.id, rule.premises)
                    self.fired.append(FiredRule(rule.id, goal, new, len(self.fired) + 1))
                    return True
                if status is None:
                    saw_unknown = True
            result: Optional[bool] = None if saw_unknown else False
            if self._cycle_hits > hits_before:
                return result                    # depended on an unfinished goal: don't cache
            note = ("insufficient evidence" if saw_unknown
                    else "no rule could establish it")
            mem.set_inferred(goal, result, note=note)
            return result
        finally:
            self._active.discard(goal)

    def _try_rule(self, rule: Rule, goal: str) -> Optional[bool]:
        mem = self.memory
        # 1. Free information first: already-known premises can settle the rule
        #    before any question is asked.
        unknown_known = False
        for lit in rule.premises:
            if mem.is_recorded(lit.fact):
                result = lit.evaluate(mem.get(lit.fact))
                if result is False:
                    return False
                if result is None:
                    unknown_known = True
        if unknown_known:
            return None
        # 2. Establish the remaining premises in order.
        for lit in rule.premises:
            if mem.is_recorded(lit.fact):
                continue
            self._stack.append((rule, goal))
            try:
                value = self.prove(lit.fact)
            finally:
                self._stack.pop()
            result = lit.evaluate(value)
            if result is None:
                return None
            if result is False:
                return False
        return True

    def _ask(self, fact: str) -> Optional[bool]:
        if self._stack:
            rule, goal = self._stack[-1]
        else:
            rule, goal = None, fact
        why = Why(fact, rule, goal, tuple((r.id, g) for r, g in self._stack))
        answer = self.ask(fact, why)
        if answer is not None and not isinstance(answer, bool):
            raise TypeError(f"ask() must return True, False or None, got {answer!r}")
        self.memory.set_user(fact, answer)
        self.questions.append(QuestionRecord(len(self.questions) + 1, fact, answer, why))
        return answer
