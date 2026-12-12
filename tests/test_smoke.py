"""Smoke test — does the program run at all, start to finish, without crashing?

It runs code/project.py the same way you would from a terminal. Add a test like
this for each program in your project (for a Streamlit app, see
streamlit.testing.v1.AppTest).
"""

import subprocess
import sys


def test_project_runs():
    result = subprocess.run(
        [sys.executable, "code/project.py"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "HELLO FROM MY IST356 PROJECT!" in result.stdout
