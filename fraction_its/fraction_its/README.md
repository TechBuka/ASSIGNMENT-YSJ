# FractionPal – an ontology-driven Intelligent Tutoring System for fractions

FractionPal teaches six fraction skills: **simplifying, comparing, adding, subtracting, multiplying and dividing**.
Everything it knows comes from the ontology `FractionITS.owl` (built in Protégé):
skills and their prerequisites, common misconceptions, two-level hints, practice questions and badges.

## 1. Setup (Windows, macOS or Linux)

1. Install **Python 3.10 or newer** from python.org (tick "Add Python to PATH" on Windows).
2. Open a terminal (Command Prompt) in this folder and run:

   ```
   pip install -r requirements.txt
   ```
3. Optional: install **Java** (e.g. Eclipse Temurin JDK 17). You only need it for the
   "Run HermiT reasoner" button in the *Ontology explorer* tab. The tutor works without it.

## 2. Run the tutor

```
streamlit run app.py
```

Your browser opens at http://localhost:8501. Type a name and press **Start**.
Progress is saved in `FractionITS_progress.owl` (a copy of the ontology with your learner data added).
Delete that file to start fresh. The original `FractionITS.owl` is never changed.

Tip for a demo: switch on **"Teacher demo: unlock all skills"** in the sidebar to jump to any skill.
Typing the name **Ebuka** loads the demo learner stored in the ontology.

## 3. Run the tests

```
python -m pytest -q
```

32 automated tests check that the ontology loads, every misconception has two hints, each misconception
from the literature is diagnosed correctly, generated questions are correct, and mastery, badges and
the learning path work.

## 4. Files

| File | What it does |
|---|---|
| `FractionITS.owl` | The ontology (open it in Protégé). |
| `its_engine.py` | The tutor's logic: reads the ontology, diagnoses mistakes, tracks mastery, picks questions. |
| `app.py` | The user interface (Streamlit). |
| `tests/test_engine.py` | Automated tests. |
| `tools/build_ontology.py` | Python script that generated the OWL file (for reference). |

## 5. How the app uses the ontology

| ITS part | In the ontology | In the app |
|---|---|---|
| Domain model | `Skill` individuals with `hasDirectPrerequisite`, `Exercise`, `Fraction`, `Misconception` (with `bugRuleId`) | Builds the learning path, loads questions, diagnoses wrong answers |
| Student model | `Learner`, `MasteryRecord` (`masteryProbability`, `masteryStatus`), `hasExhibited`, `hasAttempted` | Written back to the ontology after every answer |
| Tutor model | `ConflictHint` (level 1), `WorkedStepHint` (level 2), `Representation`, `ErroneousExample`, `Badge` | Shows the right hint and picture for the mistake, "Spot the mistake" tab, badges |
| Reasoning | Property chain `hasExhibited o indicatesGapIn → needsReviewOf`, 3 SWRL rules, defined classes | Same logic mirrored in Python (closed world); HermiT button shows the OWL inferences |

## 6. Innovative features

1. **Misconception diagnosis**: each wrong answer is checked against the "buggy" procedures in the ontology
   (e.g. adding tops and bottoms, flipping the wrong fraction), based on Burr et al. (2020; 2026) and Lee (2026).
2. **Two-level feedback**: first a hint that makes the learner notice the contradiction, then a worked step and
   full solution (Kusuma, 2026).
3. **Adaptive learning path**: skills unlock when prerequisites are mastered; a misconception sends the learner back
   to the skill it points to; question difficulty follows the learner's mastery.
4. **Bayesian Knowledge Tracing** to estimate mastery (mastered at 95%).
5. **Explainable choices**: "Why this question?" and "Why this skill?" explain every decision.
6. **Spot the mistake**: erroneous examples by made-up students (Burr et al., 2020).
7. **Gamification and dashboard**: points, badges, mastery table and a learning map (Dermeval et al., 2019).
8. **Visual representations**: fraction bars and number lines drawn from the hint's `usesRepresentation`.

## 7. Known limitations

- OWL uses the open-world assumption, so "all prerequisites are mastered" is checked in Python, not by the reasoner.
- Mixed numbers and negative fractions are out of scope.
- BKT parameters are fixed defaults, not fitted to real learner data.
- Single-user app: progress for every learner is saved in one local file.
