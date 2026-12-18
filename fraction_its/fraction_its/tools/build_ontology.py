"""Build the Fraction Arithmetic ITS ontology (OWL, RDF/XML) for Protégé."""
import sys
from owlready2 import (get_ontology, Thing, ObjectProperty, DataProperty, AnnotationProperty,
                       FunctionalProperty, TransitiveProperty, AllDisjoint, Imp, ConstrainedDatatype,
                       comment, label, locstr)

IRI = "http://www.semanticweb.org/fraction-its/ontology"
onto = get_ontology(IRI + "#")

def doc(entity, lab, com=None, src=None):
    entity.label = [locstr(lab, lang="en")]
    if com:
        entity.comment = [locstr(com, lang="en")]
    if src:
        entity.source = [src]

with onto:
  
    class source(AnnotationProperty): pass
    class example(AnnotationProperty): pass
    class competencyQuestion(AnnotationProperty): pass
    doc(source, "source", "Academic source that justifies this entity (knowledge acquisition trace).")
    doc(example, "example", "A worked example of the entity.")
    doc(competencyQuestion, "competency question", "A question the ontology must be able to answer.")


    class DomainModel(Thing): pass
    class StudentModel(Thing): pass
    class TutorModel(Thing): pass
    doc(DomainModel, "Domain Model", "Knowledge about fractions: concepts, skills, fractions, misconceptions and exercises.",
        "Chang et al. (2020) five-component ITS architecture")
    doc(StudentModel, "Student Model", "Knowledge about the learner: mastery, errors and progress.",
        "Chang et al. (2020)")
    doc(TutorModel, "Tutor Model", "Pedagogical knowledge: hints, feedback, representations and rewards.",
        "Chang et al. (2020)")

    # ---------------- Domain model ----------------
    class Fraction(DomainModel): pass
    class ProperFraction(Fraction): pass
    class ImproperFraction(Fraction): pass
    class UnitFraction(Fraction): pass
    doc(Fraction, "Fraction", "A number written as numerator/denominator, both positive whole numbers.")
    doc(ProperFraction, "Proper Fraction", "Numerator is smaller than the denominator (value less than 1).")
    doc(ImproperFraction, "Improper Fraction", "Numerator is equal to or larger than the denominator (value 1 or more).")
    doc(UnitFraction, "Unit Fraction", "A fraction with numerator 1. Defined class: inferred by the reasoner.")
    AllDisjoint([ProperFraction, ImproperFraction])

    class Skill(DomainModel): pass
    class FoundationSkill(Skill): pass
    class SimplifyingSkill(Skill): pass
    class ComparingSkill(Skill): pass
    class OperationSkill(Skill): pass
    class AdditionSkill(OperationSkill): pass
    class SubtractionSkill(OperationSkill): pass
    class MultiplicationSkill(OperationSkill): pass
    class DivisionSkill(OperationSkill): pass
    doc(Skill, "Skill", "A learning objective (knowledge component) the learner must master.")
    doc(FoundationSkill, "Foundation Skill", "Basic fraction knowledge needed before the six target operations.")
    doc(SimplifyingSkill, "Simplifying Skill", "Writing a fraction in its simplest form.")
    doc(ComparingSkill, "Comparing Skill", "Deciding which of two fractions is larger.")
    doc(OperationSkill, "Operation Skill", "Calculating with two fractions.")
    doc(AdditionSkill, "Addition Skill", "Adding fractions.")
    doc(SubtractionSkill, "Subtraction Skill", "Subtracting fractions.")
    doc(MultiplicationSkill, "Multiplication Skill", "Multiplying fractions.")
    doc(DivisionSkill, "Division Skill", "Dividing fractions.")
    AllDisjoint([FoundationSkill, SimplifyingSkill, ComparingSkill, OperationSkill])
    AllDisjoint([AdditionSkill, SubtractionSkill, MultiplicationSkill, DivisionSkill])

    class Misconception(DomainModel): pass
    class WholeNumberBias(Misconception): pass
    class StrategyError(Misconception): pass
    class PartWholeMisconception(Misconception): pass
    class MagnitudeMisconception(Misconception): pass
    doc(Misconception, "Misconception", "A known wrong idea or buggy procedure that produces a predictable wrong answer.",
        "Burr et al. (2020); Burr et al. (2026); Lee (2026); Sari et al. (2024)")
    doc(WholeNumberBias, "Whole Number Bias",
        "Treating the numerator and denominator as two separate whole numbers.",
        "Burr et al. (2020; 2026); Alonso-Diaz (2021) numerator bias")
    doc(StrategyError, "Strategy Error",
        "Using the procedure of one operation for another, or skipping a step (gap in prior knowledge).",
        "Burr et al. (2020), citing Braithwaite et al. (2017)")
    doc(PartWholeMisconception, "Part-Whole Misconception", "Wrong idea about what the parts of a fraction mean.",
        "Burr et al. (2026)")
    doc(MagnitudeMisconception, "Magnitude Misconception", "Wrong idea about the size of a fraction.",
        "Burr et al. (2026); Newcombe et al. (2023)")

    class Exercise(DomainModel): pass
    class AdvancedExercise(Exercise): pass
    doc(Exercise, "Exercise", "A practice question that targets one skill.")
    doc(AdvancedExercise, "Advanced Exercise", "Defined class: any exercise with difficulty level 3 or higher.")

    class Operation(DomainModel): pass
    doc(Operation, "Operation", "One of the arithmetic operations: +, -, x, /, compare, simplify.")

    # ---------------- Student model ----------------
    class Learner(StudentModel): pass
    class MasteryRecord(StudentModel): pass
    class StrugglingLearner(Learner): pass
    class WholeNumberBiasLearner(Learner): pass
    doc(Learner, "Learner", "A student using the tutor.")
    doc(MasteryRecord, "Mastery Record",
        "Links one learner to one skill with a mastery probability (Bayesian Knowledge Tracing style).",
        "Nedombeloni (2024); Shimada (2025) Bayesian Knowledge Tracing")
    doc(StrugglingLearner, "Struggling Learner", "Defined class: a learner who has shown at least one misconception.")
    doc(WholeNumberBiasLearner, "Whole Number Bias Learner",
        "Defined class: a learner who has shown a whole number bias misconception.")

 
    class Hint(TutorModel): pass
    class ConflictHint(Hint): pass
    class WorkedStepHint(Hint): pass
    class ErroneousExample(TutorModel): pass
    class Representation(TutorModel): pass
    class Badge(TutorModel): pass
    doc(Hint, "Hint", "Help text shown to the learner.")
    doc(ConflictHint, "Level 1 - Cognitive Conflict Hint",
        "First feedback after a wrong answer: makes the learner see the contradiction without giving the answer.",
        "Kusuma (2026) two-level feedback; Burr et al. (2020)")
    doc(WorkedStepHint, "Level 2 - Worked Step Hint",
        "Second feedback after a repeated wrong answer: shows the correct step.", "Kusuma (2026)")
    doc(ErroneousExample, "Erroneous Example",
        "A wrong solution by a fictional student that the learner must find and fix.", "Burr et al. (2020)")
    doc(Representation, "Representation", "A visual or symbolic way to show a fraction.",
        "Lee (2026); Parungao (2021); Hakim (2019) virtual manipulatives")
    doc(Badge, "Badge", "Gamification reward earned by mastering a skill.",
        "Dermeval et al. (2019) GaTO gamification ontology")
    AllDisjoint([ConflictHint, WorkedStepHint])

    AllDisjoint([DomainModel, StudentModel, TutorModel])
    AllDisjoint([Fraction, Skill, Misconception, Exercise, Operation])
    AllDisjoint([Hint, ErroneousExample, Representation, Badge])
    AllDisjoint([Learner, MasteryRecord])

   
    class hasPrerequisite(Skill >> Skill, TransitiveProperty): pass
    class hasDirectPrerequisite(hasPrerequisite): pass
    class isPrerequisiteOf(ObjectProperty): inverse_property = hasDirectPrerequisite
    class usesOperation(Skill >> Operation): pass
    class practisesSkill(Exercise >> Skill, FunctionalProperty): pass
    class hasFirstOperand(Exercise >> Fraction, FunctionalProperty): pass
    class hasSecondOperand(Exercise >> Fraction, FunctionalProperty): pass
    class hasCorrectAnswer(Exercise >> Fraction, FunctionalProperty): pass
    class canRevealMisconception(Exercise >> Misconception): pass
    class occursInSkill(Misconception >> Skill): pass
    class indicatesGapIn(Misconception >> Skill): pass
    class addressedByHint(Misconception >> Hint): pass
    class hintForSkill(Hint >> Skill): pass
    class usesRepresentation(Hint >> Representation): pass
    class illustratesMisconception(ErroneousExample >> Misconception, FunctionalProperty): pass
    class awardedForSkill(Badge >> Skill, FunctionalProperty): pass
    class isEquivalentTo(Fraction >> Fraction): pass  # symmetric/transitive declared below
    class hasSimplestForm(Fraction >> Fraction, FunctionalProperty): pass

    class hasMasteryRecord(Learner >> MasteryRecord): pass
    class forSkill(MasteryRecord >> Skill, FunctionalProperty): pass
    class hasMastered(Learner >> Skill): pass
    class hasExhibited(Learner >> Misconception): pass
    class hasAttempted(Learner >> Exercise): pass
    class needsReviewOf(Learner >> Skill): pass
    class hasEarnedBadge(Learner >> Badge): pass

    from owlready2 import SymmetricProperty
    isEquivalentTo.is_a.extend([SymmetricProperty, TransitiveProperty])
    # Property chain: a learner who shows a misconception needs to review the skill it points to
    from owlready2 import PropertyChain
    needsReviewOf.property_chain.append(PropertyChain([hasExhibited, indicatesGapIn]))

    for p, l, c in [
        (hasPrerequisite, "has prerequisite", "Transitive: all skills that must come before this skill."),
        (hasDirectPrerequisite, "has direct prerequisite", "The skill(s) taught immediately before this skill."),
        (isPrerequisiteOf, "is prerequisite of", "Inverse of has direct prerequisite."),
        (usesOperation, "uses operation", None),
        (practisesSkill, "practises skill", None),
        (hasFirstOperand, "has first operand", None),
        (hasSecondOperand, "has second operand", None),
        (hasCorrectAnswer, "has correct answer", "Correct answer in simplest form."),
        (canRevealMisconception, "can reveal misconception", "This exercise is designed so that this misconception gives a predictable wrong answer."),
        (occursInSkill, "occurs in skill", None),
        (indicatesGapIn, "indicates gap in", "The earlier skill the learner should review if they show this misconception."),
        (addressedByHint, "addressed by hint", None),
        (hintForSkill, "hint for skill", None),
        (usesRepresentation, "uses representation", None),
        (illustratesMisconception, "illustrates misconception", None),
        (awardedForSkill, "awarded for skill", None),
        (isEquivalentTo, "is equivalent to", "Symmetric and transitive: fractions with the same value."),
        (hasSimplestForm, "has simplest form", None),
        (hasMasteryRecord, "has mastery record", None),
        (forSkill, "for skill", None),
        (hasMastered, "has mastered", "Inferred by SWRL rule from mastery records."),
        (hasExhibited, "has exhibited", "The learner made an error matching this misconception."),
        (hasAttempted, "has attempted", None),
        (needsReviewOf, "needs review of", "Inferred by property chain: hasExhibited o indicatesGapIn."),
        (hasEarnedBadge, "has earned badge", "Inferred by SWRL rule."),
    ]:
        doc(p, l, c)

    # ================= DATA PROPERTIES =================
    class numeratorValue(Fraction >> int, FunctionalProperty): pass
    class denominatorValue(Fraction >> int, FunctionalProperty): pass
    class skillCode(Skill >> str, FunctionalProperty): pass
    class teachingOrder(Skill >> int, FunctionalProperty): pass
    class difficultyLevel(Exercise >> int, FunctionalProperty): pass
    class questionText(Exercise >> str, FunctionalProperty): pass
    class bugRuleId(Misconception >> str, FunctionalProperty): pass
    class wrongAnswerExample(Misconception >> str): pass
    class hintText(Hint >> str, FunctionalProperty): pass
    class hintLevel(Hint >> int, FunctionalProperty): pass
    class exampleText(ErroneousExample >> str, FunctionalProperty): pass
    class badgeName(Badge >> str, FunctionalProperty): pass
    class learnerName(Learner >> str, FunctionalProperty): pass
    class masteryProbability(MasteryRecord >> float, FunctionalProperty): pass
    class masteryStatus(MasteryRecord >> str, FunctionalProperty): pass
    class attemptCount(MasteryRecord >> int, FunctionalProperty): pass
    class points(Learner >> int, FunctionalProperty): pass
    class questionType(Exercise >> str, FunctionalProperty): pass
    class answerFormat(Exercise >> str, FunctionalProperty): pass
    class targetDenominator(Exercise >> int, FunctionalProperty): pass
    doc(targetDenominator, "target denominator", "For equivalent-fraction questions: the denominator the answer must have.")
    doc(questionType, "question type",
        "identify, gcf, lcd, equivalent, reciprocal, simplify, compare, add, subtract, multiply or divide. Tells the app how to show and mark the question.")
    doc(answerFormat, "answer format",
        "'simplest fraction' (must be fully simplified), 'exact fraction' (must match exactly), 'whole number' or 'choice'.")
    for p, l, c in [
        (numeratorValue, "numerator value", "Top number of the fraction."),
        (denominatorValue, "denominator value", "Bottom number of the fraction (never 0)."),
        (skillCode, "skill code", None), (teachingOrder, "teaching order", "Default position in the learning path."),
        (difficultyLevel, "difficulty level", "1 = easy, 2 = medium, 3 = hard."),
        (questionText, "question text", None),
        (bugRuleId, "bug rule id", "Name of the Python function that reproduces this buggy procedure, used to diagnose wrong answers."),
        (wrongAnswerExample, "wrong answer example", None),
        (hintText, "hint text", None), (hintLevel, "hint level", "1 = cognitive conflict, 2 = worked step."),
        (exampleText, "example text", None), (badgeName, "badge name", None),
        (learnerName, "learner name", None),
        (masteryProbability, "mastery probability", "Probability (0-1) that the skill is known, updated by Bayesian Knowledge Tracing in the app."),
        (masteryStatus, "mastery status", "'not started', 'learning' or 'mastered' (mastered when probability >= 0.95)."),
        (attemptCount, "attempt count", None), (points, "points", "Gamification points."),
    ]:
        doc(p, l, c)

    # ================= RESTRICTIONS AND DEFINED CLASSES =================
    Fraction.is_a.append(numeratorValue.exactly(1, int))
    Fraction.is_a.append(denominatorValue.exactly(1, int))
    UnitFraction.equivalent_to.append(Fraction & numeratorValue.value(1))
    Exercise.is_a.append(practisesSkill.exactly(1, Skill))
    Exercise.is_a.append(hasCorrectAnswer.some(Fraction))
    AdvancedExercise.equivalent_to.append(Exercise & difficultyLevel.some(ConstrainedDatatype(int, min_inclusive=3)))
    Misconception.is_a.append(occursInSkill.some(Skill))
    Misconception.is_a.append(addressedByHint.some(ConflictHint))
    Misconception.is_a.append(addressedByHint.some(WorkedStepHint))
    MasteryRecord.is_a.append(forSkill.exactly(1, Skill))
    StrugglingLearner.equivalent_to.append(Learner & hasExhibited.some(Misconception))
    WholeNumberBiasLearner.equivalent_to.append(Learner & hasExhibited.some(WholeNumberBias))
    AdditionSkill.is_a.append(usesOperation.some(Operation))
    Badge.is_a.append(awardedForSkill.exactly(1, Skill))


