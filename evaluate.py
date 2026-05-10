from __future__ import annotations

import json
from pathlib import Path

from petcare_ai.assistant import answer_question, load_test_cases, run_evaluation


OUTPUT_DIR = Path(__file__).parent / "outputs"


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    rows, summary = run_evaluation(load_test_cases())
    payload = {"summary": summary, "cases": rows}
    (OUTPUT_DIR / "evaluation_summary.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    sample_question = "Can I drop off my cat at 7am on Saturday, and how much would two nights cost?"
    sample = answer_question(sample_question, use_llm=False).to_dict()
    (OUTPUT_DIR / "sample_output.json").write_text(
        json.dumps(sample, indent=2), encoding="utf-8"
    )

    print(json.dumps(summary, indent=2))
    print(f"Wrote {OUTPUT_DIR / 'evaluation_summary.json'}")
    print(f"Wrote {OUTPUT_DIR / 'sample_output.json'}")


if __name__ == "__main__":
    main()
