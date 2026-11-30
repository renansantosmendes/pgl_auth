"""Fail when the package changed but its version was not raised."""

import argparse
import subprocess
import sys
import tomllib
from pathlib import Path

PACKAGE_PREFIX = "src/pgl_auth/"
PYPROJECT_PATH = "pyproject.toml"


def parse_version(version: str) -> tuple[int, ...]:
    """Turn a numeric version such as ``0.4.10`` into a comparable tuple.

    Parameters
    ----------
    version : str
        Version with dot-separated numbers only.

    Returns
    -------
    tuple[int, ...]
        Numbers of the version, in order.

    Raises
    ------
    ValueError
        When a part of the version is not a whole number.

    Example
    -------
    >>> parse_version("0.4.10") > parse_version("0.4.9")
    True
    """
    return tuple(int(part) for part in version.split("."))


def package_changed(changed_files: list[str]) -> bool:
    """Tell whether any changed file belongs to the published package.

    Parameters
    ----------
    changed_files : list[str]
        Paths changed in the pull request, relative to the repository root.

    Returns
    -------
    bool
        True when at least one path is inside ``src/pgl_auth/``.
    """
    return any(path.startswith(PACKAGE_PREFIX) for path in changed_files)


def check_version_bump(
    changed_files: list[str],
    base_version: str,
    head_version: str,
) -> str | None:
    """Explain why the pull request must bump the version, if it must.

    Parameters
    ----------
    changed_files : list[str]
        Paths changed in the pull request.
    base_version : str
        Version declared in the target branch.
    head_version : str
        Version declared in the pull request.

    Returns
    -------
    str | None
        None when the check passes. Otherwise, a message that names both
        versions and says what to change.

    Example
    -------
    >>> message = check_version_bump(
    ...     ["src/pgl_auth/client.py"], "0.4.1", "0.4.1"
    ... )
    >>> message is not None
    True
    """
    if not package_changed(changed_files):
        return None
    if parse_version(head_version) > parse_version(base_version):
        return None
    return (
        f"The package changed but the version is still {head_version} "
        f"(target branch: {base_version}). Raise the version in "
        f"{PYPROJECT_PATH} before merging, so the publish workflow releases it."
    )


def read_base_version(base_ref: str) -> str:
    """Read the package version declared in a git reference.

    Parameters
    ----------
    base_ref : str
        Git reference of the target branch, such as ``origin/main``.

    Returns
    -------
    str
        Version declared in ``pyproject.toml`` at that reference.
    """
    pyproject = subprocess.run(
        ["git", "show", f"{base_ref}:{PYPROJECT_PATH}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return tomllib.loads(pyproject)["project"]["version"]


def read_head_version() -> str:
    """Read the package version declared in the working tree.

    Returns
    -------
    str
        Version declared in ``pyproject.toml``.
    """
    pyproject = Path(PYPROJECT_PATH).read_text(encoding="utf-8")
    return tomllib.loads(pyproject)["project"]["version"]


def changed_files_since(base_ref: str) -> list[str]:
    """List the files changed between the target branch and HEAD.

    Parameters
    ----------
    base_ref : str
        Git reference of the target branch.

    Returns
    -------
    list[str]
        Paths changed since the merge base.
    """
    output = subprocess.run(
        ["git", "diff", "--name-only", f"{base_ref}...HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [line for line in output.splitlines() if line]


def parse_arguments(arguments: list[str] | None) -> argparse.Namespace:
    """Read the command line options.

    Parameters
    ----------
    arguments : list[str] | None
        Arguments to parse. None reads ``sys.argv``.

    Returns
    -------
    argparse.Namespace
        Parsed options, with the target branch in ``base``.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base",
        default="origin/main",
        help="git reference of the target branch (default: origin/main)",
    )
    return parser.parse_args(arguments)


def main(arguments: list[str] | None = None) -> int:
    """Run the check and report the result.

    Parameters
    ----------
    arguments : list[str] | None
        Command line arguments. None reads ``sys.argv``.

    Returns
    -------
    int
        Exit code: 0 when the check passes, 1 when the version must be raised.
    """
    options = parse_arguments(arguments)
    changed = changed_files_since(options.base)
    if not package_changed(changed):
        print("No change under src/pgl_auth/. Version check skipped.")
        return 0
    base_version = read_base_version(options.base)
    head_version = read_head_version()
    message = check_version_bump(changed, base_version, head_version)
    if message is None:
        print(f"Version bumped: {base_version} -> {head_version}.")
        return 0
    print(f"::error::{message}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
