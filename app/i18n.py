"""Preserve spoken language while normalising decimal numerals for maths."""

import unicodedata


def digits(text):
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
