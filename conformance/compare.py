"""Compare source ordering and bounded failures with Iroha's production Rust ConfigReader."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def run(args):
    subprocess.run([args.kamotsu, "--package", HERE, "build"], check=True)
    native = HERE / "target/debug/source_vectors"
    accepted = refused = 0

    def case(name, path, valid):
        nonlocal accepted, refused
        programs = [args.rust_reference, native]
        got = []
        for program in programs:
            p = subprocess.run([program, path], capture_output=True, timeout=12)
            got.append((p.returncode, p.stdout))
        if any(code != (0 if valid else 2) for code, _ in got) or len(set(got)) != 1:
            raise AssertionError((name, [(code, len(data)) for code, data in got], valid))
        accepted += valid
        refused += not valid

    f = args.iroha / "crates/iroha_config/tests/fixtures"
    for name in ["base.toml", "minimal_with_trusted_peers.toml", "full.toml", "sumeragi.toml",
                 "minimal_with_custom_dir.toml", "nexus_axt_full.toml", "absolute_paths.toml"]:
        path = f / name
        if path.exists():
            case(name, path, True)
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        write = lambda name, value: (d / name).write_bytes(value.encode() if isinstance(value, str) else value)
        root = d / "root.toml"
        write("common", "answer = 1\n")
        os.link(d / "common", d / "linked")
        write("left", 'extends="common"\n')
        write("right", 'extends="linked"\n')
        for title, data, valid in [
            ("empty", "", True), ("string", "extends='common'", True),
            ("comments", 'extends=[\n"left", # prior\n"right",\n]', True),
            ("repeated direct reference", 'extends=["common","linked"]', True),
            ("diamond reversed", 'extends=["right","left"]', True),
            ("missing", 'extends="missing"', False), ("self cycle", 'extends="root.toml"', False),
            ("type", "extends=42", False), ("implicit extends table", "extends.nested=1", False), ("mixed children", 'extends=["common",2]', False),
            ("broken TOML", 'x="oops', False), ("duplicate", "x=1\nx=2", False),
            ("empty child pathname", 'extends=""', False),
            ("file limit boundary", b"#" + b"x" * (2**20 - 1), True),
            ("file limit exceeded", b"#" + b"x" * 2**20, False),
            ("invalid UTF8", b"#\xff", False),
        ]:
            write(root.name, data)
            case(title, root, valid)
        (d/"symlink").symlink_to(d/"common")
        write(root.name, 'extends="symlink"')
        case("final symlink", root, False)
        case("directory", d, False)
        write("cycle-child", 'extends="root-hard-link"')
        write(root.name, 'extends="cycle-child"')
        os.link(root, d / "root-hard-link")
        case("hardlinked root cycle", root, False)
        for limit in [62, 63, 64]:
            write(root.name, 'extends=[' + ','.join('"common"' for _ in range(limit)) + ']')
            case(f"{limit} repeated references", root, limit <= 63)
        for depth in [31, 32, 33]:
            for i in range(depth + 1):
                write(f"deep{i}", f'extends="deep{i+1}"' if i < depth else "")
            case(f"depth {depth}", d / "deep0", depth <= 32)
        write(root.name,'extends=[' + ','.join(f'"size{i}"' for i in range(8))+']')
        size = root.stat().st_size
        for i in range(8):
            write(f"size{i}", b"#" + b"x" * (2**20-1-(size if i == 0 else 0)))
        case("aggregate exactly 8 MiB",root,True)
        with (d/"size0").open("ab") as f: f.write(b"x")
        case("aggregate 8 MiB plus one",root,False)
        os.mkfifo(d/"fifo")
        case("named pipe",d/"fifo",False)
    print(f"{accepted} source graphs agreed in path order; {refused} refusals agreed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iroha", type=Path, required=True)
    p.add_argument("--kamotsu", type=Path, required=True)
    p.add_argument("--rust-reference", type=Path, required=True)
    run(p.parse_args())
