import json
import os
import pathlib
import sys
import tempfile
import unittest

import nbformat
import pytest


sys.path.insert(0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__), os.pardir
        )
    )
)


import end_with_two_returns as tr


class TestFile(unittest.TestCase):
    def setUp(self):
        self.fp = open(
            os.path.join(
                os.path.dirname(__file__),
                'sample.ipynb'
            ),
            encoding = 'utf-8'
        )

        self.nb = nbformat.read(self.fp, nbformat.NO_CONVERT)

        self.fp.seek(0)

        self.cell = self.nb['cells'][0]
        self.cell_src_strip = self.cell.source.strip()

    def tearDown(self):
        del self.cell_src_strip
        del self.cell
        del self.nb
        self.fp.close()

    def test_gen_cells(self):
        for cell in tr.gen_cells(self.fp):
            self.assertIsInstance(cell, nbformat.notebooknode.NotebookNode)

    def test_get_source_from_cell(self):
        cell = self.cell
        source = tr.get_source_from_cell(cell)
        self.assertIsInstance(source, str)

    def test_process_cell_no_return(self):
        cell = nbformat.notebooknode.NotebookNode(self.cell)
        cell.source = self.cell_src_strip
        expected = self.cell_src_strip + '\n\n'

        result = tr.process_cell(cell)

        self.assertEqual(expected, result.source,)

    def test_process_cell_one_return(self):
        cell = nbformat.notebooknode.NotebookNode(self.cell)
        cell.source = self.cell_src_strip + '\n'
        expected = self.cell_src_strip + '\n\n'

        result = tr.process_cell(cell)

        self.assertEqual(expected, result.source,)

    def test_process_cell_two_returns(self):
        cell = nbformat.notebooknode.NotebookNode(self.cell)
        cell.source = self.cell_src_strip + '\n\n'
        expected = cell.source.strip() + '\n\n'

        result = tr.process_cell(cell)

        self.assertEqual(expected, result.source,)


class TestCell(unittest.TestCase):
    def test_add_two_returns_if_missing_two_returns(self):
        source_ending_with_two_returns = 'abc\n\n'

        result = tr.add_two_returns_if_missing(source_ending_with_two_returns)

        self.assertEqual(source_ending_with_two_returns, result,)

    def test_add_two_returns_if_missing_one_return(self):
        source_ending_with_one_return = 'abc\n'

        result = tr.add_two_returns_if_missing(source_ending_with_one_return)

        self.assertEqual(source_ending_with_one_return + '\n', result,)

    def test_add_two_returns_if_missing_no_return(self):
        source_ending_without_return = 'abc'

        result = tr.add_two_returns_if_missing(source_ending_without_return)

        self.assertEqual(source_ending_without_return + '\n\n', result,)


class TestWritingFile(unittest.TestCase):
    def setUp(self):
        self.test_file_path = pathlib.Path(__file__)
        self.test_folder_path = self.test_file_path.parent.absolute()
        assert self.test_folder_path.exists(), self.test_folder_path
        assert self.test_folder_path.is_dir()

        self.input_file_path = self.test_folder_path / 'sample.ipynb'
        assert self.input_file_path.exists(), self.input_file_path
        assert self.input_file_path.is_file()

    @staticmethod
    def same_length(seq_0, seq_1):
        return len(seq_0) == len(seq_1)

    @staticmethod
    def second_one_is_longer_by_one(seq_0, seq_1):
        return (len(seq_0)+1) == len(seq_1)

    @staticmethod
    def last_one_source_is_empty(seq):
        return "" == seq[-1].source

    @staticmethod
    def last_one_source_is_whitespace_only(seq):
        return "" == seq[-1].source.strip()

    def test_process_file(self):
        # function under test
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = pathlib.Path(tmpdir)

            output_path = tmppath / self.input_file_path.name
            assert not output_path.exists()

            tr.process_file(self.input_file_path, output_path)

            nb_input = nbformat.read(self.input_file_path, nbformat.NO_CONVERT)
            nb_output = nbformat.read(output_path, nbformat.NO_CONVERT)

            self.assertGreater(len(nb_input['cells']), 0)

            if self.same_length(nb_input['cells'], nb_output['cells']):
                self.assertFalse(nb_input['cells'][-1].source)
                self.assertFalse(nb_output['cells'][-1].source)
            elif self.second_one_is_longer_by_one(nb_input['cells'], nb_output['cells']):
                self.assertTrue(nb_input['cells'][-1].source)
                self.assertFalse(nb_output['cells'][-1].source)
            else:
                raise NotImplementedError

            for in_cell, out_cell in zip(nb_input['cells'], nb_output['cells']):
                self.assertEqual(
                    in_cell.source.strip() + '\n\n',
                    out_cell.source
                )


