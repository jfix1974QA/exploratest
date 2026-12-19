import ast
from pathlib import Path

from exploratest.harvest import harvest_findings, regression_test_source, step_code
from exploratest.models import Back, Finding, Step


def step(code: str, ok: bool = True, index: int = 1) -> Step:
    return Step(
        index=index,
        action=Back(reason=""),
        code=code,
        url_before="http://127.0.0.1:4400/",
        url_after="http://127.0.0.1:4400/",
        ok=ok,
        error=None if ok else "Timeout",
    )


def finding(**over: object) -> Finding:
    data: dict = {
        "oracle": "broken-links",
        "rule": "404",
        "severity": "sev-medium",
        "title": "Broken link: /shipping returns 404",
        "detail": "Navigation to /shipping returned 404.",
        "url": "http://127.0.0.1:4400/shipping",
        "deterministic": True,
        "fingerprint": "fp-1a2b3c4d",
        "charter_id": "landmark-navigation",
        "steps": [step('page.get_by_role("contentinfo").get_by_role("link", name="Shipping", exact=True).click()')],
    }
    data.update(over)
    return Finding(**data)


def test_keeps_replayable_playwright_steps_as_code() -> None:
    for code in [
        'page.goto("/cart")',
        "page.go_back()",
        'page.get_by_role("button", name="Apply", exact=True).click()',
        'page.get_by_role("main").get_by_role("spinbutton", name="Quantity \\"x\\"", exact=True).fill("11")',
        'page.locator("form >> nth=0 >> input[name=\\"email\\"]").fill("\\u00e9")',
    ]:
        assert step_code(step(code)) == code


def test_never_turns_anything_else_into_code_whatever_the_site_put_in_its_labels() -> None:
    for code in [
        'page.get_by_role("button", name="x").click(); __import__("os").system("calc")',
        '__import__("os").system("calc")',
        'page.get_by_role("link", name="a").click(',
        'page.goto("/")\nimport os',
        'page.goto("/"); import os',
        'page.goto("/" + __import__("os").getcwd())',
        'page.get_by_role("button", name="x", exact=True).click(force=True)',
        'page.evaluate("alert(1)")',
    ]:
        assert step_code(step(code)).startswith("# step 1 not replayable: "), code
        assert "\n" not in step_code(step(code))
    assert step_code(step('page.goto("/x")', ok=False)).startswith("# step 1 failed during exploration (Timeout)")


def test_writes_a_readable_test_that_replays_the_steps_and_checks_the_bug() -> None:
    src = regression_test_source(finding(title='Evil """ title\nwith a newline'), "demo-shop", "run-1")
    ast.parse(src)  # valid Python
    assert '@pytest.mark.bug(fingerprint="fp-1a2b3c4d", severity="sev-medium", oracle="broken-links", target="demo-shop")' in src
    assert "def test_fp_1a2b3c4d() -> None:" in src
    assert '        page.get_by_role("contentinfo").get_by_role("link", name="Shipping", exact=True).click()' in src
    assert "    start='/'," in src
    assert 'Bug: Evil \\"\\"\\" title with a newline' in src  # cannot close the docstring early


def test_a_bug_found_on_the_first_page_still_gets_a_valid_test() -> None:
    src = regression_test_source(finding(steps=[]), "demo-shop")
    ast.parse(src)
    assert "start='/shipping'" in src and "pass  # found on the first page" in src


def test_adds_one_test_per_bug_and_never_overwrites_one(tmp_path: Path) -> None:
    env = {"EXPLORATEST_REGRESSION_DIR": str(tmp_path)}
    first = harvest_findings(findings=[finding(), finding(fingerprint="fp-99999999", deterministic=False)], target="demo-shop", env=env)
    assert (first.created, first.existing) == (1, 0)  # judgement calls are not turned into tests
    file = tmp_path / "found" / "demo-shop" / "test_fp_1a2b3c4d.py"
    assert first.tests[0].file == "found/demo-shop/test_fp_1a2b3c4d.py"
    file.write_text("# reviewed by a person\n" + file.read_text(encoding="utf-8"), encoding="utf-8")
    again = harvest_findings(findings=[finding()], target="demo-shop", env=env)
    assert (again.created, again.existing) == (0, 1)
    assert file.read_text(encoding="utf-8").startswith("# reviewed by a person")
