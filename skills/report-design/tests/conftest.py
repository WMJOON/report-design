"""pytest entry for the script-style tests: each tests/test_*.py ends with sys.exit, so it is not imported but run in its
own process as one test item; a non-zero exit fails it with the script's output."""
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


class ScriptItem(pytest.Item):
    def runtest(self):
        r = subprocess.run([sys.executable, str(self.path)], capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise AssertionError(f"{self.path.name} exited with {r.returncode}\n{r.stdout}{r.stderr}")

    def repr_failure(self, excinfo):
        return str(excinfo.value)

    def reportinfo(self):
        return self.path, None, self.path.name


class ScriptFile(pytest.File):
    def collect(self):
        yield ScriptItem.from_parent(self, name="script")


def pytest_pycollect_makemodule(module_path, parent):
    if module_path.parent == HERE:
        return ScriptFile.from_parent(parent, path=module_path)
