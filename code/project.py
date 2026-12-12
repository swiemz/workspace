"""An example module — replace it with your own project code.

It shows the pattern used in the assignments: small functions that are easy
to test, plus a main block so you can also run the file as a program:

    python code/project.py
"""


def word_count(text: str) -> int:
    """Return the number of words in text."""
    return len(text.split())


def shout(text: str) -> str:
    """Return text in upper case with an exclamation point."""
    return text.strip().upper() + "!"


if __name__ == "__main__":
    message = "hello from my ist356 project"
    print(shout(message))
    print(f"That message has {word_count(message)} words.")
