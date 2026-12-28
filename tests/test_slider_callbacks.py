"""
Move the sliders of the lesson notebooks.

test_nb.py runs each cell once. With `CI` set, the notebooks also draw one
static figure instead of showing a slider. So an error that appears only when
a reader moves a slider would go unnoticed (issue #441).

Here `ipywidgets.interact()` is replaced with a function that only records the
callback and its sliders. After ALL cells have run, each callback is called with
each slider at its minimum, middle, and maximum. Calling them at the end also
finds a callback that uses a global variable overwritten by a later cell.
"""
import json
import os
import pathlib
import re
import sys

import nbformat
import pytest


test_folder_path = pathlib.Path(__file__).parent.absolute()
sys.path.insert(0, str(test_folder_path))

import ipynb_list
import test_nb


INTERACT_CALL = re.compile(r'^\s*(?:\w+\.)*interact\(', re.MULTILINE)

# First cell. The copy runs in a temporary folder, so go back to the original
# folder: some notebooks import .py files or read data next to them.
SETUP = '''
import os as _sc_os
import ipywidgets as _sc_widgets

_sc_os.chdir({folder})
_sc_ci = _sc_os.environ.get('CI')
_sc_recorded = []


def _sc_interact(callback, **sliders):
    _sc_recorded.append((callback, sliders))


# Plain stand-ins for the sliders. A real slider exchanges messages with the
# program that runs the notebook, and sometimes the run then stops forever.
class _ScIntSlider:
    def __init__(self, value=None, min=0, max=100, step=1, **options):
        assert min <= max and 0 < step, (min, max, step)
        self.min, self.max, self.step = min, max, step
        self.value = min if value is None else value
        assert min <= self.value <= max, (min, self.value, max)


class _ScFloatSlider(_ScIntSlider):
    def __init__(self, value=None, min=0.0, max=10.0, step=0.1, **options):
        super().__init__(value, min, max, step, **options)


_sc_widgets.interact = _sc_interact
_sc_widgets.IntSlider = _ScIntSlider
_sc_widgets.FloatSlider = _ScFloatSlider
'''

# Before and after the code of each slider cell: without `CI`, the notebook
# takes the path that readers see. Other cells keep `CI`, which makes some of
# them do less work.
BEFORE = "_sc_os.environ.pop('CI', None)\n"
AFTER = "\n_sc_os.environ.update({} if _sc_ci is None else {'CI': _sc_ci})"

# Last cell.
MOVE_SLIDERS = '''
import matplotlib.pyplot as _sc_plt

assert len(_sc_recorded) == {n_expected}, (
    f'expected {n_expected} interact() calls, but {{len(_sc_recorded)}} ran')


def _sc_positions(slider):
    n_steps = int((slider.max - slider.min) / slider.step + 1e-9)
    return [slider.min + k * slider.step for k in sorted({{0, n_steps // 2, n_steps}})]


for _sc_callback, _sc_sliders in _sc_recorded:
    _sc_start = {{name: s.value for name, s in _sc_sliders.items()}}
    for _sc_name, _sc_slider in _sc_sliders.items():
        for _sc_value in _sc_positions(_sc_slider):
            _sc_arg = {{**_sc_start, _sc_name: _sc_value}}
            try:
                _sc_callback(**_sc_arg)
            except Exception as _sc_error:
                raise AssertionError(
                    f'{{_sc_callback.__name__}} failed with {{_sc_arg}}'
                ) from _sc_error
            _sc_plt.close('all')
'''


def count_interact(nb):
    return sum(
        len(INTERACT_CALL.findall(cell.source))
        for cell in nb.cells if 'code' == cell.cell_type
    )


def has_slider(filename):
    text = pathlib.Path(filename).read_text(encoding='utf-8')
    return 'interact(' in text and 0 < count_interact(nbformat.reads(text, 4))


def add_slider_moves(nb, folder):
    """Return a copy of nb that moves its sliders after the last cell."""
    new_cell = nbformat.v4.new_code_cell
    cells = [new_cell(SETUP.format(folder=json.dumps(str(folder))))]
    for cell in nb.cells:
        if 'code' == cell.cell_type and INTERACT_CALL.search(cell.source):
            cells.append(new_cell(BEFORE + cell.source + AFTER))
        else:
            cells.append(cell)
    cells.append(new_cell(MOVE_SLIDERS.format(n_expected=count_interact(nb))))

    # new_code_cell() adds an id, which a 4.4 file must not have
    for cell in cells:
        cell.pop('id', None)
    return nbformat.from_dict({**nb, 'cells': cells})


def run_with_slider_moves(nb, folder, tmp_path, name='notebook.ipynb'):
    source = tmp_path / name
    nbformat.write(add_slider_moves(nb, folder), source)
    out_folder = tmp_path / 'out'
    out_folder.mkdir()
    test_nb._exec_notebook(source, out_folder)


SLIDER_NOTEBOOKS = tuple(filter(
    has_slider,
    ipynb_list.get_filename_tuple(
        os.path.abspath(os.environ.get('TEST_IPYNB_FOLDER', ''))
    ),
))


def test_found_slider_notebooks():
    assert SLIDER_NOTEBOOKS, 'found no notebook with interact()'


@pytest.mark.parametrize("filename", SLIDER_NOTEBOOKS)
def test_slider_callbacks(filename, tmp_path):
    path = pathlib.Path(filename)
    run_with_slider_moves(
        nbformat.read(path, 4), path.parent, tmp_path, name=path.name)


def test_overwritten_global_is_found(tmp_path):
    """The kind of error that issue #441 describes must fail."""
    nb = nbformat.v4.new_notebook(cells=[
        nbformat.v4.new_code_cell(source) for source in (
            'from ipywidgets import interact, IntSlider\n'
            'data = [1, 2, 3]\n'
            'def show(step):\n'
            '    return data[step]\n'
            'interact(show, step=IntSlider(min=0, max=2))',
            'data = []',
        )
    ])
    with pytest.raises(Exception) as info:
        run_with_slider_moves(nb, tmp_path, tmp_path)
    assert "show failed with {'step': 0}" in info.value.stderr
