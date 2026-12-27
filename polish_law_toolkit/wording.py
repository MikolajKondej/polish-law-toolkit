"""When two readings of a provision are the same wording.

The same provision is read from a PDF for every text of an act, and two
readings of one wording do not always agree letter for letter: a text prints
"(uchylony)." where the next prints "(uchylony)" because the neighbouring item
changed, a line break leaves a space doubled or a soft hyphen behind.  Compared
byte for byte, each such difference became a new wording in the history of the
provision - and when a later text read it the first way again, the history ran
A, B, A: a version that never existed.  The receiving system built its
versions out of exactly these digests.

`wording_key` is what the comparison is made on.  It never replaces the text
that is stored or shown - only what two texts are compared by.  Telling a
compound from a broken word stays the reader's job (`pdf.notes.join_wrapped`).
"""

from __future__ import annotations

import re

_NOT_ALNUM_RE = re.compile(r"[\W_]+")


def wording_key(text: str | None) -> str:
    """The text as it is compared: only its letters and digits.

    Two readings of one wording differ in what is not a word: "(uchylony)." and
    "(uchylony)", "23 %" and "23%", a doubled hyphen in "celno--skarbowy", where
    a line broke.  Taking everything that is neither a letter nor a digit out of
    the comparison makes each of those the same wording, at the price that a
    change made only to punctuation is not seen as a new wording; no change of wording
    reads that way without a word beside it.  Letter case stays: "Minister" and
    "minister" are not one wording.
    """
    return _NOT_ALNUM_RE.sub("", text or "")


def same_wording(a: str | None, b: str | None) -> bool:
    return wording_key(a) == wording_key(b)
