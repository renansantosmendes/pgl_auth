"""Testes da verificação de versão nos pull requests."""

from __future__ import annotations

import pytest

from scripts.check_version_bump import (
    check_version_bump,
    package_changed,
    parse_version,
)


def test_parse_version_compares_numbers_not_text():
    assert parse_version("0.4.10") > parse_version("0.4.9")


def test_parse_version_rejects_non_numeric_parts():
    with pytest.raises(ValueError):
        parse_version("0.4.1rc1")


@pytest.mark.parametrize(
    "changed_files, expected",
    [
        (["src/pgl_auth/client.py"], True),
        (["src/pgl_auth/notice.py", "README.md"], True),
        (["README.md", "tests/test_client.py"], False),
        ([".github/workflows/publish.yml"], False),
        ([], False),
    ],
)
def test_package_changed_only_for_files_inside_the_package(
    changed_files, expected
):
    assert package_changed(changed_files) is expected


def test_docs_only_change_passes_without_a_version_bump():
    assert (
        check_version_bump(["README.md"], "0.4.1", "0.4.1") is None
    )


def test_package_change_with_a_higher_version_passes():
    assert (
        check_version_bump(["src/pgl_auth/client.py"], "0.4.1", "0.4.2")
        is None
    )


def test_package_change_with_the_same_version_fails_and_names_both():
    message = check_version_bump(
        ["src/pgl_auth/client.py"], "0.4.1", "0.4.1"
    )

    assert message is not None
    assert "0.4.1" in message
    assert "pyproject.toml" in message


def test_package_change_with_a_lower_version_fails():
    message = check_version_bump(
        ["src/pgl_auth/client.py"], "0.4.2", "0.4.1"
    )

    assert message is not None


def test_numeric_comparison_accepts_a_two_digit_minor_bump():
    assert (
        check_version_bump(["src/pgl_auth/client.py"], "0.4.9", "0.4.10")
        is None
    )