with onto:
    ops = {}
    for name, sym in [("Addition", "+"), ("Subtraction", "-"), ("Multiplication", "x"), ("Division", "÷"),
                      ("Comparison", "<, =, >"), ("Simplification", "simplify")]:
        o = Operation("Op_" + name); doc(o, f"{name} ({sym})"); ops[name] = o

    # ---- Skills (learning path) ----
    S = {}
    skills = [
        # code, cls, label, description, operations, direct prerequisites
        ("S01_PartWhole", FoundationSkill, "Understand a fraction as equal parts of a whole",
         "Know that a fraction shows equal parts of one whole.", [], []),
        ("S02_NumeratorDenominator", FoundationSkill, "Identify numerator and denominator",
         "Know that the denominator is how many equal parts the whole has and the numerator is how many are taken.", [], ["S01_PartWhole"]),
        ("S03_FactorsGCF", FoundationSkill, "Find factors and the greatest common factor (GCF)",
         "Find the largest number that divides both numerator and denominator.", [], []),
        ("S04_MultiplesLCM", FoundationSkill, "Find multiples and the lowest common multiple (LCM)",
         "Find the smallest number that both denominators divide into.", [], []),
        ("S05_EquivalentFractions", FoundationSkill, "Recognise and make equivalent fractions",
         "Multiply or divide the numerator AND denominator by the same number.", [], ["S02_NumeratorDenominator"]),
        ("S06_Simplify", SimplifyingSkill, "Simplify a fraction to its simplest form",
         "Divide numerator and denominator by their GCF.", ["Simplification"], ["S05_EquivalentFractions", "S03_FactorsGCF"]),
        ("S07_CompareSameDenominator", ComparingSkill, "Compare fractions with the same denominator",
         "Same-sized parts: the larger numerator is the larger fraction.", ["Comparison"], ["S02_NumeratorDenominator"]),
        ("S08_CompareSameNumerator", ComparingSkill, "Compare fractions with the same numerator",
         "Same number of parts: the smaller denominator means bigger parts, so the larger fraction.", ["Comparison"], ["S02_NumeratorDenominator"]),
        ("S09_CompareUnlike", ComparingSkill, "Compare fractions with different denominators",
         "Rewrite both fractions with a common denominator, then compare numerators.", ["Comparison"],
         ["S07_CompareSameDenominator", "S05_EquivalentFractions", "S04_MultiplesLCM"]),
        ("S10_AddSameDenominator", AdditionSkill, "Add fractions with the same denominator",
         "Add the numerators; keep the denominator; simplify.", ["Addition"], ["S06_Simplify"]),
        ("S11_AddDifferentDenominators", AdditionSkill, "Add fractions with different denominators",
         "Find a common denominator (LCM), rewrite, add numerators, simplify.", ["Addition"],
         ["S10_AddSameDenominator", "S05_EquivalentFractions", "S04_MultiplesLCM"]),
        ("S12_SubtractSameDenominator", SubtractionSkill, "Subtract fractions with the same denominator",
         "Subtract the numerators; keep the denominator; simplify.", ["Subtraction"], ["S06_Simplify"]),
        ("S13_SubtractDifferentDenominators", SubtractionSkill, "Subtract fractions with different denominators",
         "Find a common denominator (LCM), rewrite, subtract numerators, simplify.", ["Subtraction"],
         ["S12_SubtractSameDenominator", "S05_EquivalentFractions", "S04_MultiplesLCM"]),
        ("S14_Multiply", MultiplicationSkill, "Multiply fractions",
         "Multiply numerators together and denominators together; simplify. No common denominator needed.", ["Multiplication"],
         ["S06_Simplify"]),
        ("S15_Reciprocal", FoundationSkill, "Find the reciprocal of a fraction",
         "Swap the numerator and denominator.", [], ["S02_NumeratorDenominator"]),
        ("S16_Divide", DivisionSkill, "Divide fractions",
         "Keep the first fraction, change ÷ to x, flip the SECOND fraction, then multiply and simplify.", ["Division"],
         ["S14_Multiply", "S15_Reciprocal"]),
    ]
    for i, (code, cls, lab, com, opnames, pre) in enumerate(skills, 1):
        s = cls(code); doc(s, lab, com)
        s.skillCode = code.split("_")[0]; s.teachingOrder = i
        s.usesOperation = [ops[o] for o in opnames]
        S[code] = s
    for code, cls, lab, com, opnames, pre in skills:
        S[code].hasDirectPrerequisite = [S[p] for p in pre]
    S["S06_Simplify"].source = ["Kusuma (2026)"]
    S["S16_Divide"].source = ["Nizar (2017) learning trajectory for division of fractions"]
    S["S09_CompareUnlike"].source = ["Newcombe et al. (2023); Burr et al. (2026)"]

    # ---- Fractions ----
    from math import gcd
    F = {}
    def frac(n, d):
        key = f"{n}/{d}"
        if key in F: return F[key]
        f = Fraction(f"F_{n}_{d}")
        f.numeratorValue = n; f.denominatorValue = d
        f.label = [locstr(key, lang="en")]
        if n < d: f.is_a.append(ProperFraction)
        else: f.is_a.append(ImproperFraction)
        F[key] = f
        g = gcd(n, d)
        if g > 1:
            f.hasSimplestForm = frac(n // g, d // g)
            f.isEquivalentTo = [f.hasSimplestForm]
        else:
            f.hasSimplestForm = f
        return f

 
    R = {}
    for code, lab, com in [
        ("Rep_AreaModel", "Area model (shaded rectangle or circle)", "Shows a fraction as shaded equal parts of a shape."),
        ("Rep_NumberLine", "Number line", "Shows a fraction as a point between 0 and 1 (supports magnitude thinking)."),
        ("Rep_FractionBars", "Fraction bars / strips", "Equal-length bars split into parts, good for comparing and equivalence."),
        ("Rep_Symbolic", "Symbolic (written) form", "Numerator over denominator, e.g. 3/4."),
    ]:
        r = Representation(code); doc(r, lab, com); R[code] = r


    M = {}
    misconceptions = [
        # id, class(es), label, description, bug rule, wrong example, skills where it occurs, gap skill, L1 hint, L2 hint, rep, source
        ("M01_AddAcross", [WholeNumberBias], "Adds numerators and adds denominators",
         "Treats top and bottom as separate whole numbers when adding.", "add_tops_add_bottoms",
         ["1/4 + 1/4 = 2/8", "2/5 + 1/2 = 3/7"], ["S10_AddSameDenominator", "S11_AddDifferentDenominators"],
         "S02_NumeratorDenominator",
         "Is 2/8 bigger or smaller than 1/4? Adding two quarters should give MORE than one quarter, not the same.",
         "The denominator names the size of the parts and does not change when you add. 1/4 + 1/4 = (1+1)/4 = 2/4 = 1/2.",
         "Rep_AreaModel", "Burr et al. (2020) Table 1 case 1; Lee (2026)"),
        ("M02_LargerDenominator", [StrategyError], "Adds numerators and keeps the larger denominator",
         "Does not make a common denominator; just picks the bigger one.", "add_tops_keep_larger_bottom",
         ["1/4 + 1/8 = 2/8"], ["S11_AddDifferentDenominators"], "S05_EquivalentFractions",
         "Quarters and eighths are different-sized parts. Can you add 1 quarter and 1 eighth and call them 2 eighths?",
         "Make the parts the same size first: 1/4 = 2/8, so 2/8 + 1/8 = 3/8.",
         "Rep_FractionBars", "Burr et al. (2020) Table 1 case 2; Braithwaite et al. (2017)"),
        ("M03_SubtractAcross", [WholeNumberBias], "Subtracts numerators and subtracts denominators",
         "Treats top and bottom as separate whole numbers when subtracting.", "sub_tops_sub_bottoms",
         ["4/5 - 1/3 = 3/2"], ["S12_SubtractSameDenominator", "S13_SubtractDifferentDenominators"],
         "S02_NumeratorDenominator",
         "Your answer 3/2 is bigger than 4/5. Can taking something away make the number bigger?",
         "Use a common denominator: 4/5 = 12/15 and 1/3 = 5/15, so 12/15 - 5/15 = 7/15.",
         "Rep_NumberLine", "Burr et al. (2020) Table 1 case 3"),
        ("M04_SmallerDenominatorSubtract", [StrategyError], "Subtracts numerators and keeps the smaller denominator",
         "Picks one of the denominators instead of finding a common one.", "sub_tops_keep_smaller_bottom",
         ["3/4 - 1/8 = 2/4"], ["S13_SubtractDifferentDenominators"], "S05_EquivalentFractions",
         "Quarters and eighths are different-sized parts. Are you taking away a quarter or an eighth?",
         "Rewrite with the same denominator: 3/4 = 6/8, so 6/8 - 1/8 = 5/8.",
         "Rep_FractionBars", "Burr et al. (2026)"),
        ("M05_MultiplyKeepDenominator", [StrategyError], "Multiplies numerators but keeps the denominator",
         "Uses the addition rule (keep the denominator) for multiplication.", "mul_tops_keep_bottom",
         ["2/7 x 3/7 = 6/7"], ["S14_Multiply"], "S14_Multiply",
         "Multiplying by a fraction smaller than 1 makes a number smaller. Is 6/7 smaller than 2/7?",
         "For multiplication, multiply tops AND bottoms: 2/7 x 3/7 = (2x3)/(7x7) = 6/49.",
         "Rep_AreaModel", "Burr et al. (2020) Table 1 case 4"),
        ("M06_DivideKeepDenominator", [StrategyError], "Divides numerators but keeps the denominator",
         "Uses the addition rule (keep the denominator) for division.", "div_tops_keep_bottom",
         ["6/7 ÷ 3/7 = 2/7"], ["S16_Divide"], "S15_Reciprocal",
         "How many 3/7s fit into 6/7? Is the answer really less than 1?",
         "Keep, change, flip: 6/7 ÷ 3/7 = 6/7 x 7/3 = 42/21 = 2.",
         "Rep_FractionBars", "Burr et al. (2020) Table 1 case 5"),
        ("M07_FlipFirstFraction", [StrategyError], "Flips the first fraction instead of the second when dividing",
         "Applies the reciprocal to the wrong fraction.", "div_flip_first",
         ["2/5 ÷ 3/7 = 5/2 x 3/7 = 15/14"], ["S16_Divide"], "S15_Reciprocal",
         "Which fraction are you dividing BY? Only that one gets turned upside down.",
         "Keep the first fraction, change ÷ to x, flip the second: 2/5 x 7/3 = 14/15.",
         "Rep_Symbolic", "Burr et al. (2020) Table 1 case 6; Braithwaite et al. (2017)"),
        ("M08_FlipBoth", [StrategyError], "Flips both fractions when dividing",
         "Over-applies the reciprocal step.", "div_flip_both",
         ["2/3 ÷ 4/5 = 3/2 x 5/4 = 15/8"], ["S16_Divide"], "S15_Reciprocal",
         "Only the divisor (the second fraction) is flipped. What happens if the first one stays as it is?",
         "2/3 ÷ 4/5 = 2/3 x 5/4 = 10/12 = 5/6.",
         "Rep_Symbolic", "Nizar (2017); Kusuma (2026)"),
        ("M09_NotSimplified", [StrategyError], "Leaves the answer not in simplest form",
         "Stops before dividing by the greatest common factor.", "not_simplified",
         ["2/4 left as the final answer", "6/8 left as the final answer"],
         ["S06_Simplify", "S10_AddSameDenominator", "S11_AddDifferentDenominators", "S12_SubtractSameDenominator",
          "S13_SubtractDifferentDenominators", "S14_Multiply", "S16_Divide"], "S03_FactorsGCF",
         "Your answer is correct in value, but can the top and bottom still both be divided by the same number?",
         "Divide top and bottom by their greatest common factor. For 6/8 the GCF is 2, so 6/8 = 3/4.",
         "Rep_FractionBars", "Kusuma (2026) buggy rules for simplification"),
        ("M10_SimplifyOnlyOnePart", [WholeNumberBias], "Divides only the numerator or only the denominator",
         "Changes one part of the fraction, which changes its value.", "simplify_one_part",
         ["6/8 = 3/8", "6/8 = 6/4"], ["S05_EquivalentFractions", "S06_Simplify"], "S05_EquivalentFractions",
         "Is 3/8 the same amount as 6/8? Shade both and check.",
         "To keep the same value, divide the numerator AND the denominator by the same number: 6/8 = 3/4.",
         "Rep_AreaModel", "Lee (2026); Sari et al. (2024)"),
        ("M11_CompareNumeratorsOnly", [WholeNumberBias, MagnitudeMisconception],
         "Thinks the fraction with bigger numbers is bigger",
         "Compares tops (or bottoms) as whole numbers.", "compare_bigger_numbers",
         ["2/5 > 1/2 because 2 > 1 and 5 > 2", "3/15 > 2/10"],
         ["S08_CompareSameNumerator", "S09_CompareUnlike"], "S09_CompareUnlike",
         "Place both fractions on a number line. Which is closer to 1?",
         "Make a common denominator: 2/5 = 4/10 and 1/2 = 5/10, so 1/2 is larger.",
         "Rep_NumberLine", "Lee (2026); Burr et al. (2026); Alonso-Diaz (2021)"),
        ("M12_SmallerDenominatorSmaller", [WholeNumberBias, MagnitudeMisconception],
         "Thinks a bigger denominator means a bigger fraction",
         "Forgets that more parts means each part is smaller.", "compare_bigger_denominator",
         ["1/8 > 1/3"], ["S08_CompareSameNumerator"], "S02_NumeratorDenominator",
         "Would you rather share a pizza with 3 people or with 8 people? Which slice is bigger?",
         "With the same numerator, the smaller denominator means bigger parts, so 1/3 > 1/8.",
         "Rep_AreaModel", "Burr et al. (2026); Yildizhan and Ertekin (2022)"),
        ("M13_GapThinking", [MagnitudeMisconception], "Gap thinking",
         "Believes the smaller the gap between numerator and denominator, the bigger the fraction.", "compare_gap",
         ["4/5 = 2/3 because both have a gap of 1", "5/8 > 3/4 is judged by gaps"],
         ["S09_CompareUnlike"], "S05_EquivalentFractions",
         "Both have a gap of 1, but are fifths and thirds the same size? Check on the number line.",
         "Compare with a common denominator: 4/5 = 12/15 and 2/3 = 10/15, so 4/5 is larger.",
         "Rep_NumberLine", "Burr et al. (2026), citing González-Forte et al. (2020)"),
        ("M14_ShadedOverUnshaded", [PartWholeMisconception], "Writes shaded parts over unshaded parts",
         "Uses the unshaded parts as the denominator instead of the total parts.", "part_part",
         ["3 of 7 parts shaded written as 3/4"], ["S01_PartWhole", "S02_NumeratorDenominator"], "S01_PartWhole",
         "How many equal parts is the whole shape cut into altogether?",
         "The denominator is the TOTAL number of equal parts: 3 shaded out of 7 parts = 3/7.",
         "Rep_AreaModel", "Burr et al. (2026)"),
    ]
    for (mid, classes, lab, com, bug, wrong, occ, gap, h1, h2, rep, src) in misconceptions:
        m = classes[0](mid)
        for extra in classes[1:]: m.is_a.append(extra)
        doc(m, lab, com, src)
        m.bugRuleId = bug; m.wrongAnswerExample = wrong
        m.occursInSkill = [S[s] for s in occ]; m.indicatesGapIn = [S[gap]]
        hint1 = ConflictHint("H_" + mid.split("_")[0] + "_L1"); doc(hint1, f"Level 1 hint for {lab}")
        hint1.hintText = h1; hint1.hintLevel = 1; hint1.hintForSkill = [S[s] for s in occ]; hint1.usesRepresentation = [R[rep]]
        hint2 = WorkedStepHint("H_" + mid.split("_")[0] + "_L2"); doc(hint2, f"Level 2 hint for {lab}")
        hint2.hintText = h2; hint2.hintLevel = 2; hint2.hintForSkill = [S[s] for s in occ]; hint2.usesRepresentation = [R[rep]]
        m.addressedByHint = [hint1, hint2]
        M[mid] = m

    # ---- Erroneous examples (Burr et al., 2020 design) ----
    for code, mid, text in [
        ("EE01_Sam_Addition", "M01_AddAcross", "Sam says 1/3 + 1/3 = 2/6. Find Sam's mistake and fix it."),
        ("EE02_Amina_Division", "M07_FlipFirstFraction", "Amina says 3/4 ÷ 1/2 = 4/3 x 1/2 = 4/6. What did Amina do wrong?"),
        ("EE03_Tunde_Comparing", "M11_CompareNumeratorsOnly", "Tunde says 3/8 is bigger than 1/2 because 3 > 1. Is he right?"),
        ("EE04_Lily_Multiplying", "M05_MultiplyKeepDenominator", "Lily says 2/5 x 2/5 = 4/5. Explain the error."),
    ]:
        e = ErroneousExample(code); doc(e, code.replace("_", " ")); e.exampleText = text; e.illustratesMisconception = M[mid]
        e.source = ["Burr et al. (2020) erroneous-example tutor"]

    # ---- Exercises ----
    def add(a, b): return (a[0]*b[1] + b[0]*a[1], a[1]*b[1])
    def sub(a, b): return (a[0]*b[1] - b[0]*a[1], a[1]*b[1])
    def mul(a, b): return (a[0]*b[0], a[1]*b[1])
    def div(a, b): return (a[0]*b[1], a[1]*b[0])
    def simp(x):
        g = gcd(*x); return (x[0]//g, x[1]//g)
    exercises = [
        # code, skill, a, b, op, difficulty, misconceptions it can reveal
        ("Q01", "S06_Simplify", (6, 8), None, "simplify", 1, ["M09_NotSimplified", "M10_SimplifyOnlyOnePart"]),
        ("Q02", "S06_Simplify", (12, 18), None, "simplify", 2, ["M09_NotSimplified", "M10_SimplifyOnlyOnePart"]),
        ("Q03", "S06_Simplify", (15, 45), None, "simplify", 3, ["M09_NotSimplified"]),
        ("Q04", "S07_CompareSameDenominator", (3, 7), (5, 7), "compare", 1, []),
        ("Q05", "S08_CompareSameNumerator", (1, 3), (1, 8), "compare", 1, ["M12_SmallerDenominatorSmaller"]),
        ("Q06", "S09_CompareUnlike", (2, 5), (1, 2), "compare", 2, ["M11_CompareNumeratorsOnly"]),
        ("Q07", "S09_CompareUnlike", (4, 5), (2, 3), "compare", 3, ["M13_GapThinking", "M11_CompareNumeratorsOnly"]),
        ("Q08", "S10_AddSameDenominator", (1, 4), (1, 4), "add", 1, ["M01_AddAcross", "M09_NotSimplified"]),
        ("Q09", "S10_AddSameDenominator", (2, 9), (4, 9), "add", 1, ["M01_AddAcross", "M09_NotSimplified"]),
        ("Q10", "S11_AddDifferentDenominators", (1, 4), (1, 8), "add", 2, ["M02_LargerDenominator", "M01_AddAcross"]),
        ("Q11", "S11_AddDifferentDenominators", (2, 3), (1, 4), "add", 3, ["M01_AddAcross", "M02_LargerDenominator"]),
        ("Q12", "S12_SubtractSameDenominator", (5, 6), (1, 6), "subtract", 1, ["M03_SubtractAcross", "M09_NotSimplified"]),
        ("Q13", "S13_SubtractDifferentDenominators", (3, 4), (1, 8), "subtract", 2, ["M04_SmallerDenominatorSubtract", "M03_SubtractAcross"]),
        ("Q14", "S13_SubtractDifferentDenominators", (4, 5), (1, 3), "subtract", 3, ["M03_SubtractAcross"]),
        ("Q15", "S14_Multiply", (2, 7), (3, 7), "multiply", 1, ["M05_MultiplyKeepDenominator"]),
        ("Q16", "S14_Multiply", (3, 4), (2, 5), "multiply", 2, ["M09_NotSimplified"]),
        ("Q17", "S16_Divide", (6, 7), (3, 7), "divide", 2, ["M06_DivideKeepDenominator"]),
        ("Q18", "S16_Divide", (2, 5), (3, 7), "divide", 2, ["M07_FlipFirstFraction", "M08_FlipBoth"]),
        ("Q19", "S16_Divide", (3, 4), (1, 2), "divide", 3, ["M07_FlipFirstFraction", "M08_FlipBoth"]),
    ]
    exercises += [
        ("Q31", "S09_CompareUnlike", (2, 4), (3, 6), "compare", 2, ["M11_CompareNumeratorsOnly"]),
        # Foundation skills
        ("Q20", "S01_PartWhole", (3, 7), None, "identify", 1, ["M14_ShadedOverUnshaded"]),
        ("Q21", "S01_PartWhole", (5, 8), None, "identify", 1, ["M14_ShadedOverUnshaded"]),
        ("Q22", "S02_NumeratorDenominator", (2, 5), None, "identify", 1, ["M14_ShadedOverUnshaded"]),
        ("Q23", "S03_FactorsGCF", (12, 18), None, "gcf", 1, []),
        ("Q24", "S03_FactorsGCF", (8, 20), None, "gcf", 2, []),
        ("Q25", "S04_MultiplesLCM", (1, 4), (1, 6), "lcd", 1, []),
        ("Q26", "S04_MultiplesLCM", (2, 3), (3, 5), "lcd", 2, []),
        ("Q27", "S05_EquivalentFractions", (2, 3), (1, 12), "equivalent", 1, ["M10_SimplifyOnlyOnePart"]),
        ("Q28", "S05_EquivalentFractions", (3, 4), (1, 20), "equivalent", 2, ["M10_SimplifyOnlyOnePart"]),
        ("Q29", "S15_Reciprocal", (3, 5), None, "reciprocal", 1, []),
        ("Q30", "S15_Reciprocal", (2, 7), None, "reciprocal", 1, []),
    ]
    sym = {"add": "+", "subtract": "-", "multiply": "x", "divide": "÷"}
    fn = {"add": add, "subtract": sub, "multiply": mul, "divide": div}
    from math import lcm
    for code, sk, a, b, op, dl, mis in exercises:
        q = Exercise(code)
        q.practisesSkill = S[sk]; q.difficultyLevel = dl; q.questionType = op
        q.hasFirstOperand = frac(*a)
        fmt = "simplest fraction"
        if op == "simplify":
            ans = simp(a); text = f"Simplify {a[0]}/{a[1]}."
        elif op == "compare":
            q.hasSecondOperand = frac(*b)
            if a[0]*b[1] == b[0]*a[1]:
                ans = a; text = f"Which is larger: {a[0]}/{a[1]} or {b[0]}/{b[1]}? (or are they equal?)"
            else:
                ans = a if a[0]*b[1] > b[0]*a[1] else b
                text = f"Which is larger: {a[0]}/{a[1]} or {b[0]}/{b[1]}? (or are they equal?)"
            fmt = "choice"
        elif op == "identify":
            ans = a; fmt = "exact fraction"
            text = f"A bar is cut into {a[1]} equal parts and {a[0]} parts are shaded. What fraction of the bar is shaded?"
        elif op == "gcf":
            ans = (gcd(*a), 1); fmt = "whole number"
            text = f"What is the greatest common factor (GCF) of the numerator and denominator of {a[0]}/{a[1]}?"
        elif op == "lcd":
            q.hasSecondOperand = frac(*b)
            ans = (lcm(a[1], b[1]), 1); fmt = "whole number"
            text = f"What is the lowest common denominator of {a[0]}/{a[1]} and {b[0]}/{b[1]}?"
        elif op == "equivalent":
            q.targetDenominator = b[1]
            k = b[1] // a[1]; ans = (a[0]*k, a[1]*k); fmt = "exact fraction"
            text = f"Complete the equivalent fraction: {a[0]}/{a[1]} = ?/{b[1]}. Type the whole fraction, e.g. 5/{b[1]}."
        elif op == "reciprocal":
            ans = (a[1], a[0]); fmt = "exact fraction"
            text = f"What is the reciprocal of {a[0]}/{a[1]}?"
        else:
            q.hasSecondOperand = frac(*b)
            ans = simp(fn[op](a, b)); text = f"Work out {a[0]}/{a[1]} {sym[op]} {b[0]}/{b[1]}. Give your answer in simplest form."
        q.hasCorrectAnswer = frac(*ans)
        q.answerFormat = fmt
        q.questionText = text
        q.label = [locstr(f"{code}: {text}", lang="en")]
        q.canRevealMisconception = [M[m] for m in mis]

    # ---- Badges ----
    for code, name, sk in [
        ("Badge_Simplifier", "Simplifier", "S06_Simplify"),
        ("Badge_Comparer", "Fraction Judge", "S09_CompareUnlike"),
        ("Badge_Adder", "Common Denominator Hero", "S11_AddDifferentDenominators"),
        ("Badge_Subtractor", "Take-Away Expert", "S13_SubtractDifferentDenominators"),
        ("Badge_Multiplier", "Times Master", "S14_Multiply"),
        ("Badge_Divider", "Keep-Change-Flip Champion", "S16_Divide"),
    ]:
        bd = Badge(code); doc(bd, name); bd.badgeName = name; bd.awardedForSkill = S[sk]

    # ---- Demo learner (student model sample data) ----
    ebuka = Learner("Learner_Ebuka"); doc(ebuka, "Ebuka (demo learner)")
    ebuka.learnerName = "Ebuka"; ebuka.points = 120
    for sk, p, status, n in [("S06_Simplify", 0.97, "mastered", 8), ("S10_AddSameDenominator", 0.96, "mastered", 6),
                             ("S11_AddDifferentDenominators", 0.42, "learning", 5)]:
        r = MasteryRecord(f"MR_Ebuka_{sk.split('_')[0]}"); doc(r, f"Ebuka - {sk}")
        r.forSkill = S[sk]; r.masteryProbability = p; r.masteryStatus = status; r.attemptCount = n
        ebuka.hasMasteryRecord.append(r)
    ebuka.hasExhibited = [M["M02_LargerDenominator"]]

    # ================= SWRL RULES (DL-safe, no built-ins: work with HermiT and Pellet) =================
    r1 = Imp(); r1.set_as_rule(
        "Learner(?l), hasMasteryRecord(?l, ?r), forSkill(?r, ?s), masteryStatus(?r, \"mastered\") -> hasMastered(?l, ?s)")
    doc(r1, "Rule 1 - mastery", "A learner has mastered a skill when its mastery record status is 'mastered'.")
    r2 = Imp(); r2.set_as_rule(
        "Learner(?l), hasMastered(?l, ?s), Badge(?b), awardedForSkill(?b, ?s) -> hasEarnedBadge(?l, ?b)")
    doc(r2, "Rule 2 - badges", "A learner earns the badge linked to every skill they have mastered.")
    r3 = Imp(); r3.set_as_rule(
        "Learner(?l), hasExhibited(?l, ?m), addressedByHint(?m, ?h), ConflictHint(?h), hintForSkill(?h, ?s) -> needsReviewOf(?l, ?s)")
    doc(r3, "Rule 3 - review", "A learner who shows a misconception should review the skills where it occurs.")

# ---------------- Ontology metadata ----------------
onto.metadata.label = [locstr("Fraction Arithmetic Intelligent Tutoring System Ontology", lang="en")]
onto.metadata.comment = [locstr(
    "Domain, student and tutor model for an ITS that teaches simplifying, comparing, adding, subtracting, "
    "multiplying and dividing fractions. Scope: positive proper and improper fractions; mixed numbers excluded. "
    "Misconceptions and feedback design are taken from the research literature (see 'source' annotations).", lang="en")]
onto.metadata.versionInfo = ["1.1"]
onto.metadata.competencyQuestion = [
    "CQ1: Which skills must a learner master before dividing fractions?",
    "CQ2: Which misconceptions can occur when adding fractions with different denominators?",
    "CQ3: Which hints address a given misconception, and in what order?",
    "CQ4: Which exercises can reveal whole number bias?",
    "CQ5: Which skill should a learner review after showing a misconception?",
    "CQ6: Which badges has a learner earned?",
    "CQ7: Which exercises are advanced (difficulty 3 or more)?",
    "CQ8: What is the simplest form of a given fraction, and which fractions are equivalent to it?",
]

out = sys.argv[1] if len(sys.argv) > 1 else "FractionITS.owl"
onto.save(file=out, format="rdfxml")
print("saved", out)
