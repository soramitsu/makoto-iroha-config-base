"""Compile a config conformance oracle against the actual Iroha observer example's Cargo graph."""
import argparse
import filecmp
import json
from pathlib import Path
import subprocess


def build(iroha, source, out):
    example = "makoto_peer_profile"
    proc = subprocess.Popen(
        ["cargo", "build", "--locked", "-p", "iroha_core", "--example", example,
         "--message-format=json"], cwd=iroha, stdout=subprocess.PIPE, text=True)
    paths, binary = set(), None
    for line in proc.stdout:
        msg = json.loads(line)
        if msg["reason"] == "build-script-executed":
            paths.update(msg.get("linked_paths", []))
        elif msg.get("executable") and msg["target"]["name"] == example:
            binary = Path(msg["executable"])
    if proc.wait() or binary is None:
        raise RuntimeError("stock Rust observer example did not build")
    debug = binary.parent.parent
    fp = debug/".fingerprint"
    candidates = []
    for item in fp.glob(f"*/example-{example}.json"):
        exe = binary.with_name(example+"-"+item.parent.name.rsplit("-",1)[1])
        if exe.is_file() and (exe.samefile(binary) or filecmp.cmp(exe, binary, shallow=False)):
            candidates.append(item)
    if len(candidates) != 1:
        raise RuntimeError("unable to identify the stock observer's Cargo fingerprint")
    fingerprints = json.loads(candidates[0].read_text())
    command = ["rustc", "--edition=2024", "-C", "strip=debuginfo", "-L",
               "dependency=" + str(debug/"deps")]
    for _, name, _, stamp in fingerprints["deps"]:
        digest = stamp.to_bytes(8, "little").hex()
        for candidate in fp.glob("*/lib-"+name):
            if candidate.read_text().strip() != digest:
                continue
            suffix = candidate.parent.name.rsplit("-",1)[1]
            artifact = debug/"deps"/f"lib{name}-{suffix}.rlib"
            if artifact.is_file():
                command.extend(["--extern",f"{name}={artifact}"])
                break
    for path in sorted(paths):
        command.extend(["-L",path])
    subprocess.run([*command,source.resolve(),"-o",out.resolve()],cwd=iroha,check=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iroha",required=True,type=Path)
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    build(args.iroha.resolve(),args.source,args.out)
