"""
FractionPal - an ontology-driven Intelligent Tutoring System for fraction arithmetic.

Run:   streamlit run app.py
Needs: FractionITS.owl in the same folder. Progress is saved to FractionITS_progress.owl.
"""
from __future__ import annotations

import random
from fractions import Fraction as Fr
from pathlib import Path

import pandas as pd
import streamlit as st

from its_engine import (OntologyKB, Tutor, Question, diagnose, worked_solution, first, name_of, text_of, fmt,
                        MASTERY_THRESHOLD)

HERE = Path(__file__).resolve().parent
BASE_OWL = HERE / "FractionITS.owl"
PROGRESS_OWL = HERE / "FractionITS_progress.owl"

st.set_page_config(page_title="FractionPal - Fraction Tutor", layout="wide")


# ======================================================================================
# Shared resources
# ======================================================================================
@st.cache_resource
def load_kb():
    return OntologyKB(BASE_OWL, PROGRESS_OWL)


kb = load_kb()
ss = st.session_state
ss.setdefault("learner_name", None)
ss.setdefault("question", None)
ss.setdefault("attempt", 1)
ss.setdefault("feedback", None)         # dict describing the last feedback to show
ss.setdefault("done", False)            # current question finished?
ss.setdefault("seen", [])
ss.setdefault("skill", None)
ss.setdefault("ee_state", {})
ss.setdefault("unlock_all", False)
ss.setdefault("reasoned", None)


# ======================================================================================
# Visual representations (Representation individuals in the ontology)
# ======================================================================================
COL_A, COL_B, COL_ANS = "#3B82F6", "#F59E0B", "#10B981"


