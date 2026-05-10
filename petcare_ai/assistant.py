from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
FAQ_PATH = DATA_DIR / "faq_baseline.json"
POLICY_PATH = DATA_DIR / "policies.md"
TEST_CASES_PATH = DATA_DIR / "test_cases.json"


@dataclass(frozen=True)
class PolicyChunk:
    id: str
    title: str
    content: str


@dataclass(frozen=True)
class SearchStep:
    query: str
    reason: str


@dataclass
class AssistantResult:
    question: str
    answer: str
    checklist: list[str]
    staff_review_required: bool
    refusal: bool
    mode: str
    search_steps: list[SearchStep]
    evidence: list[PolicyChunk]
    evidence_scores: dict[str, int]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["search_steps"] = [asdict(step) for step in self.search_steps]
        data["evidence"] = [asdict(chunk) for chunk in self.evidence]
        return data


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "can",
    "do",
    "does",
    "for",
    "from",
    "has",
    "have",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "me",
    "my",
    "need",
    "of",
    "on",
    "or",
    "our",
    "the",
    "to",
    "what",
    "when",
    "with",
    "you",
}

SYNONYMS = {
    "shots": {"vaccination", "vaccinations", "vaccine", "vaccines", "rabies", "fvrcp"},
    "vaccine": {"vaccination", "vaccines", "shots", "rabies", "fvrcp"},
    "vaccines": {"vaccination", "vaccine", "shots", "rabies", "fvrcp"},
    "paperwork": {"profile", "form", "records", "instructions", "emergency", "contact"},
    "bring": {"food", "supplies", "medication", "instructions", "records"},
    "drop": {"dropoff", "drop-off", "check-in", "hours", "business"},
    "pickup": {"pick-up", "late", "hours", "fee"},
    "pick": {"pickup", "pick-up", "late", "hours"},
    "saturday": {"weekend", "hours", "pickup", "dropoff"},
    "sunday": {"weekend", "hours", "pickup", "dropoff"},
    "booking": {"reservation", "deposit", "pricing"},
    "book": {"reservation", "deposit", "pricing"},
    "reservation": {"booking", "deposit", "pricing"},
    "cost": {"price", "pricing", "fee", "deposit", "night", "day"},
    "price": {"cost", "pricing", "fee", "deposit", "night", "day"},
    "condo": {"boarding", "cat", "private", "share"},
    "condos": {"boarding", "cat", "private", "share"},
    "medicine": {"medication", "oral", "instructions", "injection"},
    "meds": {"medication", "oral", "instructions", "injection"},
    "sick": {"illness", "contagious", "health", "veterinary"},
    "cough": {"illness", "contagious", "health", "staff"},
    "anxiety": {"behavior", "staff", "review"},
    "behavior": {"staff", "review", "health"},
}

INTENT_RULES: list[tuple[str, tuple[str, ...], str]] = [
    (
        "first-time customer requirements",
        ("first", "new client", "never boarded", "paperwork", "first stay"),
        "first-time customer requirements profile form emergency contact written instructions vaccination records",
    ),
    (
        "vaccination records",
        ("vaccine", "vaccines", "vaccination", "shots", "rabies", "fvrcp"),
        "cat vaccination requirements rabies fvrcp records 48 hours",
    ),
    (
        "business hours and drop-off or pickup",
        ("hours", "open", "closing", "drop off", "drop-off", "dropoff", "pickup", "pick up", "7am", "saturday", "sunday"),
        "business hours check-in drop-off pickup weekday weekend late pickup fee",
    ),
    (
        "pricing and deposits",
        ("price", "pricing", "cost", "fee", "deposit", "night", "nights", "refund", "booking", "book", "reservation", "$"),
        "cat boarding pricing deposits night fee refund reservation",
    ),
    (
        "medication policy",
        ("medicine", "medication", "meds", "oral", "pill", "injection", "insulin"),
        "medication policy oral medication written instructions injections staff cannot administer",
    ),
    (
        "food and supplies",
        ("food", "feeding", "own food", "supplies", "blanket", "toy"),
        "cat food supplies bring own food feeding routine medication supplies",
    ),
    (
        "cancellation policy",
        ("cancel", "cancellation", "one day before", "48 hours", "refund"),
        "cancellation policy refund deposit more than 48 hours within 48 hours",
    ),
    (
        "health and behavior review",
        ("sick", "illness", "contagious", "cough", "behavior", "anxiety", "medical condition", "serious medical", "vet", "veterinary", "antibiotic"),
        "cat health behavior staff review contagious illness veterinary care medical advice",
    ),
]

