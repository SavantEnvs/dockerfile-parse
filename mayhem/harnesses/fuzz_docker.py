#!/usr/bin/env python3
"""Atheris harness: DockerfileParser over arbitrary Dockerfile text (ported from the legacy
mayhemheroes harness, which only iterated .structure; this one also reads the derived views)."""
import atheris

from dfp_fuzz_common import EXPECTED, parser_for, run, text


def TestOneInput(data):
    fdp = atheris.FuzzedDataProvider(data)
    content = text(fdp)
    try:
        df = parser_for(content)
        for _ in df.structure:
            pass
        df.labels, df.envs, df.args  # noqa: B018
        df.baseimage, df.parent_images, df.is_multistage, df.cmd  # noqa: B018
        df.context_structure  # noqa: B018
        df.json  # noqa: B018
    except EXPECTED:
        pass


if __name__ == "__main__":
    run(TestOneInput)
