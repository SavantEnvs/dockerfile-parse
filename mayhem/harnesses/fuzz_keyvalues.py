#!/usr/bin/env python3
"""Atheris harness: util.get_key_val_dictionary / extract_key_values — LABEL/ENV/ARG value parsing."""
import atheris

from dfp_fuzz_common import EXPECTED, extract_key_values, get_key_val_dictionary, run, small_dict, text


def TestOneInput(data):
    fdp = atheris.FuzzedDataProvider(data)
    env_replace = fdp.ConsumeBool()
    args, envs = small_dict(fdp), small_dict(fdp)
    value = text(fdp)
    # Precondition from Docker's grammar: LABEL/ENV/ARG take at least one word ("LABEL requires at least
    # one argument" in docker build), and `value` is that argument text. A blank value makes
    # extract_key_values raise IndexError at util.py:222 (words[0]); that bug is reported in the PR
    # and still reachable through fuzz_docker (a bare `LABEL` line), so it is not hidden here.
    if not value.strip():
        return -1
    try:
        get_key_val_dictionary(value, env_replace, args, envs)
        extract_key_values(env_replace, args, envs, value)
        get_key_val_dictionary(value)
    except EXPECTED:
        pass


if __name__ == "__main__":
    run(TestOneInput)