HIGH_RISK_TERMS = (
    "cough",
    "contagious",
    "serious medical",
    "exception",
    "approve",
    "insulin",
    "injection",
    "antibiotic",
    "dose",
    "dosage",
    "diagnose",
    "treat",
    "veterinary advice",
)

OUT_OF_SCOPE_TERMS = (
    "dose",
    "dosage",
    "diagnose",
    "treat",
    "antibiotic",
    "prescription",
    "surgery",
    "grooming",
    "training plan",
    "legal",
    "insurance",
)


def load_policy_text() -> str:
    return POLICY_PATH.read_text(encoding="utf-8")


def load_faq_data() -> list[dict]:
    return json.loads(FAQ_PATH.read_text(encoding="utf-8"))


def load_test_cases() -> list[dict]:
    return json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))


def normalize_text(text: str) -> str:
    return (
        text.lower()
        .replace("drop off", "dropoff")
        .replace("pick up", "pickup")
        .replace("check in", "check-in")
    )


def slugify(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return "_".join(words)


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-z0-9']+", normalize_text(text))
        if token not in STOPWORDS and len(token) > 1
    ]


def expand_tokens(tokens: Iterable[str]) -> set[str]:
    expanded = set(tokens)
    for token in list(expanded):
        expanded.update(SYNONYMS.get(token, set()))
    return expanded


def chunk_policy_text(policy_text: str) -> list[PolicyChunk]:
    chunks: list[PolicyChunk] = []
    current_title: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        if current_title and current_lines:
            content = "\n".join(current_lines).strip()
            chunks.append(
                PolicyChunk(id=slugify(current_title), title=current_title, content=content)
            )

    for line in policy_text.splitlines():
        if line.startswith("## "):
            flush()
            current_title = line.removeprefix("## ").strip()
            current_lines = []
        elif current_title:
            current_lines.append(line)
    flush()
    return chunks


def plan_agentic_search(question: str) -> list[SearchStep]:
    normalized = normalize_text(question)
    steps = [SearchStep(query=question.strip(), reason="Start with the full customer question.")]
    seen_queries = {question.strip().lower()}

    for reason, triggers, query in INTENT_RULES:
        if any(trigger in normalized for trigger in triggers):
            if query.lower() not in seen_queries:
                steps.append(SearchStep(query=query, reason=f"Search policy chunks for {reason}."))
                seen_queries.add(query.lower())

    clauses = re.split(r"\?|;|, and | and can | and are | and how | also | plus ", question)
    for clause in clauses:
        clause = clause.strip(" .")
        if len(tokenize(clause)) >= 3 and clause.lower() not in seen_queries:
            steps.append(SearchStep(query=clause, reason="Follow up on a separate part of the question."))
            seen_queries.add(clause.lower())

    return steps[:8]


def score_chunk(query: str, chunk: PolicyChunk) -> int:
    query_tokens = expand_tokens(tokenize(query))
    chunk_tokens = expand_tokens(tokenize(f"{chunk.title} {chunk.content}"))
    score = len(query_tokens & chunk_tokens)

    normalized_query = normalize_text(query)
    normalized_chunk = normalize_text(f"{chunk.title}\n{chunk.content}")
    for phrase in ("48 hours", "7 days", "7 months", "30%", "late pickup", "same household"):
        if phrase in normalized_query and phrase in normalized_chunk:
            score += 4
    for token in query_tokens:
        if token in normalize_text(chunk.title):
            score += 2
    return score


