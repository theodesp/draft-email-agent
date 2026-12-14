from pathlib import Path

README = (Path(__file__).resolve().parent.parent / "README.md").read_text()


def test_readme_states_that_the_scope_still_allows_sending():
    assert "still allows sending" in README


def test_readme_states_that_the_protection_is_the_guard_and_its_test():
    assert "protection is the code guard and its test" in README


def test_readme_states_that_your_own_service_skips_the_http_layer():
    assert "skips the HTTP layer" in README
