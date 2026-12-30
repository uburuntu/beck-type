"""Verify locally staged workbench downloads and optionally compare live bytes."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://type.rmbk.me/"


def verify(site):
    # Only a local clean build supplies file paths. Never execute a remote program.
    catalog = json.loads((site / "fonts.json").read_bytes())
    paths = {"index.html", "challenge/index.html", "fonts.json", "llms.txt", "skill.md", "workbench/index.html",
             "workbench/source/OFL.txt", "workbench/source/IBMPlexMono-Regular.ttf"}

    def check(asset):
        path = asset["url"]
        data = (site / path).read_bytes()
        assert len(data) == asset["bytes"] and sha256(data).hexdigest() == asset["sha256"], path
        paths.add(path)

    check(catalog["offline"])
    check(catalog["agent"])
    skill = (ROOT / "SKILL.md").read_bytes()
    assert (site / "skill.md").read_bytes() == skill
    digest = catalog["agent"]["sha256"]
    assert f"BECK_SHA256={digest}\n" in skill.decode()
    assert catalog["agent"]["url"] == f"workbench/beck-{digest}.cjs"
    assert set(catalog["fonts"]) == {"survey-pike", "saltmarsh-ledger"}
    for font in catalog["families"].values():
        if "kit" in font:
            check(font["kit"])
    with TemporaryDirectory() as d:
        for slug, font in catalog["fonts"].items():
            paths.add(font["specimen"] + "index.html")
            for entry in font["files"].values():
                check(entry)
            cmd = ["node", site / catalog["agent"]["url"], "build",
                   "--from", site / font["files"]["project"]["url"], "--out", Path(d) / slug]
            report = json.loads(subprocess.check_output(cmd))
            assert report["name"] == font["name"]
            assert sorted(report["edited"]) == font["edited"]
            replay = {Path(f["path"]).name: f["sha256"] for f in report["files"]}
            expected = {Path(f["url"]).name: f["sha256"] for f in font["files"].values()}
            assert replay == expected, slug
    return sorted(paths)


def live(site, paths):
    def compare(path):
        url = BASE + path.removesuffix("index.html")
        raw = subprocess.check_output(["curl", "-fsSL", "--retry", "2", "--max-time", "45", url])
        if raw != (site / path).read_bytes():
            raise ValueError(f"Different bytes at {url}")

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(compare, paths))
    print(f"All {len(paths)} live files match the staged site.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--site", type=Path, default=ROOT / "dist/site")
    cli.add_argument("--live", action="store_true")
    args = cli.parse_args()
    paths = verify(args.site)
    print("Verified the skill pin, file hashes and both project replays.")
    if args.live:
        live(args.site, paths)