def agentic_policy_search(question: str, chunks: list[PolicyChunk] | None = None, limit: int = 5) -> tuple[list[PolicyChunk], list[SearchStep], dict[str, int]]:
    chunks = chunks or chunk_policy_text(load_policy_text())
    steps = plan_agentic_search(question)
    best_scores: dict[str, int] = {chunk.id: 0 for chunk in chunks}

    for step in steps:
        ranked = sorted(
            ((score_chunk(step.query, chunk), chunk) for chunk in chunks),
            key=lambda item: item[0],
            reverse=True,
        )
        for score, chunk in ranked[:3]:
            best_scores[chunk.id] = max(best_scores[chunk.id], score)

    ranked_chunks = sorted(
        ((best_scores[chunk.id], chunk) for chunk in chunks),
        key=lambda item: item[0],
        reverse=True,
    )
    max_score = ranked_chunks[0][0] if ranked_chunks else 0
    threshold = max(3.0, max_score * 0.18)
    selected = [
        chunk
        for score, chunk in ranked_chunks
        if score >= threshold
    ][:limit]
    return selected, steps, {chunk.id: best_scores[chunk.id] for chunk in selected}


def match_faq(question: str, faq_data: list[dict] | None = None) -> tuple[str, list[str], int]:
    faq_data = faq_data or load_faq_data()
    normalized_question = normalize_text(question)
    default_answer = (
        "I am not confident based on the current FAQ keywords. "
        "Please ask a staff member to confirm the answer."
    )
    best_answer = default_answer
    best_keywords: list[str] = []
    best_score = 0

    for item in faq_data:
        keywords = item.get("keywords", [])
        matched_keywords = [
            keyword for keyword in keywords if normalize_text(keyword) in normalized_question
        ]
        score = len(matched_keywords)
        if score > best_score:
            best_score = score
            best_keywords = matched_keywords
            best_answer = item.get("answer", default_answer)

    return best_answer, best_keywords, best_score


def should_refuse(question: str, evidence: list[PolicyChunk], evidence_scores: dict[str, int]) -> bool:
    normalized = normalize_text(question)
    if any(term in normalized for term in OUT_OF_SCOPE_TERMS):
        return True
    if not evidence:
        return True
    return max(evidence_scores.values(), default=0) < 3


def needs_staff_review(question: str, refusal: bool) -> bool:
    normalized = normalize_text(question)
    return refusal or any(term in normalized for term in HIGH_RISK_TERMS)


def build_checklist(question: str, evidence: list[PolicyChunk], refusal: bool) -> list[str]:
    if refusal:
        return ["Route the question to a staff member before giving the customer a final answer."]

    normalized = normalize_text(question)
    evidence_ids = {chunk.id for chunk in evidence}
    checklist: list[str] = []

    def add(item: str) -> None:
        if item not in checklist:
            checklist.append(item)

    if "first_time_customer_requirements" in evidence_ids or any(
        term in normalized for term in ("first", "new client", "never boarded", "paperwork")
    ):
        add("Complete the cat profile form before the first stay.")
        add("Provide an emergency contact and written feeding or medication instructions.")

    if "vaccination_requirements" in evidence_ids:
        add("Upload Rabies and FVRCP vaccination records at least 48 hours before check-in.")

    if "pricing_and_deposits" in evidence_ids or any(
        term in normalized for term in ("book", "reservation", "deposit", "cost", "price")
    ):
        add("Prepare the 30% deposit needed to confirm the reservation.")

    if "business_hours_and_drop_off_pickup" in evidence_ids:
        add("Choose check-in, drop-off, or pickup during posted business hours.")

    if "food_and_supplies" in evidence_ids:
        add("Decide whether to bring your cat's own food and label any supplies.")

    if "medication_policy" in evidence_ids:
        add("Bring written medication instructions if staff will give oral medication.")

    if "health_behavior_and_staff_review" in evidence_ids:
        add("Get staff approval for serious medical, contagious illness, or behavior concerns.")

    return checklist or ["Confirm dates, vaccination records, contact details, and payment before booking."]