def bar_svg(pair, colour=COL_A, width=300, label=True):
    """Fraction bar / area model. Improper fractions are drawn as several bars."""
    n, d = pair
    n = max(n, 0)
    bars = max(1, -(-n // d))
    h, gap = 34, 8
    total_h = bars * (h + gap) + (18 if label else 0)
    parts = [f'<svg width="{width + 60}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">']
    w = width / d
    for b in range(bars):
        y = b * (h + gap)
        for i in range(d):
            filled = b * d + i < n
            parts.append(f'<rect x="{i * w:.1f}" y="{y}" width="{w:.1f}" height="{h}" '
                         f'fill="{colour if filled else "#FFFFFF"}" stroke="#334155" stroke-width="1.5"/>')
    if label:
        parts.append(f'<text x="0" y="{total_h - 3}" font-size="14" fill="#334155" font-family="sans-serif">{fmt(pair)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def number_line_svg(items, width=420):
    """items: list of (pair, colour). Draws 0..max(1, ceiling)."""
    top = max(1, max(-(-p[0] // p[1]) for p, _ in items))
    x0, x1, y = 20, width - 20, 40
    scale = (x1 - x0) / top
    parts = [f'<svg width="{width}" height="80" xmlns="http://www.w3.org/2000/svg">',
             f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="#334155" stroke-width="2"/>']
    for k in range(top + 1):
        x = x0 + k * scale
        parts.append(f'<line x1="{x}" y1="{y - 8}" x2="{x}" y2="{y + 8}" stroke="#334155" stroke-width="2"/>'
                     f'<text x="{x - 4}" y="{y + 26}" font-size="13" font-family="sans-serif">{k}</text>')
    for i, (p, c) in enumerate(items):
        x = x0 + float(Fr(*p)) * scale
        parts.append(f'<circle cx="{x:.1f}" cy="{y}" r="6" fill="{c}"/>'
                     f'<text x="{x - 10:.1f}" y="{y - 14 - 12 * (i % 2)}" font-size="13" fill="{c}" '
                     f'font-family="sans-serif" font-weight="bold">{fmt(p)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def show_svg(svg):
    st.markdown(f'<div style="margin:4px 0 10px 0">{svg}</div>', unsafe_allow_html=True)


def show_representation(rep_name: str | None, q: Question, with_answer=False):
    """Draw the operands (and optionally the answer) using the representation named in the ontology."""
    items = [(q.a, COL_A)] + ([(q.b, COL_B)] if q.b else [])
    if with_answer and q.answer_format != "whole number":
        items.append((q.correct, COL_ANS))
    items = [(p, c) for p, c in items if p and p[1] > 0 and p[0] >= 0]
    if rep_name == "Rep_NumberLine":
        show_svg(number_line_svg(items))
    elif rep_name in ("Rep_AreaModel", "Rep_FractionBars"):
        for p, c in items:
            if p[1] <= 24:
                show_svg(bar_svg(p, c))


# ======================================================================================
# Sidebar: learner login, status, settings
# ======================================================================================
with st.sidebar:
    st.title("FractionPal")
    st.caption("An ontology-driven tutor for simplifying, comparing, adding, subtracting, multiplying and dividing fractions.")
    name = st.text_input("Your name", value=ss.learner_name or "", placeholder="e.g. Ebuka")
    if st.button("Start / continue", type="primary", width="stretch") and name.strip():
        ss.learner_name = name.strip()
        ss.question, ss.feedback, ss.done, ss.attempt, ss.skill = None, None, False, 1, None
        kb.get_or_create_learner(ss.learner_name)
        kb.save()
        st.rerun()

    learner = kb.get_or_create_learner(ss.learner_name) if ss.learner_name else None
    if learner:
        st.divider()
        c1, c2 = st.columns(2)
        c1.metric("Points", first(learner.points, 0))
        c2.metric("Skills mastered", sum(kb.is_mastered(learner, s) for s in kb.skills()))
        # Asserted badges + badges for mastered skills (same logic as SWRL rule 2 in the ontology)
        badges = list(learner.hasEarnedBadge)
        for sk in kb.skills():
            b = kb.badge_for(sk)
            if b is not None and b not in badges and kb.is_mastered(learner, sk):
                badges.append(b)
        st.markdown("**Badges:** " + (", ".join(f"{first(b.badgeName)}" for b in badges) if badges else "none yet"))
        st.divider()
        st.toggle("Teacher demo: unlock all skills", key="unlock_all",
                  help="Lets a teacher or marker try any skill without completing the prerequisites.")
        if st.button("Reset my progress", width="stretch"):
            kb.reset_learner(learner)
            kb.save()
            ss.question, ss.feedback, ss.done, ss.attempt, ss.skill, ss.seen = None, None, False, 1, None, []
            ss.reasoned = None
            kb.get_or_create_learner(ss.learner_name)
            st.rerun()

tutor = Tutor(kb, unlock_all=ss.unlock_all)

if not learner:
    st.header("Welcome to FractionPal")
    st.write("Type your name in the sidebar and press **Start** to begin. "
             "FractionPal finds your next skill, spots common fraction mistakes and gives you hints that fit them.")
    st.info("Everything the tutor knows (skills, prerequisites, misconceptions, hints, questions and badges) is read from the "
            "ontology file FractionITS.owl, built in Protégé.")
    st.stop()


# ======================================================================================
# Tabs
# ======================================================================================
tab_learn, tab_spot, tab_progress, tab_onto = st.tabs(
    ["Learn", "Spot the mistake", "My progress", "Ontology explorer"])


# --------------------------------------------------------------------------------------
# LEARN
# --------------------------------------------------------------------------------------
def new_question(skill):
    q = tutor.next_question(learner, skill, seen_ids=ss.seen, rng=random.Random())
    ss.question, ss.attempt, ss.feedback, ss.done = q, 1, None, False
    if not q.generated:
        ss.seen.append(q.qid)


with tab_learn:
    rec_skill, rec_reason = tutor.recommend(learner)
    skills = kb.skills()

    def skill_label(s):
        if kb.is_mastered(learner, s):
            icon = "[Mastered]"
        elif tutor.is_unlocked(learner, s):
            icon = "[Unlocked]"
        else:
            icon = "[Locked]"
        star = "  (recommended)" if s == rec_skill else ""
        return f"{icon} {first(s.skillCode)} - {name_of(s)}{star}"

    if ss.skill is None:
        ss.skill = (rec_skill or skills[0]).name
    current = kb.get(ss.skill)

    left, right = st.columns([3, 2], gap="large")
    with right:
        st.subheader("Your learning path")
        if rec_skill is not None:
            st.success(f"**Recommended next:** {name_of(rec_skill)}\n\n*Why?* {rec_reason}")
            if rec_skill != current and st.button("Go to recommended skill"):
                ss.skill = rec_skill.name
                ss.question = None
                st.rerun()
        else:
                        st.success(rec_reason)
        names = [s.name for s in skills]
        chosen = st.selectbox("Choose a skill", names, index=names.index(current.name),
                              format_func=lambda n: skill_label(kb.get(n)))
        if chosen != current.name:
            ss.skill, ss.question = chosen, None
            st.rerun()
        p = kb.mastery(learner, current)
        st.progress(min(p, 1.0), text=f"Mastery of this skill: {p:.0%} (mastered at {MASTERY_THRESHOLD:.0%})")
        with st.expander("Mini lesson", expanded=True):
            st.write(text_of(current))
            pre = list(current.hasDirectPrerequisite)
            if pre:
                st.caption("Builds on: " + ", ".join(name_of(s) for s in pre))

    with left:
        st.subheader(name_of(current))
        locked = not tutor.is_unlocked(learner, current)
        if locked:
            missing = [name_of(s) for s in current.hasDirectPrerequisite if not kb.is_mastered(learner, s)]
            st.warning("This skill is locked. Master these first: " + ", ".join(missing))
            render_question = False
        else:
            render_question = True

        if render_question:
            if ss.question is None or ss.question.skill_name != current.name:
                new_question(current)
            q: Question = ss.question

            st.markdown(f"#### {q.text}")
            if q.qtype == "identify":
                show_svg(bar_svg(q.a, COL_A, label=False))
            st.caption(f"Difficulty {q.difficulty}/3 · " + ("practice question from the ontology" if not q.generated
                                                             else "extra practice question generated for you"))

            with st.expander("Why this question? (explanation)"):
                st.write(f"- You are practising **{name_of(current)}**. Your mastery is {p:.0%}, so the tutor picked "
                         f"difficulty level {tutor.target_difficulty(p)}.")
                ms = [name_of(kb.get(m)) for m in q.misconception_names if kb.get(m) is not None]
                if ms:
                    st.write("- This question can reveal these common mistakes: " + "; ".join(ms) + ".")
                st.write(f"- Mastery is estimated with Bayesian Knowledge Tracing and is saved in the ontology as a "
                         f"MasteryRecord for you.")

            if not ss.done:
                with st.form(key=f"answer-{q.qid}-{ss.attempt}", clear_on_submit=False):
                    if q.answer_format == "choice":
                        ans = st.radio("Your answer", q.choices(), index=None, horizontal=True)
                    else:
                        hint = "a whole number, e.g. 6" if q.answer_format == "whole number" else "a fraction, e.g. 3/4"
                        ans = st.text_input("Your answer", placeholder=f"Type {hint}")
                    submitted = st.form_submit_button("Check answer", type="primary")
                if submitted:
                    try:
                        if ans is None:
                            raise ValueError("Please choose an answer.")
                        d = diagnose(kb, q, ans)
                    except ValueError as err:
                        st.error(str(err))
                    else:
                        badges = tutor.record(learner, q, d, ss.attempt)
                        kb.save()
                        fb = {"correct": d.correct, "misconception": d.misconception, "message": d.message,
                              "attempt": ss.attempt, "answer": ans, "badges": [first(b.badgeName) for b in badges]}
                        if d.correct or ss.attempt >= 2:
                            ss.done = True
                        else:
                            ss.attempt += 1
                        ss.feedback = fb
                        st.rerun()

            fb = ss.feedback
            if fb:
                if fb["correct"]:
                    st.success(("Correct! +10 points" if fb["attempt"] == 1 else "Correct on the second try! +5 points"))
                    for b in fb["badges"]:
                                                st.success(f"New badge: **{b}**")
                else:
                    level = 1 if fb["attempt"] == 1 else 2
                    st.error(f"Your answer **{fb['answer']}** is not right yet.")
                    if fb["misconception"]:
                        m = kb.get(fb["misconception"])
                        hint = kb.hints_for(m)[level]
                        st.markdown(f"**I think I see the mistake:** {name_of(m)}")
                        box = st.info if level == 1 else st.warning
                        box(("**Hint:** " if level == 1 else "**Worked step:** ") + first(hint.hintText))
                        rep = first(hint.usesRepresentation)
                        show_representation(rep.name if rep else None, q, with_answer=(level == 2))
                        if level == 2:
                            gap = first(m.indicatesGapIn)
                            if gap is not None and gap != current:
                                st.caption(f"Tip: this mistake often comes from a gap in **{name_of(gap)}**. "
                                           "It is now recommended in your learning path.")
                    else:
                        if level == 1:
                            st.info(fb["message"] + "  \n" + f"*Remember:* {text_of(current)}")
                        else:
                            st.warning(fb["message"])
                    if level == 2:
                        st.markdown(f"**Correct answer:** {q.correct_choice() if q.answer_format == 'choice' else fmt(q.correct)}")
                        st.markdown(f"**How to get it:** {worked_solution(q)}")
                    elif not ss.done:
                        st.caption("Try again using the hint.")
                if ss.done and st.button("Next question", type="primary"):
                    new_question(current)
                    st.rerun()


# --------------------------------------------------------------------------------------
# SPOT THE MISTAKE (erroneous examples, Burr et al., 2020)
# --------------------------------------------------------------------------------------
with tab_spot:
    st.subheader("Spot the mistake")
    st.write("Each example shows a wrong answer by a made-up student. Pick the mistake they made. "
             "Finding someone else's mistake helps you avoid it yourself.")
    exhibited = set(learner.hasExhibited)
    examples = sorted(kb.erroneous_examples(), key=lambda e: first(e.illustratesMisconception) not in exhibited)
    all_m = kb.all_misconceptions()
    for e in examples:
        m = first(e.illustratesMisconception)
        st_e = ss.ee_state.setdefault(e.name, {})
        if "options" not in st_e:
            others = random.sample([x for x in all_m if x != m], 2)
            opts = [m] + others
            random.shuffle(opts)
            st_e["options"] = [x.name for x in opts]
        with st.container(border=True):
            tag = "  (linked to a mistake you made)" if m in exhibited else ""
            st.markdown(f"**{first(e.exampleText)}**{tag}")
            choice = st.radio("What went wrong?", st_e["options"], index=None, key=f"ee-{e.name}",
                              format_func=lambda n: name_of(kb.get(n)))
            if st.button("Check", key=f"eebtn-{e.name}"):
                st_e["answered"] = choice
                if choice == m.name and not st_e.get("scored"):
                    with kb.onto:
                        learner.points = first(learner.points, 0) + 5
                    kb.save()
                    st_e["scored"] = True
            if st_e.get("answered"):
                if st_e["answered"] == m.name:
                    st.success("Yes! " + first(kb.hints_for(m)[2].hintText))
                else:
                    st.error("Not this one. Look at what happened to the numerators and denominators.")


# --------------------------------------------------------------------------------------
# PROGRESS DASHBOARD
# --------------------------------------------------------------------------------------
with tab_progress:
    st.subheader(f"{ss.learner_name}'s progress")
    rows = []
    for s in kb.skills():
        r = kb.mastery_record(learner, s, create=False)
        rows.append({"Code": first(s.skillCode), "Skill": name_of(s),
                     "Mastery": kb.mastery(learner, s) if r else 0.0,
                     "Status": first(r.masteryStatus) if r else ("unlocked" if tutor.is_unlocked(learner, s) else "locked"),
                     "Attempts": first(r.attemptCount, 0) if r else 0})
    df = pd.DataFrame(rows)
    c1, c2, c3 = st.columns(3)
    c1.metric("Points", first(learner.points, 0))
    c2.metric("Skills mastered", f"{(df.Status == 'mastered').sum()} / {len(df)}")
    c3.metric("Questions answered", int(df.Attempts.sum()))

    st.markdown("**Mastery by skill**")
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={"Mastery": st.column_config.ProgressColumn("Mastery", min_value=0, max_value=1, format="percent")})

    st.markdown("**Learning map** (green = mastered, blue = unlocked, grey = locked; arrows show prerequisites)")
    dot = ["digraph G { rankdir=LR; node [shape=box, style=\"rounded,filled\", fontname=Helvetica, fontsize=10];"]
    for s in kb.skills():
        colour = "#BBF7D0" if kb.is_mastered(learner, s) else "#BFDBFE" if tutor.is_unlocked(learner, s) else "#E5E7EB"
        lab = name_of(s).replace('"', "'")
        dot.append(f'{s.name} [label="{first(s.skillCode)}\\n{lab}", fillcolor="{colour}"];')
        for p in s.hasDirectPrerequisite:
            dot.append(f"{p.name} -> {s.name};")
    dot.append("}")
    st.graphviz_chart("\n".join(dot), width="stretch")

    st.markdown("**Mistakes I have shown**")
    if learner.hasExhibited:
        for m in learner.hasExhibited:
            gap = first(m.indicatesGapIn)
            st.write(f"- {name_of(m)} → review **{name_of(gap)}**" + (f"  ·  *source: {first(m.source)}*" if m.source else ""))
    else:
        st.write("None yet.")


# --------------------------------------------------------------------------------------
# ONTOLOGY EXPLORER (shows the app really reads and reasons over the OWL file)
# --------------------------------------------------------------------------------------
with tab_onto:
    st.subheader("What the tutor knows (from FractionITS.owl)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Classes", len(list(kb.o.classes())))
    c2.metric("Skills", len(kb.skills()))
    c3.metric("Misconceptions", len(kb.all_misconceptions()))
    c4.metric("Exercises", len(list(kb.o.Exercise.instances())))

    st.markdown("**Misconceptions and their two-level hints**")
    mrows = []
    for m in kb.all_misconceptions():
        h = kb.hints_for(m)
        mrows.append({"Misconception": name_of(m),
                      "Type": ", ".join(c.name for c in m.is_a if hasattr(c, "name")),
                      "Wrong answer example": "; ".join(m.wrongAnswerExample),
                      "Level 1 hint": first(h[1].hintText), "Level 2 hint": first(h[2].hintText),
                      "Source": first(m.source, "")})
    st.dataframe(pd.DataFrame(mrows), hide_index=True, width="stretch")

    st.markdown("**Run the OWL reasoner (HermiT)**")
    st.caption("Needs Java installed. HermiT applies the SWRL rules and the property chain in the ontology "
               "to infer which skills you have mastered, which badges you have earned and what you should review.")
    if st.button("Run HermiT reasoner"):
        kb.save()
        try:
            with st.spinner("Reasoning..."):
                kb.run_reasoner()
            ss.reasoned = {
                "types": [c.name for c in learner.is_a if hasattr(c, "name")],
                "mastered": [name_of(s) for s in learner.hasMastered],
                "badges": [first(b.badgeName) for b in learner.hasEarnedBadge],
                "review": [name_of(s) for s in learner.needsReviewOf],
            }
        except Exception as err:  # Java missing or reasoner error
            ss.reasoned = {"error": str(err)}
    if ss.reasoned:
        if "error" in ss.reasoned:
            st.error("The reasoner could not run (is Java installed?).\n\n" + ss.reasoned["error"][:400])
        else:
            st.success("Reasoning finished. Inferred facts about you:")
            st.json(ss.reasoned)
