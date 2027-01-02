import json
import pathlib
import sys
import tempfile
import unittest
import unittest.mock
import urllib.parse as up
import warnings

import nbformat


acb_folder = pathlib.Path(__file__).parent.parent.absolute()
assert acb_folder.exists(), acb_folder
assert acb_folder.is_dir()
assert (acb_folder / "add_colab_main_buttons.py").exists(), acb_folder


sys.path.insert(0,
    str(acb_folder)
)


import add_colab_main_buttons as acb


class TestAddColabMainButtons(unittest.TestCase):
    def setUp(self) -> None:
        self.without_button_filename = "test_add_colab_main_buttons_without_button.ipynb"

        self.without_button_folder = pathlib.Path(__file__).parent.absolute()
        assert self.without_button_folder.exists(), self.without_button_folder
        assert self.without_button_folder.is_dir()

        self.without_button_full_path = self.without_button_folder / self.without_button_filename
        assert self.without_button_full_path.exists(), self.without_button_full_path
        assert self.without_button_full_path.is_file()

        self.with_button_filename = "test_add_colab_main_buttons_with_button.ipynb"
        self.with_button_folder = pathlib.Path(__file__).parent.absolute()
        assert self.with_button_folder.exists(), self.with_button_folder
        assert self.with_button_folder.is_dir()

        self.with_button_full_path = self.with_button_folder / self.with_button_filename
        assert self.with_button_full_path.exists(), self.with_button_full_path
        assert self.with_button_full_path.is_file()

        self.button_cell = nbformat.read(self.with_button_full_path, nbformat.NO_CONVERT)["cells"][0]
        self.second_code_cell = nbformat.read(self.without_button_full_path, nbformat.NO_CONVERT)["cells"][-1]

    def test__self_button_cell__markdown(self):
        self.assertEqual(self.button_cell["cell_type"], "markdown")

    def test__self_second_code_cell__code(self):
        self.assertEqual(self.button_cell["cell_type"], "markdown")
        self.assertEqual(self.second_code_cell["cell_type"], "code")

    def test_temp_files_have_cells(self):
        nb_without = nbformat.read(self.without_button_full_path, nbformat.NO_CONVERT)
        assert "cells" in nb_without

        nb_with = nbformat.read(self.with_button_full_path, nbformat.NO_CONVERT)
        assert "cells" in nb_with

    def test_is_markdown__button_cell(self):
        result = acb.is_markdown(self.button_cell)
        self.assertTrue(result, msg=self.button_cell)

    def test_metadata_correct__button_cell(self):
        result = acb.metadata_correct(self.button_cell)
        self.assertTrue(result, msg=self.button_cell)

    def test_get_proj_root(self):
        result = acb.get_proj_root()
        assert result.exists(), result
        assert result.is_dir()

        assert (result/".gitignore").exists(), result
        assert (result/"Ch02_Strain").exists() or (result/"00_introduction").exists(), result

    def test_get_rel_path(self):
        result = acb.get_rel_path(self.with_button_full_path)
        self.assertEqual(
            acb.get_proj_root() / result,
            self.with_button_full_path
        )

    def test_get_colab_link(self):
        result = acb.get_colab_link(self.with_button_full_path)

        parsed = up.urlparse(result)
        assert parsed.scheme == "https"
        assert parsed.netloc == "colab.research.google.com"

        path_parts = tuple(parsed.path.split("/"))

        assert path_parts[0] == ""
        assert path_parts[1] == "github"
        assert path_parts[-1] == self.with_button_filename

    def test_get_colab_link__always_main(self):
        # whatever branch is checked out, the badge opens main
        result = acb.get_colab_link(self.with_button_full_path)
        path_parts = up.urlparse(result).path.split("/")
        # "", "github", owner, repo, "blob", branch, ...
        self.assertEqual(path_parts[4], "blob")
        self.assertEqual(path_parts[5], "main")

    def test_get_colab_button_cell(self):
        result = acb.get_colab_button_cell(self.with_button_full_path)
        self.assertEqual({**result, **self.button_cell}, self.button_cell)

    def test_has_button_img__button_cell(self):
        result = acb.has_button_img(self.button_cell)
        self.assertTrue(result)

    def test_has_button_img__code_cell(self):
        result = acb.has_button_img(self.second_code_cell)
        self.assertFalse(result)


