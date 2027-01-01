"""
Jupyter notebook could be good for educational purpose.
Before release in class, output generated during testing and execution number need to be removed.

========
Examples
========

% python utils/ipynb_remove_output.py 50_ode/10_Forward_Euler.ipynb
% python utils/ipynb_remove_output.py first.ipynb second.ipynb

"""

import argparse
import os
import pathlib
import sys

# To enable importing within and out of the package
sys.path.append(os.path.dirname(__file__))

import nb_file_util as fu


# Use this module to read or write notebook files as particular nbformat versions.


class CellProcessorDeleteOutput(fu.CellProcessorBase):
    def process_cell(self):
        self.remove_cell_output()


def main(argv:list) -> None:
    parser = argparse.ArgumentParser(description="Remove saved outputs from notebook files, in place")
    parser.add_argument("notebooks", nargs="+", type=pathlib.Path, help="path to an .ipynb file")
    args = parser.parse_args(argv)

    # check every path before changing any file
    missing = [str(path) for path in args.notebooks if not path.is_file()]
    if missing:
        parser.error(f"not a file : {', '.join(missing)}")

    for path in args.notebooks:
        fu.FileProcessor(path, CellProcessorDeleteOutput()).process_nb_file(b_write_file=True)


if __name__ == '__main__':
    main(sys.argv[1:])
