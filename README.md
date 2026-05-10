# F a f i Support Assistant

F a f i Support Assistant is a small GenAI workflow for a fictional cat boarding business. It helps a front-desk staff member answer customer policy questions and produce a booking-readiness checklist.

The project was revised from a keyword FAQ prototype into a grounded policy assistant with lightweight agentic search, an optional Groq answer step, and a real baseline evaluation.

## Context, User, and Problem

**User:** A front-desk or customer support staff member at a cat boarding business.

**Workflow:** A customer asks a policy question about cat boarding, vaccines, pricing, hours, medication, cancellation, condo sharing, or first-time requirements. The staff member needs to reply quickly, consistently, and without inventing exceptions.

**Why it matters:** These questions are repetitive but still risky. Customers often ask multi-part questions like "Can I drop off my cat at 7am on Saturday, and how much would two nights cost?" A static FAQ or keyword bot often answers only one part. A better assistant can search the policy base, draft a grounded answer, show the evidence, and flag cases that need human review.

## Solution and Design

I built a Streamlit app plus a reusable Python helper module.

Main files:

- `app.py`: Streamlit interface for asking a question, viewing the generated answer, seeing the search plan, and comparing against the FAQ baseline.
- `petcare_ai/assistant.py`: Core workflow logic: policy chunking, agentic search planning, retrieval scoring, baseline matching, checklist generation, optional Groq generation, and evaluation helpers.
- `data/policies.md`: Synthetic F a f i policy knowledge base.
- `data/faq_baseline.json`: Simpler keyword FAQ baseline.
- `data/test_cases.json`: Evaluation set with expected policy chunks and required answer facts.
- `assets/cat_banner.png`: Local visual asset used by the Streamlit interface.
- `evaluate.py`: Runs the comparison and writes `outputs/evaluation_summary.json` and `outputs/sample_output.json`.

### GenAI Workflow

The app can call Groq when `GROQ_API_KEY` is provided. It uses the official Groq Python SDK. The model receives only the retrieved policy evidence and is instructed to answer only from that evidence. If the evidence is not enough, it should tell the user that staff confirmation is needed.

The app also includes a deterministic demo mode so the grader can still run the project without an API key. In that mode, the system returns an extractive answer from retrieved policy passages. This is not the final GenAI behavior, but it makes the artifact runnable and makes evaluation reproducible.

### Agentic Search

The teacher feedback suggested considering agentic search. I added a lightweight version that is useful for this workflow without making the project too large:

1. Search the full customer question.
2. Detect likely intents such as vaccination, hours, pricing, cat condo rules, medication, cancellation, food/supplies, or health/behavior review.
3. Create targeted follow-up searches for those intents.
4. Split multi-part questions into smaller sub-questions.
5. Aggregate the best policy chunks and show the search steps in the app.

This helps with multi-part questions because the assistant can retrieve both "business hours" and "pricing" instead of returning only the first keyword match.

## Baseline

The baseline is a keyword FAQ matcher in `data/faq_baseline.json`. It searches for hard-coded keywords and returns the single closest canned answer. This mirrors a simple status quo approach: a static FAQ page or a basic chatbot.

## Evaluation and Results

I tested 13 synthetic but realistic cat boarding customer questions. The set includes common questions, paraphrases, multi-part questions, and out-of-scope or high-risk questions.

Each case specifies:

- Expected policy chunks that should be retrieved.
- Key facts that should appear in the answer.
- Whether the assistant should refuse or escalate instead of answering directly.

The automated evaluation compares the agentic workflow with the keyword FAQ baseline. It counts an output as good when the expected policy evidence is retrieved, required facts appear in the answer, and refusal/escalation behavior matches the case.

Current results from `python evaluate.py`:

| System | Passed cases |
| --- | ---: |
| Agentic policy assistant | 13 / 13 |
| Keyword FAQ baseline | 6 / 13 |

The strongest improvement was on multi-part and paraphrased questions. For example, the baseline often matched "cost" and missed "Saturday drop-off," while the agentic workflow searched both pricing and business-hour policies.

### What Worked

- Multi-part retrieval worked well for combined hours/pricing questions.
- The workflow produced useful booking-readiness checklist items.
- Out-of-scope medical advice was refused and routed to staff.
- Evidence display made the answer auditable instead of a black box.

### What Failed or Needs Human Oversight

- The assistant should not approve exceptions, diagnose illness, or make veterinary recommendations.
- Staff should review serious medical conditions, aggression, contagious illness, after-hours requests, and unusual eligibility cases.
- The automated rubric is simple and checks for expected terms; it does not replace human judgment.
- The policy base is synthetic and small. A real deployment would need owner approval, policy maintenance, and stronger testing before use with customers.

## Artifact Snapshot

Sample input:

> Can I drop off my cat at 7am on Saturday, and how much would two nights cost?

Sample output excerpt:

> Weekend lobby hours are 10:00 AM to 6:00 PM. Cat boarding check-in and pickup are available only during posted lobby hours. F a f i does not offer 7:00 AM drop-off or after-hours pickup.
>
> Standard cat boarding is $38 per night. Estimated base cat boarding cost: 2 nights x $38 = $76, before upgrades, medication fees, or other approved add-ons.
>
> Booking-readiness checklist: prepare the 30% deposit and choose check-in/drop-off during posted business hours.

The full machine-readable sample is in `outputs/sample_output.json`.

## Setup

Use Python 3.10 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

To use Groq generation, set an API key:

```bash
export GROQ_API_KEY="your-key-here"
```

Optional:

```bash
export GROQ_MODEL="llama-3.3-70b-versatile"
```

Do not commit API keys or private customer data.

## Usage

Run the app:

```bash
streamlit run app.py
```

Run the evaluation:

```bash
python evaluate.py
```

The evaluation writes:

- `outputs/evaluation_summary.json`
- `outputs/sample_output.json`

## Business Value

This tool reduces repetitive support work, improves consistency, and helps staff identify when a customer is ready to book. It is intentionally narrow: it answers F a f i policy questions and prepares booking checklists. It keeps humans involved for exceptions and high-risk decisions.
