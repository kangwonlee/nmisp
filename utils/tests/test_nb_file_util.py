import pathlib
import shutil
import tempfile
import unittest

import nb_file_util as nbutils

null = dir(nbutils)


class TestNotebookFileUtil(unittest.TestCase):
    def setUp(self):
        self.input_file_name = pathlib.Path(__file__).parent.absolute() / 'sample.ipynb'
        assert self.input_file_name.exists(), self.input_file_name
        self.file_processor = nbutils.FileProcessor(self.input_file_name)

    def test_use_default_filename_if_missing(self):
        assert pathlib.Path(self.file_processor.use_default_filename_if_missing(None)).exists()

    def test_sample_ipynb(self):
        # nbconvert writes its result next to the input file, so run a copy
        with tempfile.TemporaryDirectory() as folder:
            copy = pathlib.Path(shutil.copy(self.input_file_name, folder))

            # should run without an exception
            nbutils.FileProcessor(copy).execute()

            executed = self.file_processor.read_file(copy.with_suffix('.nbconvert.ipynb'))

        code_cells = [cell for cell in executed['cells'] if cell['cell_type'] == 'code']
        self.assertTrue(code_cells)
        self.assertTrue(all(cell['execution_count'] for cell in code_cells))

    def test_read_notebook(self):
        result = self.file_processor.read_file()
        self.assertIn('cells', result)
        self.assertIn('nbformat', result)
        self.assertIn('nbformat_minor', result)

    def test_process_nb_node_reads_the_file_if_not_yet_read(self):
        class CellTypeReader(nbutils.CellProcessorBase):
            def process_cell(self):
                return self.cell['cell_type']

        processor = nbutils.FileProcessor(self.input_file_name, CellTypeReader())

        result = processor.process_nb_node()

        self.assertTrue(result)
        self.assertEqual(processor.process_nb_file()['result'], result)


if __name__ == '__main__':
    unittest.main()
    # finished running
