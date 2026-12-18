
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from fractions import Fraction as Fr
from math import gcd, lcm
from pathlib import Path

from owlready2 import World

ONTO_IRI = "http://www.semanticweb.org/fraction-its/ontology#"
MASTERY_THRESHOLD = 0.95


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def first(values, default=None):
    """Owlready returns lists for most properties; take the first value."""
    if values is None:
        return default
    if isinstance(values, list):
        return values[0] if values else default
    return values


def name_of(entity) -> str:
    lab = first(getattr(entity, "label", None))
    return str(lab) if lab else entity.name


def text_of(entity) -> str:
    com = first(getattr(entity, "comment", None))
    return str(com) if com else ""


def fmt(pair) -> str:
    n, d = pair
    return str(n) if d == 1 else f"{n}/{d}"


def parse_answer(text: str):
    """Turn '3/4', ' 3 / 4 ', '2' or '-1/2' into (numerator, denominator). Raises ValueError."""
    t = text.strip().replace(" ", "")
    if not t:
        raise ValueError("Please type an answer.")
    m = re.fullmatch(r"(-?\d+)(?:/(\d+))?", t)
    if not m:
        raise ValueError("Type a fraction like 3/4 or a whole number like 2.")
    n = int(m.group(1))
    d = int(m.group(2)) if m.group(2) else 1
    if d == 0:
        raise ValueError("The denominator can't be 0.")
    return n, d


def is_simplest(pair) -> bool:
    return gcd(abs(pair[0]), pair[1]) == 1


def simplify(pair):
    g = gcd(abs(pair[0]), pair[1]) or 1
    return pair[0] // g, pair[1] // g


def safe_slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", name.strip()).strip("_")
    return slug or "Learner"



@dataclass
class Question:
    qid: str                       
    skill_name: str            
    qtype: str                   
    a: tuple                    
    b: tuple | None         
    correct: tuple               
    answer_format: str            
    text: str
    difficulty: int
    misconception_names: list = field(default_factory=list)
    target_denominator: int | None = None
    generated: bool = False

    def choices(self):
        """Answer options for comparison questions."""
        return [fmt(self.a), fmt(self.b), "They are equal"]

    def correct_choice(self):
        va, vb = Fr(*self.a), Fr(*self.b)
        if va == vb:
            return "They are equal"
        return fmt(self.a) if va > vb else fmt(self.b)


@dataclass
class Diagnosis:
    correct: bool
    misconception: str | None = None   # ontology individual name
    message: str = ""                  # short message when no misconception matched


