"""Prepare a patch update for the Go series pinned in Dockerfile."""

import json
import re
from pathlib import Path
from urllib.request import urlopen


def fetch(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def candidate(current, releases):
    version = tuple(map(int, current.split(".")))
    patches = []
    for release in releases:
        match = re.fullmatch(r"go(\d+)\.(\d+)\.(\d+)", release["version"])
        if release["stable"] and match:
            parts = tuple(map(int, match.groups()))
            if parts[:2] == version[:2]:
                patches.append(parts)
    if not patches:
        raise ValueError(f"No supported Go series matches {current}. Review the pin.")
    latest = max(patches)
    if latest > version:
        return ".".join(map(str, latest))


def ready(tag):
    platforms = {
        image["architecture"] for image in tag["images"]
        if image["os"] == "linux" and image["status"] == "active"
    }
    return {"amd64", "arm64"} <= platforms


def update(root, get=fetch):
    dockerfile = root / "Dockerfile"
    source = dockerfile.read_text()
    current, = re.findall(r"^ARG GO_VERSION=(\d+\.\d+\.\d+)$", source, re.M)
    latest = candidate(current, get("https://go.dev/dl/?mode=json"))
    if not latest:
        return
    tag = f"{latest}-bookworm"
    if not ready(get(f"https://hub.docker.com/v2/repositories/library/golang/tags/{tag}")):
        raise RuntimeError(f"{tag} is not ready for both platforms")
    edits = {dockerfile: source.replace(f"ARG GO_VERSION={current}", f"ARG GO_VERSION={latest}")}
    for name in ("README.md", "README.zh-CN.md"):
        path = root / name
        content = path.read_text()
        if f"golang:{current}-bookworm" not in content:
            raise ValueError(f"Unexpected Go pin in {name}")
        edits[path] = re.sub(rf"(?<![\d.]){re.escape(current)}(?!\d)", latest, content)
    for path, content in edits.items():
        path.write_text(content)
    return latest


if __name__ == "__main__":
    print(update(Path.cwd()) or "")
