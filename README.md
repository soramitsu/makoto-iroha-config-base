# Iroha configuration sources for Makoto

This Apache-2.0 Kamotsu package implements the file-based source graph used by Rust `iroha_config_base::read::ConfigReader::read_toml_with_extends`. The native Iroha observer uses it to read a custom node configuration and resolve settings against the file that declared them.

`source_graph::read` accepts a root path, an 8 MiB caller-owned byte arena and a 256 KiB path workspace. It reads each regular file once in depth-first order. Parents precede their descendants in the resulting overlay order, and a later entry in a list of parents takes precedence. A repeated hardlink or diamond references its first completed source. An active alias is a cycle and is refused. Relative path components retain their OS semantics. The limits are 64 scheduled references including the root, depth 32 and 1 MiB per source. Paths have a 4,095-byte bound. The caller owns the input bytes and must wipe both buffers after extracting public settings.

Each read checks the native device, inode, link count, size, modification and change timestamps before and after reading and reopens the pathname to check the same snapshot. Final symlinks, nonregular sources, invalid UTF-8, oversized inputs and malformed TOML are refused. The TOML library documents its accepted syntax, namespace storage and nesting limits. A multi-file source graph has the per-file consistency semantics of the Rust reader.

`profile_address::configured` reads the stock node's plain or checksummed socket address, normalizes DNS hostnames and preserves typed IP bytes. `profile_address::parse` reads the endpoint portion of a trusted peer and preserves raw hostname case. Both support the observer's 253-byte host limit. `config_literal::checked` authenticates the CRC-16 of a tagged Norito literal.

## Verify

Use Makoto 0.2 with the sibling TOML, Norito, SHA-2
and SIMD UTF-8 dependencies. The reader declares `uses fs`. Its separate
conformance driver uses `env` for arguments, `alloc` for scratch
space, `io` for console output and `fs` to read the source files.

The included verifier policy grants the library file access only. A
local rehearsal with `--unreviewed` still requires every proof and an
empty assumption ledger. Specification approval is separate.

```sh
kamotsu build --release --unreviewed
kamotsu verify --unreviewed --policy Kotowari.toml \
    target/release/iroha_config_base.ofuda target/release/iroha_config_base
kamotsu build --release --unreviewed --locked
```

To compare the source order and refusals with the Rust implementation,
set `IROHA` to the source tree used to build the reference.

```sh
kamotsu --package . test --native
python3 conformance/build_reference.py --iroha "$IROHA" --source conformance/reference.rs --out /tmp/iroha-config-graph-reference
python3 conformance/compare.py --iroha "$IROHA" --kamotsu "$(command -v kamotsu)" --rust-reference /tmp/iroha-config-graph-reference
```

The reference uses the production Rust source graph and prints only filenames as counted byte sequences. The comparisons cover stock node configurations, inherited source order, hardlinks, cycles, FIFOs, symlinks, the reference and depth ceilings, the inclusive 1 MiB and 8 MiB boundaries and their immediate refusals.

[Apache License 2.0](LICENSE)
