import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

import httpx


def run_evaluation(dataset_path: Path, base_url: str) -> int:
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    passed = 0
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=600) as client:
        client.get("/api/health").raise_for_status()
        for case in cases:
            document_ids: list[str] = []
            try:
                for document in case["documents"]:
                    response = client.post(
                        "/api/documents",
                        json={
                            "text": document["text"],
                            "source": f"eval-{case['id']}-{document['source']}",
                        },
                    )
                    response.raise_for_status()
                    document_ids.append(response.json()["document_id"])

                response = client.post(
                    "/api/chat",
                    json={
                        "question": case["question"],
                        "thread_id": f"evaluation-{uuid4()}",
                        "enable_web_search": False,
                    },
                )
                response.raise_for_status()
                result = response.json()
                answer = result["answer"].casefold()
                terms = case["expected_terms"]
                matched = [term for term in terms if term.casefold() in answer]
                coverage = len(matched) / len(terms) if terms else 1.0
                has_evidence = bool(result["sources"])
                case_passed = (
                    coverage >= case.get("minimum_term_coverage", 1.0)
                    and has_evidence
                )
                passed += int(case_passed)
                print(
                    f"{'PASS' if case_passed else 'FAIL'} {case['id']}: "
                    f"term coverage {coverage:.0%}; evidence returned={has_evidence}"
                )
            finally:
                for document_id in document_ids:
                    client.delete(f"/api/documents/{document_id}").raise_for_status()

    print(f"\n{passed}/{len(cases)} evaluation cases passed.")
    return 0 if passed == len(cases) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the running research assistant API.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path(__file__).with_name("dataset.json"),
    )
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    return run_evaluation(args.dataset, args.base_url)


if __name__ == "__main__":
    sys.exit(main())
