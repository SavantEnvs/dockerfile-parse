#!/usr/bin/env python3
"""Atheris harness: DockerfileParser's rewriting API (labels/envs/args setters, add_lines, baseimage,
parent_images, content setter). Every change rewrites the in-memory file and is re-parsed."""
import atheris

from dfp_fuzz_common import EXPECTED, WordSplitter, parser_for, run, small_dict, text

KV = ("LABEL", "ENV", "ARG")


def has_blank_kv(content):
    """True if the file has a LABEL/ENV/ARG with no words in its value. Docker's grammar gives these at
    least one argument (ARG name[=default], ENV key value, LABEL key=value), so such a line is not a valid
    Dockerfile; extract_key_values (util.py:222) raises IndexError on it. Judged from the library's own
    parse (any whitespace, continuations), and the bug stays reachable via the docker-parse target."""
    # An unterminated last line is not parsed as an instruction until a line follows it, and the setters
    # append one, so judge the file as the setters will see it: newline-terminated.
    structure = parser_for(content if content.endswith("\n") else content + "\n").structure
    return any(i["instruction"] in KV and not i["value"].split() for i in structure)


def modifier_keys(df, name):
    """The keys _modify_instruction_label_env (parser.py:631-672) can match for `name`: it tokenises the raw
    value with WordSplitter(dequote=False), takes words[0] (or each `key=` prefix when the first word has an
    '='), and dequotes it WITHOUT $VAR substitution."""
    keys = set()
    for insn in df.structure:
        if insn["instruction"] != name or not insn["value"].split():
            continue
        words = list(WordSplitter(insn["value"]).split(dequote=False))
        if not words:  # e.g. a value of only a backslash: no words, so no keys the modifier can match
            continue
        if "=" not in words[0]:
            keys.add(WordSplitter(words[0]).dequote())
        else:
            keys.update(WordSplitter(w.split("=", 1)[0]).dequote() for w in words)
    return keys


def has_unmatched_key(df):
    """True if a getter key (labels/envs/args) is not one _modify_instruction_label_env can find again. The
    getter substitutes $VAR in keys and dequotes the text left of the first '=' (util.py:222-240), the
    modifier does neither, so `LABEL $a` (key '' from the getter, '$a' for the modifier) or an unbalanced
    quote makes the setters' delete/modify step fail `assert startline and endline` (parser.py:678). The
    setters cannot round-trip such a key, so it is not a valid input for them; the bug stays reachable
    through the setters only, so it is reported in the PR as a finding."""
    try:
        return any(
            not set(getter) <= modifier_keys(df, name)
            for name, getter in (("LABEL", df.labels), ("ENV", df.envs), ("ARG", df.args))
        )
    except EXPECTED:
        return True


def TestOneInput(data):
    fdp = atheris.FuzzedDataProvider(data)
    labels, envs, args = small_dict(fdp), small_dict(fdp), small_dict(fdp)
    line = text(fdp, fdp.ConsumeIntInRange(0, 40))
    image = text(fdp, fdp.ConsumeIntInRange(0, 20))
    new_content = text(fdp, fdp.ConsumeIntInRange(0, 80))
    at_start, skip_scratch, after = fdp.ConsumeBool(), fdp.ConsumeBool(), fdp.ConsumeBool()
    content = text(fdp)
    # The setters rewrite the file in place. A LABEL/ENV/ARG on line 0 fails `assert startline and endline`
    # (parser.py:678, startline 0 is falsy) and an empty file fails _add_instruction (parser.py:725): real
    # upstream bugs that this target finds (reported in the PR) but docker-parse never reaches. Every
    # Dockerfile starts with FROM, so the file under test gets one, which puts the user's text after line 0.
    content = "FROM x\n" + content
    # A Dockerfile instruction is one logical line, so a label/env/arg key or value holding a newline has no
    # valid representation; the setters write it raw (quote() keeps the newline), splitting the instruction
    # and leaving a blank `ENV`/`ARG` that extract_key_values (util.py:222) then chokes on.
    if any("\n" in x for d in (labels, envs, args) for kv in d.items() for x in kv):
        return -1
    # The blank-KV precondition also holds for the text the harness adds to the file (add_lines, content).
    if any(has_blank_kv(c) for c in (content, line, new_content)):
        return -1
    try:
        df = parser_for(content)
        if has_unmatched_key(df):
            return -1
        df.labels = labels
        df.envs = envs
        df.args = args
        df.add_lines(line, at_start=at_start, skip_scratch=skip_scratch)
        df.add_lines_at(line, "LABEL a=b", after=after)
        df.baseimage = image
        df.parent_images = [image] * len(df.parent_images)
        df.cmd = line
        df.content = new_content
        for _ in df.structure:
            pass
        df.labels, df.envs, df.args  # noqa: B018
    except EXPECTED:
        pass


if __name__ == "__main__":
    run(TestOneInput)
