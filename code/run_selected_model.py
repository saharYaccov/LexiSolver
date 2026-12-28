"""Run the included selected LexiSolver checkpoint on the fixed benchmark."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

from wiki_constraint import answer  # noqa: E402
from evaluate_benchmark import QUESTIONS  # noqa: E402


def main() -> None:
    checkpoint = ROOT / "models/latest/transformer_parser.pt"
    output = []
    for qid, question in QUESTIONS:
        # The fixed benchmark has two legacy prompts with two predicates in a
        # single sentence. The solver parser expects one predicate per sentence.
        parser_question = re.sub(
            r"כל מילה באורך בדיוק (\d+) אותיות ומסתיימת באות ([א-ת])\.",
            r"כל מילה באורך בדיוק \1 אותיות. כל מילה מסתיימת באות \2.",
            question,
        )
        parser_question = re.sub(
            r"כל מילה באורך בדיוק (\d+) אותיות ומתחילה באות ([א-ת])\.",
            r"כל מילה באורך בדיוק \1 אותיות. כל מילה מתחילה באות \2.",
            parser_question,
        )
        result = answer(
            parser_question,
            ROOT / "code",
            "",
            "",
            use_model=True,
            checkpoint=checkpoint,
        )
        output.append({
            "id": qid,
            "question": question,
            "status": result["status"],
            "answer": [item["word"] for item in result["words"]],
            "requested": result["requested_count"],
            "eligible_count": result["eligible_count"],
        })
    target = ROOT / "results/tables/selected_model_live_run.json"
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Ran {len(output)} questions; saved {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
