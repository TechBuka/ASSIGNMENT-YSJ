"""Automated tests for the Fraction ITS engine. Run with:  python -m pytest -q"""
import random
from fractions import Fraction as Fr
from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from its_engine import (OntologyKB, Tutor, BKT, Question, diagnose, generate_question, worked_solution,
                        parse_answer, first, fmt)

OWL = Path(__file__).resolve().parents[1] / "FractionITS.owl"


@pytest.fixture()
def kb():
    return OntologyKB(OWL)  # no progress file: tests never write to disk


@pytest.fixture()
def tutor(kb):
    return Tutor(kb)


def q_from(kb, name):
    return kb.to_question(kb.get(name))


# ---------------- ontology integration ----------------
def test_ontology_loads(kb):
    assert len(kb.skills()) == 16
    assert len(kb.all_misconceptions()) == 14
    assert len(list(kb.o.Exercise.instances())) == 31


def test_every_misconception_has_two_hint_levels(kb):
    for m in kb.all_misconceptions():
        hints = kb.hints_for(m)
        assert set(hints) == {1, 2}, m.name
        assert first(m.bugRuleId), m.name


def test_every_skill_has_exercises(kb):
    for s in kb.skills():
        assert kb.exercises_for(s), s.name


def test_divide_prerequisites_follow_chain(kb):
    names = {s.name for s in kb.all_prereqs(kb.get("S16_Divide"))}
    assert {"S14_Multiply", "S15_Reciprocal", "S06_Simplify", "S05_EquivalentFractions"} <= names


# ---------------- diagnosis (bug rules from the literature) ----------------
@pytest.mark.parametrize("qid, answer, expected", [
    ("Q08", "1/2", None),                         # 1/4 + 1/4 correct
    ("Q08", "2/8", "M01_AddAcross"),              # adds tops and bottoms (Burr et al., 2020 case 1)
    ("Q08", "2/4", "M09_NotSimplified"),          # right value, not simplest
    ("Q10", "2/8", "M02_LargerDenominator"),      # 1/4 + 1/8 -> keeps larger denominator
    ("Q14", "3/2", "M03_SubtractAcross"),         # 4/5 - 1/3
    ("Q13", "2/4", "M04_SmallerDenominatorSubtract"),  # 3/4 - 1/8
    ("Q15", "6/7", "M05_MultiplyKeepDenominator"),     # 2/7 x 3/7
    ("Q17", "2/7", "M06_DivideKeepDenominator"),       # 6/7 ÷ 3/7
    ("Q18", "15/14", "M07_FlipFirstFraction"),         # 2/5 ÷ 3/7
    ("Q19", "8/3", "M08_FlipBoth"),                    # 3/4 ÷ 1/2 -> 4/3 x 2/1
    ("Q01", "3/8", "M10_SimplifyOnlyOnePart"),         # 6/8 -> 3/8
    ("Q20", "3/4", "M14_ShadedOverUnshaded"),          # 3 of 7 shaded
    ("Q27", "2/12", "M10_SimplifyOnlyOnePart"),        # 2/3 = ?/12
])
def test_diagnosis(kb, qid, answer, expected):
    d = diagnose(kb, q_from(kb, qid), answer)
    if expected is None:
        assert d.correct
    else:
        assert not d.correct and d.misconception == expected


@pytest.mark.parametrize("qid, choice, expected", [
    ("Q06", "1/2", None),                               # 2/5 vs 1/2
    ("Q06", "2/5", "M11_CompareNumeratorsOnly"),
    ("Q05", "1/8", "M12_SmallerDenominatorSmaller"),    # 1/3 vs 1/8
    ("Q07", "They are equal", "M13_GapThinking"),       # 4/5 vs 2/3
    ("Q31", "They are equal", None),                    # 2/4 vs 3/6
])
def test_comparison_diagnosis(kb, qid, choice, expected):
    d = diagnose(kb, q_from(kb, qid), choice)
    assert d.correct == (expected is None)
    if expected:
        assert d.misconception == expected


def test_gcf_and_lcd_messages(kb):
    d = diagnose(kb, q_from(kb, "Q23"), "3")      # GCF of 12 and 18 is 6; 3 is a common factor
    assert not d.correct and "GREATEST" in d.message
    d = diagnose(kb, q_from(kb, "Q25"), "24")     # LCD of 4 and 6 is 12
    assert not d.correct and "LOWEST" in d.message


@pytest.mark.parametrize("bad", ["", "abc", "3/0", "1.5"])
def test_unreadable_answers_raise(bad):
    with pytest.raises(ValueError):
        parse_answer(bad)


# ---------------- generator: every generated question is self-consistent ----------------
def test_generated_questions_accept_their_own_answer(kb):
    rng = random.Random(1)
    for skill in kb.skills():
        for diff in (1, 2, 3):
            for _ in range(30):
                q = generate_question(kb, skill, diff, rng)
                ans = q.correct_choice() if q.answer_format == "choice" else fmt(q.correct)
                assert diagnose(kb, q, ans).correct, (skill.name, q.text, ans)
                assert worked_solution(q)


# ---------------- student model ----------------
def test_bkt_rises_with_correct_answers_and_reaches_mastery():
    p = BKT.P_INIT
    history = []
    for _ in range(3):
        p = BKT.update(p, True)
        history.append(p)
    assert history == sorted(history) and p >= 0.95


def test_bkt_drops_after_error():
    assert BKT.update(0.8, False) < 0.8


def test_learning_path_and_badges(kb, tutor):
    ebuka = kb.get_or_create_learner("Test Learner")
    simplify = kb.get("S06_Simplify")
    assert not tutor.is_unlocked(ebuka, simplify)          # needs S05 and S03 first
    for sk in ("S01_PartWhole", "S02_NumeratorDenominator", "S03_FactorsGCF", "S05_EquivalentFractions"):
        rec = kb.mastery_record(ebuka, kb.get(sk)); rec.masteryStatus = "mastered"
    assert tutor.is_unlocked(ebuka, simplify)
    badges = []
    for i in range(4):
        q = tutor.next_question(ebuka, simplify)
        badges += tutor.record(ebuka, q, diagnose(kb, q, fmt(q.correct)), attempt_no=1)
    assert kb.is_mastered(ebuka, simplify)
    assert [b.name for b in badges] == ["Badge_Simplifier"]


def test_misconception_triggers_review_recommendation(kb, tutor):
    ebuka = kb.get_or_create_learner("Review Learner")
    for sk in ("S01_PartWhole", "S02_NumeratorDenominator", "S03_FactorsGCF", "S04_MultiplesLCM"):
        kb.mastery_record(ebuka, kb.get(sk)).masteryStatus = "mastered"
    q = q_from(kb, "Q10")
    d = diagnose(kb, q, "2/8")
    tutor.record(ebuka, q, d, attempt_no=1)
    skill, reason = tutor.recommend(ebuka)
    assert skill.name == "S05_EquivalentFractions" and "misconception" in reason
