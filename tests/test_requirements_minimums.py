"""requirements.txt must accept the package versions that CI tests against.

The minimums there once rose above what Google Colab ships, so
`pip install -r requirements.txt` would have replaced Colab's own packages.
"""
import pathlib
import re

from typing import Dict

import pytest

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


TESTS = pathlib.Path(__file__).absolute().parent
MINIMUMS = TESTS.parent / 'requirements.txt'
TESTED = sorted(TESTS.glob('requirements.colab.[0-9]*.txt')) \
    + sorted(TESTS.glob('environment.[0-9]*.yml'))


def get_pins(path: pathlib.Path) -> Dict[str, str]:
    """Exact pins of a pip file (`a==1.0`) or a conda file (`- a==1.0`)"""
    pins = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        found = re.match(r'\s*(?:-\s+)?([\w.-]+)\s*==\s*([\w.+!-]+)', line)
        if found:
            pins[canonicalize_name(found[1])] = found[2]
    return pins


def get_minimums() -> Dict[str, Requirement]:
    result = {}
    for line in MINIMUMS.read_text(encoding='utf-8').splitlines():
        text = line.split('#')[0].strip()
        if text:
            requirement = Requirement(text)
            result[canonicalize_name(requirement.name)] = requirement
    return result


def test_found_both_kinds_of_tested_files():
    assert {path.suffix for path in TESTED} == {'.txt', '.yml'}


@pytest.mark.parametrize('path', TESTED, ids=lambda path: path.name)
def test_minimums_accept_tested_versions(path: pathlib.Path):
    pins = get_pins(path)
    minimums = get_minimums()

    common = pins.keys() & minimums.keys()
    # guard against comparing nothing
    assert {'numpy', 'scipy', 'sympy'} <= common

    too_new = [
        f'{minimums[name]} rejects {pins[name]}'
        for name in sorted(common)
        if not minimums[name].specifier.contains(pins[name], prereleases=True)
    ]
    assert not too_new, f'{MINIMUMS.name} vs {path.name}: {too_new}'
