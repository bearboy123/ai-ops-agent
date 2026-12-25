from pathlib import Path

from evals.run import format_markdown_table, run_all_scenarios

SCENARIOS_DIR = Path(__file__).resolve().parents[1] / "evals" / "scenarios"


async def test_eval_suite_fake_mode_scores_ten() -> None:
    rows, total = await run_all_scenarios(SCENARIOS_DIR, provider="fake")
    assert len(rows) == 10
    assert total == 10
    table = format_markdown_table(rows, total)
    assert "**Total: 10 / 10**" in table
