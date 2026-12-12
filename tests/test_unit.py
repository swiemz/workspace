"""Unit tests — each function on small inputs you can check by hand.

Write tests like these for the functions in your project.
"""

from project import shout, word_count


def test_word_count():
    assert word_count("one two three") == 3
    assert word_count("  extra   spaces  ") == 2


def test_word_count_empty():
    assert word_count("") == 0


def test_shout():
    assert shout("hello") == "HELLO!"
    assert shout("  trim me ") == "TRIM ME!"
