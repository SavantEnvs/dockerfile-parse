#!/usr/bin/env python3
"""Atheris harness: util.WordSplitter — quote/escape state machine and $VAR substitution."""
import atheris

from dfp_fuzz_common import EXPECTED, WordSplitter, run, small_dict, text


def TestOneInput(data):
    fdp = atheris.FuzzedDataProvider(data)
    args, envs = small_dict(fdp), small_dict(fdp)
    maxsplit = fdp.ConsumeIntInRange(-1, 4)
    s = text(fdp)
    try:
        WordSplitter(s, args, envs).split()
        WordSplitter(s, args, envs).dequote()
        WordSplitter(s, args, envs).split(maxsplit=maxsplit if maxsplit >= 0 else None, dequote=False)
        WordSplitter(s).split()
    except EXPECTED:
        pass


if __name__ == "__main__":
    run(TestOneInput)
