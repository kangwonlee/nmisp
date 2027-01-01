"""
Functions that the lesson text names in backticks, such as `numpy.isclose()`.

The notebooks run in CI, so a wrong name in a code cell fails there. Nothing ran
the names in the text: a misspelled one stayed until a student tried it.
"""
import importlib
import re

from typing import Dict, List

import pytest

from tests.test_links_to_own_files import FILES, REPO, get_markdown


# The first part of a name, and the module it stands for
MODULES = {
    'np': 'numpy', 'numpy': 'numpy',
    'plt': 'matplotlib.pyplot', 'matplotlib': 'matplotlib',
    'pd': 'pandas', 'pandas': 'pandas',
    'scipy': 'scipy',
    'sympy': 'sympy',
    'math': 'math', 'cmath': 'cmath', 'random': 'random', 'time': 'time',
    'itertools': 'itertools', 'functools': 'functools',
    'os': 'os', 'pathlib': 'pathlib',
}

# Mistakes in the lesson text that wait for their correction.
# After correcting the text, remove the line here.
KNOWN = {
    'numpy.close': '00_introduction/10_floating_point.ipynb',   # numpy.isclose
    'sympy.Polynomial': '35_sympy/10_sympy.ipynb',              # sympy.Poly
}

CODE_BLOCK = re.compile(r'```.*?```', re.DOTALL)
CODE_SPAN = re.compile(r'`([^`\n]+)`')
# a.b or a.b.c ; not a part of a path or of a longer name
DOTTED_NAME = re.compile(r'(?<![\w./])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)')


def get_names(text:str) -> List[str]:
    """Names in `code spans` of the text that start with one of MODULES."""
    return [
        name
        for span in CODE_SPAN.findall(CODE_BLOCK.sub('', text))
        for name in DOTTED_NAME.findall(span)
        if name.split('.')[0] in MODULES
    ]


def is_available(name:str) -> bool:
    """Can we reach the name, importing submodules on the way?"""
    first, *rest = name.split('.')
    path = MODULES[first]
    found = importlib.import_module(path)

    for part in rest:
        path += '.' + part
        if not hasattr(found, part):
            try:
                importlib.import_module(path)
            except ModuleNotFoundError:
                return False
        found = getattr(found, part)

    return True


def get_files_of_names() -> Dict[str, List[str]]:
    result = {}
    for path in FILES:
        for name in get_names(get_markdown(path)):
            files = result.setdefault(name, [])
            relative = path.relative_to(REPO).as_posix()
            if relative not in files:
                files.append(relative)
    return result


FILES_OF_NAMES = get_files_of_names()


def test_found_names():
    # if the search breaks, the test below would have nothing to check
    assert 20 < len(FILES_OF_NAMES)


@pytest.mark.parametrize('name', sorted(FILES_OF_NAMES))
def test_name_in_text_exists(name):
    files = [file for file in FILES_OF_NAMES[name] if KNOWN.get(name) != file]
    if not files:
        pytest.xfail(f'known mistake in {KNOWN[name]}')
    assert is_available(name), f'{name} does not exist : {files}'


@pytest.mark.parametrize('name, file', sorted(KNOWN.items()))
def test_known_mistake_is_still_there(name, file):
    assert file in FILES_OF_NAMES.get(name, []), (
        f'{name} is no longer in {file} : please remove it from KNOWN'
    )


@pytest.mark.parametrize('text, expected', (
    ('use `numpy.isclose()` here', ['numpy.isclose']),
    ('`y = np.sin(x) + np.cos(x)`', ['np.sin', 'np.cos']),
    ('`scipy.integrate.solve_ivp`', ['scipy.integrate.solve_ivp']),
    ('numpy.close() without backticks', []),
    ('`a.b()` and `my_math.sin()`', []),
    ('`docs/numpy.org/index.html`', []),
    ('```\nnumpy.close()\n```', []),
))
def test_get_names(text, expected):
    assert get_names(text) == expected


@pytest.mark.parametrize('name, expected', (
    ('numpy.isclose', True),
    ('numpy.close', False),
    ('np.linalg.norm', True),
    ('scipy.integrate.solve_ivp', True),    # the submodule needs an import
    ('scipy.integrate.no_such_name', False),
    ('plt.plot', True),
))
def test_is_available(name, expected):
    assert is_available(name) is expected