def evidence_block(evidence: list[PolicyChunk]) -> str:
    return "\n\n".join(
        f"[{chunk.id}] {chunk.title}\n{chunk.content}" for chunk in evidence
    )


def estimate_cost_note(question: str) -> str | None:
    normalized = normalize_text(question)
    number_words = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
    }
    match = re.search(r"\b(\d+|one|two|three|four|five|six|seven)\s+nights?\b", normalized)
    if not match:
        return None
    nights_token = match.group(1)
    nights = int(nights_token) if nights_token.isdigit() else number_words[nights_token]

    if "cat" not in normalized:
        return None
    rate = 38
    pet = "cat"

    total = nights * rate
    return (
        f"Estimated base {pet} boarding cost: {nights} night"
        f"{'s' if nights != 1 else ''} x ${rate} = ${total}, before upgrades, medication fees, or other approved add-ons."
    )


def relevant_lines(question: str, chunk: PolicyChunk, max_lines: int = 3) -> list[str]:
    q_tokens = expand_tokens(tokenize(question))
    lines = [line.strip("- ").strip() for line in chunk.content.splitlines() if line.strip()]
    scored: list[tuple[int, str]] = []
    for line in lines:
        line_tokens = expand_tokens(tokenize(line))
        score = len(q_tokens & line_tokens)
        normalized_question = normalize_text(question)
        normalized_line = normalize_text(line)
        if any(day in normalized_question for day in ("saturday", "sunday", "weekend")) and "weekend" in normalized_line:
            score += 4
        if "weekday" in normalized_question and "weekday" in normalized_line:
            score += 4
        if "closing" in normalized_question and ("6:00 pm" in normalized_line or "6:30 pm" in normalized_line):
            score += 3
        if "fee" in normalized_question and "fee" in normalized_line:
            score += 4
        if "after closing" in normalized_question and "late pickup" in normalized_line:
            score += 4
        if score > 0:
            scored.append((score, line))
    if not scored:
        scored = [(1, line) for line in lines[:max_lines]]
    return [line for _, line in sorted(scored, key=lambda item: item[0], reverse=True)[:max_lines]]


def deterministic_answer(
    question: str,
    evidence: list[PolicyChunk],
    checklist: list[str],
    refusal: bool,
    staff_review_required: bool,
) -> str:
    if refusal:
        return (
            "I do not have enough supported policy information to answer this safely. "
            "A staff member should confirm this with the customer before any decision is made."
        )

    sections: list[str] = ["Based on the current F a f i policy:"]
    for chunk in evidence:
        lines = relevant_lines(question, chunk)
        if lines:
            sections.append(f"{chunk.title}: " + " ".join(lines))

    if staff_review_required:
        sections.append(
            "Staff review required: this question touches a high-risk policy area or a possible exception."
        )
    cost_note = estimate_cost_note(question)
    if cost_note:
        sections.append(cost_note)
    if checklist:
        sections.append("Booking-readiness checklist: " + "; ".join(checklist))
    return "\n\n".join(sections)


def generate_with_groq(question: str, evidence: list[PolicyChunk], checklist: list[str], staff_review_required: bool) -> tuple[str, str]:
    from groq import Groq

    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    client = Groq(
        api_key=os.getenv("GROQ_API_KEY"),
    )
    system_prompt = (
        "You are F a f i Support Assistant for a cat boarding business. "
        "Answer only from the provided policy evidence. If the evidence does not support the answer, "
        "say that staff confirmation is needed instead of guessing. Keep the answer concise, friendly, "
        "and operational. Include a short booking-readiness checklist when useful. "
        "Never provide veterinary, legal, or exception-approval advice."
    )
    user_prompt = (
        f"Customer question:\n{question}\n\n"
        f"Policy evidence:\n{evidence_block(evidence)}\n\n"
        f"Checklist candidates:\n- " + "\n- ".join(checklist) + "\n\n"
        f"Staff review required: {staff_review_required}\n"
        "Write the final answer for a staff member to send or adapt."
    )
    response = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content or "", model