class OntologyKB:
    def __init__(self, base_owl: Path, progress_owl: Path | None = None):
        self.base_owl = Path(base_owl)
        self.progress_owl = Path(progress_owl) if progress_owl else None
        self.world = World()
        source = self.progress_owl if (self.progress_owl and self.progress_owl.exists()) else self.base_owl
        with open(source, "rb") as fh:
            self.onto = self.world.get_ontology(ONTO_IRI.rstrip("#")).load(fileobj=fh)
        self.o = self.onto  # short alias

 
    def get(self, name: str):
        return self.onto[name]

    def skills(self):
        return sorted(self.o.Skill.instances(), key=lambda s: first(s.teachingOrder, 99))

    def direct_prereqs(self, skill):
        return list(skill.hasDirectPrerequisite)

    def all_prereqs(self, skill):
        """Transitive closure of hasDirectPrerequisite (works without a reasoner)."""
        seen, stack = [], list(skill.hasDirectPrerequisite)
        while stack:
            s = stack.pop()
            if s not in seen:
                seen.append(s)
                stack.extend(s.hasDirectPrerequisite)
        return sorted(seen, key=lambda s: first(s.teachingOrder, 99))

    def exercises_for(self, skill):
        return [e for e in self.o.Exercise.instances() if first(e.practisesSkill) == skill]

    def misconceptions_for(self, skill):
        return [m for m in self.o.Misconception.instances() if skill in m.occursInSkill]

    def hints_for(self, misconception):
        hints = sorted(misconception.addressedByHint, key=lambda h: first(h.hintLevel, 9))
        return {first(h.hintLevel): h for h in hints}

    def badge_for(self, skill):
        for b in self.o.Badge.instances():
            if first(b.awardedForSkill) == skill:
                return b
        return None

    def erroneous_examples(self):
        return list(self.o.ErroneousExample.instances())

    def all_misconceptions(self):
        return list(self.o.Misconception.instances())

    # ---------- exercises -> Question ----------
    def to_question(self, ex) -> Question:
        a_ind, b_ind, c_ind = first(ex.hasFirstOperand), first(ex.hasSecondOperand), first(ex.hasCorrectAnswer)
        pair = lambda f: (first(f.numeratorValue), first(f.denominatorValue)) if f is not None else None
        return Question(
            qid=ex.name,
            skill_name=first(ex.practisesSkill).name,
            qtype=first(ex.questionType),
            a=pair(a_ind), b=pair(b_ind), correct=pair(c_ind),
            answer_format=first(ex.answerFormat, "simplest fraction"),
            text=first(ex.questionText),
            difficulty=first(ex.difficultyLevel, 1),
            misconception_names=[m.name for m in ex.canRevealMisconception],
            target_denominator=first(ex.targetDenominator),
        )

    # ---------- learners (student model stored in the ontology) ----------
    def get_or_create_learner(self, display_name: str):
        ind_name = "Learner_" + safe_slug(display_name)
        learner = self.onto[ind_name]
        if learner is None:
            with self.onto:
                learner = self.o.Learner(ind_name)
                learner.learnerName = display_name
                learner.label = [display_name]
                learner.points = 0
        return learner

    def mastery_record(self, learner, skill, create=True):
        for r in learner.hasMasteryRecord:
            if first(r.forSkill) == skill:
                return r
        if not create:
            return None
        with self.onto:
            r = self.o.MasteryRecord(f"MR_{learner.name.replace('Learner_', '')}_{first(skill.skillCode, skill.name)}")
            r.forSkill = skill
            r.masteryProbability = BKT.P_INIT
            r.masteryStatus = "not started"
            r.attemptCount = 0
            learner.hasMasteryRecord.append(r)
        return r

    def mastery(self, learner, skill) -> float:
        r = self.mastery_record(learner, skill, create=False)
        return float(first(r.masteryProbability, BKT.P_INIT)) if r else BKT.P_INIT

    def is_mastered(self, learner, skill) -> bool:
        r = self.mastery_record(learner, skill, create=False)
        return bool(r) and first(r.masteryStatus) == "mastered"

    def save(self):
        if self.progress_owl:
            self.onto.save(file=str(self.progress_owl), format="rdfxml")

    def reset_learner(self, learner):
        from owlready2 import destroy_entity
        for r in list(learner.hasMasteryRecord):
            destroy_entity(r)
        destroy_entity(learner)

    def run_reasoner(self):
        """Run HermiT (needs Java). Inferred facts go into a separate in-memory ontology,
        so they are shown in the app but not written into the saved file."""
        from owlready2 import sync_reasoner
        sync_reasoner(self.world, infer_property_values=True, debug=0)



