"""The first tutorial's texts in every language (viewer/tutorial_text.py). Run with:  python -m pytest tests"""

import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from viewer.tutorial_text import LANGUAGES, RIGHT_TO_LEFT, TEXTS, text

CODES = [code for code, _ in LANGUAGES]


def placeholders(template):
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def test_twelve_languages_each_with_a_table():
    assert len(CODES) == 12 and len(set(CODES)) == 12
    assert set(CODES) == set(TEXTS) and CODES[0] == "en"
    assert RIGHT_TO_LEFT <= set(CODES)


@pytest.mark.parametrize("code", CODES)
def test_every_text_is_there_with_the_same_placeholders(code):
    english = TEXTS["en"]
    assert set(TEXTS[code]) == set(english), set(english) ^ set(TEXTS[code])
    for key, template in TEXTS[code].items():
        assert template.strip(), key
        assert placeholders(template) == placeholders(english[key]), (code, key)
        assert template.count("<b>") == template.count("</b>"), (code, key)


def test_filling_in_and_falling_back():
    assert text("de", "step", n=3, total=12) == "Schritt 3 von 12"
    assert text("xx", "continue") == "Continue"  # an unknown language: English
    assert "⌘" in text("ru", "align_body", command="⌘")
