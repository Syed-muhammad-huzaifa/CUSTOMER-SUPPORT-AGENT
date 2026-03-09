#!/usr/bin/env python3
"""
Test runner for Knowledge Retrieval Skill

Validates implementation against test cases from sample tickets.
"""

import asyncio
import json
import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))

from search_knowledge_base import knowledge_retrieval_search


async def run_tests(docs_path: str, test_cases_path: str):
    """
    Run all test cases and report results.

    Args:
        docs_path: Path to product documentation
        test_cases_path: Path to test cases JSON file
    """
    # Load test cases
    with open(test_cases_path, 'r') as f:
        test_cases = json.load(f)

    print(f"Running {len(test_cases)} test cases...\n")

    passed = 0
    failed = 0
    results = []

    for test_case in test_cases:
        test_id = test_case["id"]
        query = test_case["query"]
        expected_escalate = test_case.get("expected_escalate", False)
        expected_reason = test_case.get("expected_reason")

        # Run search
        response = await knowledge_retrieval_search(
            query=query,
            docs_path=docs_path,
            max_results=5,
            attempt_number=1
        )

        # Validate results
        test_passed = True
        errors = []

        # Check escalation
        if response.escalate != expected_escalate:
            test_passed = False
            errors.append(
                f"Expected escalate={expected_escalate}, got {response.escalate}"
            )

        # Check escalation reason
        if expected_escalate and expected_reason:
            if response.reason != expected_reason:
                test_passed = False
                errors.append(
                    f"Expected reason={expected_reason}, got {response.reason}"
                )

        # Check results count for non-escalation cases
        if not expected_escalate and "expected_results" in test_case:
            expected_count = test_case["expected_results"]
            actual_count = len(response.results)
            if actual_count != expected_count:
                test_passed = False
                errors.append(
                    f"Expected {expected_count} results, got {actual_count}"
                )

        # Record result
        if test_passed:
            passed += 1
            status = "✓ PASS"
        else:
            failed += 1
            status = "✗ FAIL"

        results.append({
            "id": test_id,
            "query": query[:50] + "..." if len(query) > 50 else query,
            "status": status,
            "errors": errors,
            "escalate": response.escalate,
            "reason": response.reason,
            "results_count": len(response.results),
            "search_time_ms": response.search_time_ms
        })

        # Print progress
        print(f"Test {test_id:2d}: {status} - {query[:60]}")
        if errors:
            for error in errors:
                print(f"         {error}")

    # Print summary
    print("\n" + "=" * 80)
    print(f"SUMMARY: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print(f"Accuracy: {(passed / len(test_cases)) * 100:.1f}%")
    print("=" * 80)

    # Calculate metrics
    escalation_tests = [tc for tc in test_cases if tc.get("expected_escalate")]
    escalation_results = [r for r in results if r["escalate"]]

    print(f"\nEscalation Detection:")
    print(f"  Expected escalations: {len(escalation_tests)}")
    print(f"  Actual escalations: {len(escalation_results)}")

    # Performance metrics
    avg_time = sum(r["search_time_ms"] for r in results) / len(results)
    max_time = max(r["search_time_ms"] for r in results)
    print(f"\nPerformance:")
    print(f"  Average search time: {avg_time:.2f}ms")
    print(f"  Max search time: {max_time:.2f}ms")
    print(f"  Target: <3000ms (3 seconds)")

    # Check if accuracy target met
    accuracy = (passed / len(test_cases)) * 100
    target_accuracy = 85.0

    print(f"\nAccuracy Target:")
    print(f"  Achieved: {accuracy:.1f}%")
    print(f"  Target: {target_accuracy}%")

    if accuracy >= target_accuracy:
        print(f"  ✓ Target met!")
    else:
        print(f"  ✗ Target not met (need {target_accuracy - accuracy:.1f}% more)")

    # Return exit code
    return 0 if accuracy >= target_accuracy else 1


async def main():
    """CLI interface for test runner."""
    import argparse

    parser = argparse.ArgumentParser(description="Test Knowledge Retrieval Skill")
    parser.add_argument(
        "--docs-path",
        default="/home/syedhuzaifa/hackathon-5/context/product-docs.md",
        help="Path to product documentation"
    )
    parser.add_argument(
        "--test-cases",
        default=str(Path(__file__).parent.parent / "assets" / "test-cases.json"),
        help="Path to test cases JSON"
    )

    args = parser.parse_args()

    exit_code = await run_tests(args.docs_path, args.test_cases)
    sys.exit(exit_code)


if __name__ == "__main__":
    asyncio.run(main())