class TestProcFile(unittest.TestCase):
    old_button = (
        '<a href="https://colab.research.google.com/github/a/b/blob/old/c.ipynb" target="_parent">'
        + acb.get_button_img_tag() + '</a>'
    )

    def process(self, *sources):
        """Run proc_file() twice on a notebook of markdown cells, return the sources after each run"""
        result = []

        # inside the repository, because the script asks git for the address of the button
        with tempfile.TemporaryDirectory(dir=pathlib.Path(__file__).parent) as folder:
            path = pathlib.Path(folder) / 'sample.ipynb'
            nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_markdown_cell(s) for s in sources])
            nbformat.write(nb, path)

            for _ in range(2):
                acb.proc_file(str(path))
                result.append([cell.source.strip() for cell in nbformat.read(path, nbformat.NO_CONVERT).cells])

            self.button = acb.get_colab_button_cell(str(path))['source']

        return result

    def check(self, sources, expected_after_button):
        first, second = self.process(*sources)
        self.assertEqual([self.button] + expected_after_button, first)
        # the second run has nothing to change
        self.assertEqual(first, second)

    def test_old_button_only(self):
        self.check([self.old_button, 'text'], ['text'])

    def test_text_after_button_is_kept(self):
        self.check([self.old_button + '\n\n# Title\nIntroduction', 'text'], ['# Title\nIntroduction', 'text'])

    def test_text_before_button_is_kept(self):
        self.check(['# Title\n\n' + self.old_button], ['# Title'])

    def test_button_without_link(self):
        self.check([acb.get_button_img_tag() + '\n# Title'], ['# Title'])

    def test_no_button(self):
        self.check(['# Title'], ['# Title'])

    def test_other_image(self):
        for image in ('<img alt="no address"/>', '<img src="a.png"/>'):
            with self.subTest(image=image):
                self.check([image], [image])

    def test_no_cell(self):
        self.check([], [])

    def test_new_and_old_format_with_cell_ids(self):
        # Jupyter saves format 4.5 with cell ids ; an older format does not allow ids,
        # but some tools write them anyway. The script removes the ids of both.
        for minor in (5, 4):
            with self.subTest(minor=minor):
                with tempfile.TemporaryDirectory(dir=pathlib.Path(__file__).parent) as folder:
                    path = pathlib.Path(folder) / 'sample.ipynb'
                    nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_markdown_cell('text')])
                    nb['nbformat_minor'] = minor
                    path.write_text(json.dumps(nb), encoding='utf-8')

                    # a missing id is only a warning in nbformat today: make it an error here
                    with warnings.catch_warnings():
                        warnings.filterwarnings('error', message='.*missing an id')
                        acb.proc_file(str(path))

                    written = json.loads(path.read_text(encoding='utf-8'))
                    self.assertEqual(4, written['nbformat_minor'])
                    self.assertEqual(2, len(written['cells']))
                    self.assertFalse(any('id' in cell for cell in written['cells']))
                    nbformat.validate(written)


class TestAddColabMainButtonsParseArgv(unittest.TestCase):
    def test_parse_argv__no_args(self):
        result = acb.parse_argv([])
        self.assertIsNone(result.file)
        self.assertEqual(result.directory, acb.get_proj_root())

    def test_parse_argv__one_file_arg(self):
        filename = "test.ipynb"
        result = acb.parse_argv(['dummy.py', "-f", "test.ipynb"])
        self.assertEqual(result.file, pathlib.Path(filename))

    def test_parse_argv__one_dir_arg(self):
        dirname = "test_folder"
        result = acb.parse_argv(['dummy.py', "-d", dirname])
        self.assertIsNone(result.file)
        self.assertEqual(result.directory, pathlib.Path(dirname))


class TestAddColabMainButtonsMain(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.folder = pathlib.Path(temp_dir.name)

        # main() must not touch the notebooks of this repository during the tests
        for name in ('proc_file', 'proc_dir'):
            patcher = unittest.mock.patch.object(acb, name)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def test_main__wrong_path_processes_nothing(self):
        for option in ('-f', '-d'):
            with self.subTest(option=option):
                with self.assertRaises(SystemExit) as raised:
                    acb.main(['dummy.py', option, str(self.folder / 'typo')])

                self.assertIn('typo', str(raised.exception.code))
                self.proc_file.assert_not_called()
                self.proc_dir.assert_not_called()

    def test_main__one_file(self):
        path = self.folder / 'lesson.ipynb'
        path.touch()

        acb.main(['dummy.py', '-f', str(path)])

        self.proc_file.assert_called_once_with(path)
        self.proc_dir.assert_not_called()

    def test_main__one_folder(self):
        acb.main(['dummy.py', '-d', str(self.folder)])

        self.proc_dir.assert_called_once_with(self.folder)
        self.proc_file.assert_not_called()

    def test_main__no_args(self):
        acb.main(['dummy.py'])

        self.proc_dir.assert_called_once_with(acb.get_proj_root())
        self.proc_file.assert_not_called()


if "__main__" == __name__:
    unittest.main()
