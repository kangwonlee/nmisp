# ref : Francesco Mosconi, Travis + Anaconda + Jupyter, https://github.com/ghego/travis_anaconda_jupyter
import os
import pathlib
import subprocess
import sys
import time

import pytest

file_path = pathlib.Path(__file__).absolute()
test_folder_path = file_path.parent.absolute()

sys.path.insert(0, str(test_folder_path))

import ipynb_list

# The slowest notebook takes about 100 s on GitHub Actions (2026-12).
# One cell may not take longer than this, nor may a whole notebook.
TIME_LIMIT_SEC = 300


def _exec_notebook(path, tmp_path):
    """
    Run the ipynb file of path
    Raise exception if any error
    """
    # http://nbconvert.readthedocs.io/en/latest/execute_api.html
    # ijstokes et al, Command line execution of a jupyter notebook fails in default Anaconda 4.1, https://github.com/Anaconda-Platform/nb_conda_kernels/issues/34
    # obtain a temporary filename
    # https://docs.python.org/3/library/tempfile.html
    # https://docs.pytest.org/en/7.1.x/how-to/tmp_path.html

    tmp_ipynb = (tmp_path / pathlib.Path(path).name).absolute()
    args = (
        sys.executable, str(test_folder_path / "run_nbconvert.py"), # nbconvert, without the slider stall
        "--to", "notebook", # conver to another ipynb file
        "--execute", # run while convering
        f"--ExecutePreprocessor.timeout={TIME_LIMIT_SEC}",
        "--ExecutePreprocessor.kernel_name=python",
        "--output", str(tmp_ipynb), # output file name
        path    # input file name
    )
    # run the command above
    # and raise an exception if error
    # Keras downloads straight into one shared file without a lock, so two
    # notebooks running at the same time can read each other's partial file.
    env = {**os.environ, 'KERAS_HOME': str(tmp_path / 'keras')}
    _run_with_kernel_start_retry(args, cwd=path.parent.absolute(), env=env)


# Parallel workers (pytest-xdist) occasionally race for the same ZMQ port
# when starting a kernel; the notebook then fails before any cell runs.
# Retry ONLY that startup failure; a failing cell is never retried.
KERNEL_START_FAILURE_MARKERS = (
    "Kernel died before replying to kernel_info",
)
KERNEL_START_ATTEMPTS = 3


def _is_kernel_start_failure(stderr):
    if "CellExecutionError" in stderr:
        return False
    return any(marker in stderr for marker in KERNEL_START_FAILURE_MARKERS)


def _check_time_limit(elapsed_sec):
    """
    Fail a notebook that finished without an error but far too late

    50_Attractors once waited 1,000 s for a reply that had already arrived,
    and still passed (#534).
    """
    assert elapsed_sec < TIME_LIMIT_SEC, (
        f"The notebook ran without an error but took {elapsed_sec:.0f} s"
        f" (limit {TIME_LIMIT_SEC} s)."
    )


def _run_with_kernel_start_retry(
        args, cwd, attempts=KERNEL_START_ATTEMPTS, env=None):
    for attempt in range(1, attempts + 1):
        start = time.monotonic()
        result = subprocess.run(
            args, cwd=cwd, env=env, stderr=subprocess.PIPE, text=True,
        )
        sys.stderr.write(result.stderr)
        if result.returncode == 0:
            _check_time_limit(time.monotonic() - start)
            return
        if attempt < attempts and _is_kernel_start_failure(result.stderr):
            print(
                f"kernel failed to start (attempt {attempt}/{attempts});"
                " retrying",
                file=sys.stderr,
            )
            continue
        raise subprocess.CalledProcessError(
            result.returncode, args, stderr=result.stderr,
        )


# https://docs.pytest.org/en/latest/example/parametrize.html
@pytest.mark.parametrize(
    "filename", ipynb_list.get_filename_tuple(
        os.path.abspath(
            os.environ.get('TEST_IPYNB_FOLDER', '')
        )
    ),
)
def test_ipynb_file(filename, tmp_path):
    print('test() : %s' % filename)
    assert os.path.exists(filename), f"File Not Found {filename}"
    _exec_notebook(pathlib.Path(filename), tmp_path)


if "__main__" == __name__:
    pytest.main(['-n', 'auto', __file__])
