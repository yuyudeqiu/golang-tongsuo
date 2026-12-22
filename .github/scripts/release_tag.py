"""Resolve a release from the pinned versions, never from a branch name."""

import re
import sys
from urllib.error import HTTPError
from urllib.request import urlopen
import subprocess
from pathlib import Path


def release_tag(source):
    go, = re.findall(r"^ARG GO_VERSION=(\d+\.\d+\.\d+)$", source, re.M)
    commit, = re.findall(r"^ARG TONGSUO_COMMIT=([a-f0-9]{40})$", source, re.M)
    return f"{go}-{commit[:7]}"


def published(image, tag):
    url = f"https://hub.docker.com/v2/repositories/{image}/tags/{tag}"
    try:
        with urlopen(url, timeout=30):
            return True
    except HTTPError as error:
        if error.code != 404:
            raise
        return False


def prepare(ref, sha, source, git, exists):
    tag = release_tag(source)
    target = f"refs/tags/{tag}"
    if exists(tag):
        print(f"Already published {tag}, skipping", file=sys.stderr)
        return ""
    if ref == target:
        return tag
    if ref != "refs/heads/main":
        raise ValueError(f"Expected main or {target}, got {ref}")
    existing = git("ls-remote", "--refs", "origin", target)
    if existing:
        if existing.split()[0] != sha:
            print(f"Already tagged {tag}, skipping", file=sys.stderr)
            return ""
        # Retry a failed run at the same commit without moving the tag.
    else:
        git("push", "origin", f"{sha}:{target}")
    return tag


if __name__ == "__main__":
    import os

    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    print(prepare(os.environ["GITHUB_REF"], os.environ["GITHUB_SHA"],
                  Path("Dockerfile").read_text(), git,
                  lambda tag: published(os.environ["REGISTRY_IMAGE"], tag)))