def _bug_values(rule: str, q: Question):
    """Return the answer(s) a learner holding this misconception would give.
    Each item is ('value', Fraction) to match by value, ('exact', (n, d)) to match exactly,
    or ('choice', label) for comparison questions."""
    a, b = q.a, q.b
    out = []
    if q.qtype == "add" and b:
        if rule == "add_tops_add_bottoms":
            out.append(("value", Fr(a[0] + b[0], a[1] + b[1])))
        if rule == "add_tops_keep_larger_bottom" and a[1] != b[1]:
            out.append(("value", Fr(a[0] + b[0], max(a[1], b[1]))))
    elif q.qtype == "subtract" and b:
        if rule == "sub_tops_sub_bottoms" and a[1] != b[1]:
            out.append(("value", Fr(a[0] - b[0], a[1] - b[1])))
        if rule == "sub_tops_keep_smaller_bottom" and a[1] != b[1]:
            out.append(("value", Fr(a[0] - b[0], min(a[1], b[1]))))
    elif q.qtype == "multiply" and b:
        if rule == "mul_tops_keep_bottom" and a[1] == b[1]:
            out.append(("value", Fr(a[0] * b[0], a[1])))
    elif q.qtype == "divide" and b:
        if rule == "div_tops_keep_bottom" and a[1] == b[1]:
            out.append(("value", Fr(a[0], b[0] * a[1])))
        if rule == "div_flip_first":
            out.append(("value", Fr(a[1] * b[0], a[0] * b[1])))
        if rule == "div_flip_both":
            out.append(("value", Fr(a[1] * b[1], a[0] * b[0])))
    elif q.qtype == "simplify":
        if rule == "simplify_one_part":
            g = gcd(*a)
            out += [("exact", (a[0] // g, a[1])), ("exact", (a[0], a[1] // g))]
    elif q.qtype == "equivalent":
        if rule == "simplify_one_part":   # changed only the denominator
            out.append(("exact", (a[0], q.target_denominator)))
    elif q.qtype == "identify":
        if rule == "part_part":
            out.append(("exact", (a[0], a[1] - a[0])))
    elif q.qtype == "compare" and b:
        la, lb = fmt(a), fmt(b)
        if rule == "compare_bigger_numbers":
            pick = la if (a[0], a[1]) > (b[0], b[1]) else lb
            out.append(("choice", pick))
        if rule == "compare_bigger_denominator" and a[1] != b[1]:
            out.append(("choice", la if a[1] > b[1] else lb))
        if rule == "compare_gap":
            ga, gb = a[1] - a[0], b[1] - b[0]
            out.append(("choice", "They are equal" if ga == gb else (la if ga < gb else lb)))
    return out


def diagnose(kb: OntologyKB, q: Question, raw_answer: str) -> Diagnosis:
    """Mark an answer. Raises ValueError for answers that cannot be read (no penalty)."""
    # ----- multiple choice (comparison) -----
    if q.answer_format == "choice":
        if raw_answer == q.correct_choice():
            return Diagnosis(True)
        for mname in q.misconception_names:
            m = kb.get(mname)
            for kind, val in _bug_values(first(m.bugRuleId, ""), q):
                if kind == "choice" and val == raw_answer and val != q.correct_choice():
                    return Diagnosis(False, mname)
        return Diagnosis(False, message="Not quite. Try writing both fractions with the same denominator.")

    ans = parse_answer(raw_answer)

    # ----- whole-number answers (GCF, LCD) -----
    if q.answer_format == "whole number":
        if ans[1] != 1:
            raise ValueError("This answer should be a whole number, e.g. 6.")
        n, target = ans[0], q.correct[0]
        if n == target:
            return Diagnosis(True)
        if q.qtype == "gcf" and n > 0 and q.a[0] % n == 0 and q.a[1] % n == 0:
            return Diagnosis(False, message=f"{n} is a common factor, but not the GREATEST one. Is there a bigger number that divides both?")
        if q.qtype == "lcd" and n > 0 and n % q.a[1] == 0 and n % q.b[1] == 0:
            return Diagnosis(False, message=f"{n} is a common denominator, but not the LOWEST one. Look for a smaller number both denominators divide into.")
        return Diagnosis(False, message="Not quite. List the factors (or multiples) of each number and look for the match.")

    # ----- exact-fraction answers (identify, equivalent, reciprocal) -----
    if q.answer_format == "exact fraction":
        if ans == tuple(q.correct):
            return Diagnosis(True)
        mis = _match_bugs(kb, q, ans)
        if mis:
            return Diagnosis(False, mis)
        if q.qtype == "equivalent" and Fr(*ans) == Fr(*q.correct):
            return Diagnosis(False, message=f"Same value, but the denominator must be {q.target_denominator}.")
        if q.qtype == "reciprocal" and ans == tuple(q.a):
            return Diagnosis(False, message="That is the same fraction. To find the reciprocal, swap the top and bottom.")
        return Diagnosis(False, message="Not quite. Check the meaning of the numerator and the denominator.")

    # ----- simplest-fraction answers (simplify and the four operations) -----
    if Fr(*ans) == Fr(*q.correct):
        if is_simplest(ans):
            return Diagnosis(True)
        return Diagnosis(False, "M09_NotSimplified")
    mis = _match_bugs(kb, q, ans)
    if mis:
        return Diagnosis(False, mis)
    return Diagnosis(False, message="Not quite. Look at the steps for this skill and try again.")


def _match_bugs(kb, q, ans):
    for mname in q.misconception_names:
        m = kb.get(mname)
        if m is None:
            continue
        for kind, val in _bug_values(first(m.bugRuleId, ""), q):
            if kind == "value" and Fr(*ans) == val and val != Fr(*q.correct):
                return mname
            if kind == "exact" and tuple(ans) == tuple(val) and tuple(val) != tuple(q.correct):
                return mname
    return None


def worked_solution(q: Question) -> str:
    """Step-by-step explanation shown after the second wrong attempt (explainable feedback)."""
    a, b = q.a, q.b
    if q.qtype == "identify":
        return f"The whole has {a[1]} equal parts (denominator) and {a[0]} are shaded (numerator), so the answer is {fmt(a)}."
    if q.qtype == "gcf":
        return f"Factors that divide both {a[0]} and {a[1]}: the greatest is {gcd(*a)}."
    if q.qtype == "lcd":
        return f"Multiples of {a[1]} and {b[1]}: the first one they share is {lcm(a[1], b[1])}."
    if q.qtype == "equivalent":
        k = q.target_denominator // a[1]
        return f"{a[1]} x {k} = {q.target_denominator}, so multiply the top by {k} too: {a[0]} x {k} = {a[0]*k}. Answer: {a[0]*k}/{q.target_denominator}."
    if q.qtype == "reciprocal":
        return f"Swap the numerator and denominator: {fmt(a)} becomes {a[1]}/{a[0]}."
    if q.qtype == "simplify":
        g = gcd(*a)
        return f"The GCF of {a[0]} and {a[1]} is {g}. {a[0]} ÷ {g} = {a[0]//g} and {a[1]} ÷ {g} = {a[1]//g}. Answer: {fmt(simplify(a))}."
    if q.qtype == "compare":
        L = lcm(a[1], b[1])
        na, nb = a[0] * L // a[1], b[0] * L // b[1]
        return (f"Common denominator {L}: {fmt(a)} = {na}/{L} and {fmt(b)} = {nb}/{L}. "
                f"Compare the numerators {na} and {nb}. Answer: {q.correct_choice()}.")
    if q.qtype in ("add", "subtract"):
        sign = "+" if q.qtype == "add" else "-"
        L = lcm(a[1], b[1])
        na, nb = a[0] * L // a[1], b[0] * L // b[1]
        raw = (na + nb) if q.qtype == "add" else (na - nb)
        steps = "" if a[1] == b[1] else f"Common denominator {L}: {fmt(a)} = {na}/{L}, {fmt(b)} = {nb}/{L}. "
        return f"{steps}{na}/{L} {sign} {nb}/{L} = {raw}/{L}, which simplifies to {fmt(simplify((raw, L)))}."
    if q.qtype == "multiply":
        n, d = a[0] * b[0], a[1] * b[1]
        return f"Multiply tops: {a[0]} x {b[0]} = {n}. Multiply bottoms: {a[1]} x {b[1]} = {d}. {n}/{d} simplifies to {fmt(simplify((n, d)))}."
    if q.qtype == "divide":
        n, d = a[0] * b[1], a[1] * b[0]
        return (f"Keep {fmt(a)}, change ÷ to x, flip {fmt(b)} to {b[1]}/{b[0]}. "
                f"{fmt(a)} x {b[1]}/{b[0]} = {n}/{d}, which simplifies to {fmt(simplify((n, d)))}.")
    return f"The answer is {fmt(q.correct)}."


def _proper(rng, dmin, dmax):
    d = rng.randint(dmin, dmax)
    n = rng.randint(1, d - 1)
    return simplify((n, d))


def generate_question(kb: OntologyKB, skill, difficulty: int, rng: random.Random | None = None) -> Question:
    rng = rng or random.Random()
    code = first(skill.skillCode, "")
    dmax = {1: 8, 2: 10, 3: 12}.get(difficulty, 10)
    misc = [m.name for m in kb.misconceptions_for(skill)]
    qtype, a, b, target, fmt_ = None, None, None, None, "simplest fraction"

    if code in ("S01", "S02"):
        qtype, fmt_ = "identify", "exact fraction"
        d = rng.randint(3, dmax); a = (rng.randint(1, d - 1), d)
        text = f"A bar is cut into {a[1]} equal parts and {a[0]} parts are shaded. What fraction of the bar is shaded?"
        correct = a
    elif code == "S03":
        qtype, fmt_ = "gcf", "whole number"
        x, y = _proper(rng, 3, 9); g = rng.randint(2, 3 + difficulty)
        a = (x * g, y * g); correct = (g, 1)
        text = f"What is the greatest common factor (GCF) of the numerator and denominator of {fmt(a)}?"
    elif code == "S04":
        qtype, fmt_ = "lcd", "whole number"
        d1, d2 = rng.sample(range(2, dmax + 1), 2)
        a, b = (rng.randint(1, d1 - 1), d1), (rng.randint(1, d2 - 1), d2)
        correct = (lcm(d1, d2), 1)
        text = f"What is the lowest common denominator of {fmt(a)} and {fmt(b)}?"
    elif code == "S05":
        qtype, fmt_ = "equivalent", "exact fraction"
        a = _proper(rng, 2, 7); k = rng.randint(2, 3 + difficulty); target = a[1] * k
        correct = (a[0] * k, target)
        text = f"Complete the equivalent fraction: {fmt(a)} = ?/{target}. Type the whole fraction, e.g. 5/{target}."
    elif code == "S06":
        qtype = "simplify"
        base = _proper(rng, 3, 9); k = rng.randint(2, 3 + difficulty)
        a = (base[0] * k, base[1] * k); correct = base
        text = f"Simplify {fmt(a)}."
    elif code in ("S07", "S08", "S09"):
        qtype, fmt_ = "compare", "choice"
        if code == "S07":
            d = rng.randint(3, dmax); n1, n2 = rng.sample(range(1, d), 2); a, b = (n1, d), (n2, d)
        elif code == "S08":
            n = rng.randint(1, 3); d1, d2 = rng.sample(range(n + 1, dmax + 2), 2); a, b = (n, d1), (n, d2)
        else:
            while True:
                a, b = _proper(rng, 2, dmax), _proper(rng, 2, dmax)
                if a[1] != b[1]:
                    break
        correct = a if Fr(*a) >= Fr(*b) else b
        text = f"Which is larger: {fmt(a)} or {fmt(b)}? (or are they equal?)"
    elif code in ("S10", "S12"):
        qtype = "add" if code == "S10" else "subtract"
        d = rng.randint(3, dmax)
        n1, n2 = sorted(rng.sample(range(1, d), 2), reverse=True)
        a, b = (n1, d), (n2, d)
    elif code in ("S11", "S13"):
        qtype = "add" if code == "S11" else "subtract"
        while True:
            a, b = _proper(rng, 2, dmax), _proper(rng, 2, dmax)
            if a[1] != b[1] and Fr(*a) != Fr(*b):
                break
        if qtype == "subtract" and Fr(*a) < Fr(*b):
            a, b = b, a
    elif code == "S14":
        qtype = "multiply"; a, b = _proper(rng, 2, dmax), _proper(rng, 2, dmax)
    elif code == "S15":
        qtype, fmt_ = "reciprocal", "exact fraction"
        a = _proper(rng, 2, dmax); correct = (a[1], a[0])
        text = f"What is the reciprocal of {fmt(a)}?"
    elif code == "S16":
        qtype = "divide"; a, b = _proper(rng, 2, dmax), _proper(rng, 2, dmax)
    else:
        raise ValueError(f"No generator for skill {code}")

    if qtype in ("add", "subtract", "multiply", "divide"):
        f = {"add": lambda: Fr(*a) + Fr(*b), "subtract": lambda: Fr(*a) - Fr(*b),
             "multiply": lambda: Fr(*a) * Fr(*b), "divide": lambda: Fr(*a) / Fr(*b)}[qtype]()
        correct = (f.numerator, f.denominator)
        sym = {"add": "+", "subtract": "-", "multiply": "x", "divide": "÷"}[qtype]
        text = f"Work out {fmt(a)} {sym} {fmt(b)}. Give your answer in simplest form."

    return Question(qid=f"GEN-{code}-{rng.randint(1000, 9999)}", skill_name=skill.name, qtype=qtype, a=a, b=b,
                    correct=correct, answer_format=fmt_, text=text, difficulty=difficulty,
                    misconception_names=misc, target_denominator=target, generated=True)



class BKT:
    P_INIT = 0.2    # chance the skill is already known
    P_LEARN = 0.2   # chance of learning it after one practice
    P_SLIP = 0.1    # chance of a careless mistake when the skill is known
    P_GUESS = 0.2   # chance of guessing right when the skill is not known

    @classmethod
    def update(cls, p_known: float, correct: bool, guess: float | None = None) -> float:
        g = cls.P_GUESS if guess is None else guess
        s = cls.P_SLIP
        if correct:
            post = p_known * (1 - s) / (p_known * (1 - s) + (1 - p_known) * g)
        else:
            post = p_known * s / (p_known * s + (1 - p_known) * (1 - g))
        return post + (1 - post) * cls.P_LEARN


# --------------------------------------------------------------------------------------
# Pedagogical module
# --------------------------------------------------------------------------------------
class Tutor:
    POINTS_FIRST_TRY = 10
    POINTS_SECOND_TRY = 5

    def __init__(self, kb: OntologyKB, unlock_all: bool = False):
        self.kb = kb
        self.unlock_all = unlock_all

    # ----- learning path -----
    def is_unlocked(self, learner, skill) -> bool:
        if self.unlock_all:
            return True
        # Closed-world check done in Python: OWL's open-world reasoning cannot conclude
        # that "all prerequisites are mastered", so this rule lives in the app.
        return all(self.kb.is_mastered(learner, p) for p in skill.hasDirectPrerequisite)

    def review_skills(self, learner):
        """Skills pointed to by misconceptions the learner showed (same idea as the
        ontology's property chain hasExhibited o indicatesGapIn -> needsReviewOf)."""
        out = []
        for m in learner.hasExhibited:
            for s in m.indicatesGapIn:
                if s not in out and not self.kb.is_mastered(learner, s):
                    out.append(s)
        return out

    def recommend(self, learner):
        """Return (skill, reason) for what the learner should do next."""
        for s in self.review_skills(learner):
            if self.is_unlocked(learner, s):
                ms = [name_of(m) for m in learner.hasExhibited if s in m.indicatesGapIn]
                return s, f"You showed the misconception '{ms[0]}', which points to a gap in this skill."
        for s in self.kb.skills():
            if not self.kb.is_mastered(learner, s) and self.is_unlocked(learner, s):
                pre = [name_of(p) for p in s.hasDirectPrerequisite]
                why = ("all its prerequisites are mastered (" + ", ".join(pre) + ")") if pre else "it has no prerequisites"
                return s, f"It is the next skill in the learning path and {why}."
        return None, "You have mastered every skill. Well done!"

    # ----- question selection (adaptive difficulty) -----
    @staticmethod
    def target_difficulty(p: float) -> int:
        return 1 if p < 0.4 else 2 if p < 0.75 else 3

    def next_question(self, learner, skill, seen_ids=(), rng=None) -> Question:
        target = self.target_difficulty(self.kb.mastery(learner, skill))
        attempted = {e.name for e in learner.hasAttempted} | set(seen_ids)
        pool = [e for e in self.kb.exercises_for(skill) if e.name not in attempted]
        if pool:
            pool.sort(key=lambda e: (abs(first(e.difficultyLevel, 1) - target), first(e.difficultyLevel, 1)))
            return self.kb.to_question(pool[0])
        return generate_question(self.kb, skill, target, rng)

    # ----- recording an attempt -----
    def record(self, learner, q: Question, diag: Diagnosis, attempt_no: int):
        """Update the student model in the ontology. Returns a list of newly earned badges."""
        kb, o = self.kb, self.kb.o
        skill = kb.get(q.skill_name)
        new_badges = []
        with kb.onto:
            if not q.generated:
                ex = kb.get(q.qid)
                if ex is not None and ex not in learner.hasAttempted:
                    learner.hasAttempted.append(ex)
            if diag.misconception:
                m = kb.get(diag.misconception)
                if m not in learner.hasExhibited:
                    learner.hasExhibited.append(m)
            rec = kb.mastery_record(learner, skill)
            if attempt_no == 1:  # BKT uses the first attempt only
                guess = 1 / 3 if q.answer_format == "choice" else None
                p = BKT.update(float(first(rec.masteryProbability, BKT.P_INIT)), diag.correct, guess)
                rec.masteryProbability = round(p, 4)
                rec.attemptCount = first(rec.attemptCount, 0) + 1
                was_mastered = first(rec.masteryStatus) == "mastered"
                rec.masteryStatus = "mastered" if (p >= MASTERY_THRESHOLD or was_mastered) else "learning"
                if rec.masteryStatus == "mastered" and not was_mastered:
                    if skill not in learner.hasMastered:
                        learner.hasMastered.append(skill)
                    badge = kb.badge_for(skill)  # mirrors SWRL rule 2
                    if badge is not None and badge not in learner.hasEarnedBadge:
                        learner.hasEarnedBadge.append(badge)
                        new_badges.append(badge)
            if diag.correct:
                gain = self.POINTS_FIRST_TRY if attempt_no == 1 else self.POINTS_SECOND_TRY
                learner.points = first(learner.points, 0) + gain
        return new_badges