@pytest.mark.parametrize('minor', [4, 5])
@pytest.mark.parametrize('sources', [[], ['a = 1']])
def test_process_file__writes_valid_notebook(tmp_path, sources, minor):
    path = tmp_path / 'sample.ipynb'
    cells = [nbformat.v4.new_code_cell(source) for source in sources]
    if minor < 5:
        for cell in cells:
            del cell['id']
    nb = nbformat.v4.new_notebook(cells=cells, nbformat_minor=minor)
    nbformat.write(nb, path)

    tr.process_file(path)

    # Read as plain JSON : nbformat.read() may repair the notebook
    result = json.loads(path.read_text(encoding='utf-8'))
    nbformat.validate(result)
    assert [source + '\n\n' for source in sources] + [''] == [
        ''.join(cell['source']) for cell in result['cells']
    ]
    assert all(('id' in cell) == (5 <= minor) for cell in result['cells'])


@pytest.fixture
def notebooks(tmp_path):
    """
    Two notebooks in folder a and one in folder b
    """
    paths = [tmp_path / name for name in ('a/first.ipynb', 'a/second.ipynb', 'b/third.ipynb')]
    for path in paths:
        path.parent.mkdir(exist_ok=True)
        nbformat.write(nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell('x = 1')]), path)
    return paths


def get_changed(paths) -> list:
    return [path.name for path in paths if 'x = 1\n\n' == nbformat.read(path, 4).cells[0].source]


@pytest.mark.parametrize('args, expected', [
    (['a/second.ipynb'], ['second.ipynb']),
    (['a'], ['first.ipynb', 'second.ipynb']),
    (['.'], ['first.ipynb', 'second.ipynb', 'third.ipynb']),
    (['a/first.ipynb', 'b'], ['first.ipynb', 'third.ipynb']),
])
def test_main__processes_what_is_given(tmp_path, monkeypatch, notebooks, args, expected):
    monkeypatch.chdir(tmp_path)

    tr.main(args)

    assert expected == get_changed(notebooks)


def test_main__processes_a_notebook_once(tmp_path, monkeypatch, capsys, notebooks):
    monkeypatch.chdir(tmp_path)

    tr.main(['a/first.ipynb', 'a', '.'])

    assert len(notebooks) == capsys.readouterr().out.count('processing ')


@pytest.mark.parametrize('wrong', ['missing', 'empty', 'note.txt'])
def test_main__wrong_path_stops_before_any_change(tmp_path, monkeypatch, capsys, notebooks, wrong):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'empty').mkdir()
    (tmp_path / 'note.txt').write_text('not a notebook')

    with pytest.raises(SystemExit) as e:
        tr.main(['a', wrong])

    assert 2 == e.value.code
    assert wrong in capsys.readouterr().err
    assert [] == get_changed(notebooks)


def test_main__without_argument_visits_the_repository(monkeypatch):
    processed = []
    monkeypatch.setattr(tr, 'process_file', processed.append)

    tr.main([])

    assert list(tr.gen_ipynb_files_above()) == processed
    assert processed


if "__main__" == __name__:
    unittest.main()
