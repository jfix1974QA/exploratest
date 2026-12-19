import ast
from pathlib import Path

from exploratest.harvest import around_test_source, around_tests, harvest_findings, neighbour_values, regression_test_source, step_code
from exploratest.models import Back, Fill, Finding, Step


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
    assert first.tests[0].around_file == "found/demo-shop/test_fp_1a2b3c4d_around.py" and first.tests[0].around == 3
    assert again.tests[0].around == 0 and again.around_created == 0  # the around file is not overwritten either


def test_neighbouring_values_sit_either_side_of_the_one_that_triggered_the_bug() -> None:
    assert neighbour_values("999999") == ["999998", "1000000", "0", "-1"]
    assert neighbour_values("1") == ["0", "2", "-1", "100"]
    assert neighbour_values("2.50") == ["2.49", "2.51", "0", "-0.01"]
    assert neighbour_values("SAVE10") == ["save10", " SAVE10 ", "SAVE10SAVE10", ""]


def test_tests_around_a_bug_vary_the_value_that_triggered_it_and_the_state_around_it() -> None:
    qty = 'page.get_by_role("main").get_by_role("spinbutton", name="Quantity", exact=True)'
    steps = [
        Step(
            index=1,
            action=Fill(ref=1, value="2", reason="valid value so the flow can continue"),
            code=f'{qty}.fill("2")',
            url_before="http://x/cart",
            url_after="http://x/cart",
        ),
        Step(
            index=2,
            action=Fill(ref=1, value="999999", reason="boundary"),
            code=f'{qty}.fill("999999")',
            url_before="http://x/cart",
            url_after="http://x/cart",
        ),
        step('page.get_by_role("button", name="Update", exact=True).click()', index=3),
    ]
    f = finding(steps=steps, oracle="http-5xx", rule="POST 500")
    tests = around_tests(f)
    assert [t[0] for t in tests] == ["value_1", "value_2", "value_3", "value_4", "repeated", "refresh_and_back", "every_check"]
    assert tests[1][1] == 'Neighbouring value "1000000" in "Quantity" instead of "999999"'
    assert tests[1][3][0] == f'{qty}.fill("2")' and tests[1][3][1] == f'{qty}.fill("1000000")'  # only the trigger changes
    assert tests[4][3] == [*tests[6][3], "page.goto(BUG.start)", *tests[6][3]]
    assert tests[6][2] == "all" and all(t[2] == "bug" for t in tests[:6])

    src = around_test_source(f, "demo-shop", run="r1")
    ast.parse(src)
    assert src.count("@pytest.mark.bug(") == 7 and 'around="Neighbouring value' in src
    assert 'with around_replay(BUG, "The same steps with every check watching", watch="all") as page:' in src


def test_a_bug_found_on_the_first_page_gets_refresh_and_every_check_tests() -> None:
    src = around_test_source(finding(steps=[]), "demo-shop")
    ast.parse(src)
    assert [t[0] for t in around_tests(finding(steps=[]))] == ["refresh_and_back", "every_check"]
