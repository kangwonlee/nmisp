import pathlib
import subprocess
import sys
import types

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).absolute().parent))

import test_nb


class _Result:
    def __init__(self, returncode, stderr):
        self.returncode = returncode
        self.stderr = stderr


def _fake_run(results):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return results[len(calls) - 1]

    return run, calls


KERNEL_DIED = (
    "zmq.error.ZMQError: Address already in use\n"
    "RuntimeError: Kernel died before replying to kernel_info\n"
)
CELL_ERROR = "nbclient.exceptions.CellExecutionError: ...\n"


def test_retries_kernel_start_failure(monkeypatch):
    run, calls = _fake_run([_Result(1, KERNEL_DIED), _Result(0, "")])
    monkeypatch.setattr(subprocess, "run", run)
    test_nb._run_with_kernel_start_retry(["x"], cwd=".")
    assert len(calls) == 2


def test_cell_error_is_not_retried(monkeypatch):
    run, calls = _fake_run([_Result(1, CELL_ERROR), _Result(0, "")])
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(subprocess.CalledProcessError):
        test_nb._run_with_kernel_start_retry(["x"], cwd=".")
    assert len(calls) == 1


def test_gives_up_after_attempts(monkeypatch):
    run, calls = _fake_run([_Result(1, KERNEL_DIED)] * 3)
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(subprocess.CalledProcessError):
        test_nb._run_with_kernel_start_retry(["x"], cwd=".", attempts=3)
    assert len(calls) == 3


def test_cell_error_mentioning_kernel_text_is_not_retried():
    assert not test_nb._is_kernel_start_failure(CELL_ERROR + KERNEL_DIED)


def test_each_notebook_has_its_own_keras_folder(monkeypatch, tmp_path):
    folders = []

    def run(args, env, **kwargs):
        folders.append(env['KERAS_HOME'])
        return _Result(0, "")

    monkeypatch.setattr(subprocess, "run", run)
    for name in ('a', 'b'):
        test_nb._exec_notebook(tmp_path / f'{name}.ipynb', tmp_path / name)
    assert folders == [str(tmp_path / name / 'keras') for name in ('a', 'b')]


def test_slow_notebook_without_error_fails(monkeypatch):
    clock = iter((0, test_nb.TIME_LIMIT_SEC + 5))
    run, _ = _fake_run([_Result(0, "")])
    monkeypatch.setattr(test_nb.subprocess, "run", run)
    monkeypatch.setattr(
        test_nb, "time", types.SimpleNamespace(monotonic=lambda: next(clock))
    )
    with pytest.raises(AssertionError, match="took 305 s"):
        test_nb._run_with_kernel_start_retry(["x"], cwd=".")