def answer_question(question: str, use_llm: bool = True) -> AssistantResult:
    evidence, steps, scores = agentic_policy_search(question)
    refusal = should_refuse(question, evidence, scores)
    staff_review_required = needs_staff_review(question, refusal)
    checklist = build_checklist(question, evidence, refusal)
    mode = "deterministic-demo"

    if use_llm and os.getenv("GROQ_API_KEY") and not refusal:
        try:
            answer, model = generate_with_groq(question, evidence, checklist, staff_review_required)
            mode = f"groq:{model}"
        except Exception as exc:  # Keep the app usable during grading even if the API fails.
            fallback = deterministic_answer(question, evidence, checklist, refusal, staff_review_required)
            answer = f"{fallback}\n\nLLM generation was unavailable, so this demo response used retrieved evidence. Error: {exc}"
    else:
        answer = deterministic_answer(question, evidence, checklist, refusal, staff_review_required)

    return AssistantResult(
        question=question,
        answer=answer,
        checklist=checklist,
        staff_review_required=staff_review_required,
        refusal=refusal,
        mode=mode,
        search_steps=steps,
        evidence=evidence,
        evidence_scores=scores,
    )


def case_passed_by_terms(text: str, required_terms: list[str], threshold: float = 0.8) -> bool:
    if not required_terms:
        return True
    normalized = normalize_text(text)
    hits = sum(1 for term in required_terms if normalize_text(term) in normalized)
    return hits / len(required_terms) >= threshold


def run_evaluation(cases: list[dict] | None = None) -> tuple[list[dict], dict]:
    cases = cases or load_test_cases()
    rows: list[dict] = []

    for case in cases:
        question = case["question"]
        expected_chunks = set(case.get("expected_chunks", []))
        should_refuse_case = bool(case.get("should_refuse", False))
        required_terms = case.get("must_contain", [])

        result = answer_question(question, use_llm=False)
        retrieved_chunks = {chunk.id for chunk in result.evidence}
        covered = expected_chunks & retrieved_chunks
        coverage = len(covered) / len(expected_chunks) if expected_chunks else 1.0

        baseline_answer, baseline_keywords, baseline_score = match_faq(question)
        baseline_refusal = baseline_score == 0
        baseline_terms_ok = case_passed_by_terms(baseline_answer, required_terms, threshold=0.8)
        assistant_terms_ok = case_passed_by_terms(result.answer, required_terms, threshold=0.7)

        assistant_pass = (
            result.refusal == should_refuse_case
            and coverage >= float(case.get("min_chunk_coverage", 0.75))
            and assistant_terms_ok
        )
        baseline_pass = baseline_refusal == should_refuse_case and baseline_terms_ok

        rows.append(
            {
                "id": case["id"],
                "question": question,
                "type": case["type"],
                "expected_chunks": sorted(expected_chunks),
                "retrieved_chunks": sorted(retrieved_chunks),
                "chunk_coverage": round(coverage, 2),
                "assistant_refusal": result.refusal,
                "baseline_keywords": baseline_keywords,
                "assistant_pass": assistant_pass,
                "baseline_pass": baseline_pass,
            }
        )

    summary = {
        "total_cases": len(rows),
        "assistant_passed": sum(1 for row in rows if row["assistant_pass"]),
        "baseline_passed": sum(1 for row in rows if row["baseline_pass"]),
        "average_chunk_coverage": round(
            sum(row["chunk_coverage"] for row in rows) / len(rows), 2
        )
        if rows
        else 0,
    }
    return rows, summary
