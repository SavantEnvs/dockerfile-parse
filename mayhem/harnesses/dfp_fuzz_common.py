#!/usr/bin/env python3
"""Shared plumbing for the dockerfile-parse Atheris harnesses (mayhem/harnesses/fuzz_*.py).

dockerfile_parse is imported from the source tree at /mayhem (the launcher puts it on PYTHONPATH),
never from an installed copy, so a patch to /mayhem/dockerfile_parse is what gets fuzzed.

The library documents no error contract for malformed Dockerfiles, but its code raises ValueError
(e.g. a `LABEL` word with no '='), KeyError (deleting an absent label/env/arg) and RuntimeError
(inconsistent stage counts, unknown anchors). Those are what a caller sees for bad input and are
swallowed in EXPECTED; any other exception (IndexError, TypeError, AttributeError, RecursionError,
...) escapes and is reported as a finding.
"""
import io
import sys

import atheris

with atheris.instrument_imports():
    from dockerfile_parse import DockerfileParser
    from dockerfile_parse.util import WordSplitter, extract_key_values, get_key_val_dictionary

EXPECTED = (ValueError, KeyError, RuntimeError)


def text(fdp, n=None):
    """The next n bytes (default: the rest) as the str a caller would pass. Decoded directly (UTF-8, else
    Latin-1, so every byte string maps to a str) so that ASCII seeds reach the library unchanged."""
    raw = fdp.ConsumeBytes(fdp.remaining_bytes() if n is None else n)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def small_dict(fdp, max_items=3):
    """A small str->str dict for args/envs/labels arguments."""
    d = {}
    for _ in range(fdp.ConsumeIntInRange(0, max_items)):
        d[text(fdp, fdp.ConsumeIntInRange(1, 8))] = text(fdp, fdp.ConsumeIntInRange(0, 12))
    return d


def parser_for(content, **kw):
    """DockerfileParser over an in-memory file object holding `content` (bytes, as documented)."""
    return DockerfileParser(fileobj=io.BytesIO(content.encode("utf-8")), **kw)


def run(test_one_input):
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
