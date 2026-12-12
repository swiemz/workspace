# IST356 Project

This is an **empty project repository**. Fork it to start your IST356 project. It has the same development environment as the course repository and the assignments, so everything you used in class (Python, pandas, Streamlit, FastAPI, Playwright, Jupyter, pytest) is ready to go.

**Project details, requirements, what to turn in, and the rubric are in the syllabus:**
https://mafudge.github.io/ist356/syllabus.html#project

## Getting Started

1. Fork this repository to your own GitHub account.
2. Open your fork in a GitHub Codespace, or clone it and choose **Reopen in Container** in VS Code (you need Docker Desktop). It uses the same `mafudge/ist356` image as the course.
3. If your project needs a package the image doesn't have, add it to `requirements.txt`. It is installed when the container is created, or you can run `pip install -r requirements.txt` yourself.

## Folder Layout

| Folder / File | What goes there |
| --- | --- |
| `code/` | Your project's Python code. `code/project.py` is a small example; replace it with your own. |
| `tests/` | Your tests. `test_unit.py` and `test_smoke.py` are examples to copy. |
| `cache/` | Files your programs save, such as data you download and the output of each pipeline step. |
| `requirements.txt` | Any extra packages your project needs. |

## Running Your Code

These are the same launch configurations as the course repo. From the VS Code **Run and Debug** panel, open a file and choose:

- **Python Debugger: Current File** runs the open file as a Python program.
- **Streamlit Run: Current File** runs the open file as a Streamlit app.
- **FastAPI Run: Current File** runs the open file as a FastAPI app with auto-reload.

From a terminal, run the commands from the repository root:

```bash
python code/project.py
streamlit run code/your_app.py
```

## Running Tests

The tests work the same way as in the assignments. Use the **Testing** panel in VS Code, or run this from the repository root:

```bash
pytest tests
```

There are two kinds of example tests:

- **Unit tests** (`tests/test_unit.py`) check one function at a time on small inputs you can work out by hand.
- **Smoke tests** (`tests/test_smoke.py`) run a whole program and check that it finishes without crashing.

`conftest.py` makes the modules in `code/` importable from your tests (`from project import word_count`). It also runs every test from the repository root, so paths like `cache/data.csv` work the same in your tests and your programs.

## Your README

When you turn in your project, replace this file with your own `README.md`. See the syllabus for what it must include.
