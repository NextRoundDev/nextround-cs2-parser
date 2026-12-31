#!/usr/bin/env bash
# Build only the MIT-licensed public upstream bindings, with committed protocol data.
set -euo pipefail
out="$PWD/site/vendor"
mkdir -p "$out"
dir="$(mktemp -d)"
cd "$dir"
revision=818034590d2b101c70b47b525c14b1d212718cbf
git init -q
git fetch -q --depth=1 https://github.com/LaihoE/demoparser.git "$revision"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$revision"
cp LICENSE "$out/demoparser-LICENSE.txt"
for f in src/{csgoproto,parser}/build.rs; do echo 'fn main() {}' > "$f"; done
tool=wasm-bindgen-0.2.100-x86_64-unknown-linux-musl
curl -fsSL "https://github.com/wasm-bindgen/wasm-bindgen/releases/download/0.2.100/$tool.tar.gz" -o tool.tar.gz
echo '63d6a38deb65bd7023c02bdf382ab66b0d2c0241c8582fd3413b5a808b8aeb5b  tool.tar.gz' | sha256sum -c -
tar -xzf tool.tar.gz "$tool/wasm-bindgen"
# std::time::Instant panics on wasm32-unknown-unknown. Remove native profiling only.
sed -i '/let _prof = std::env::var("CS2_PROF")/d; /let prof = std::env::var("CS2_PROF")/d; /let _t = std::time::Instant::now();/d; /let mut t = std::time::Instant::now();/d; /if _prof {/,/^        }/d; /if prof { eprintln!/d' src/parser/src/parse_demo.rs
curl -fsSL https://registry.npmjs.org/fzstd/-/fzstd-0.1.1.tgz -o fzstd.tgz
echo '5ed2ee2d3439067be211d0093292c708a831045372342c897437e5a4997c45c5  fzstd.tgz' | sha256sum -c -
tar -xOf fzstd.tgz package/esm/index.mjs > "$out/fzstd.js"
tar -xOf fzstd.tgz package/LICENSE > "$out/fzstd-LICENSE.txt"
cd src/wasm
# The upstream lock still has the retired bitter bit reader. Remove that unused edge.
python3 - <<'PY'
from pathlib import Path
p = Path("Cargo.lock")
s = "".join(block for block in p.read_text().splitlines(keepends=True) if block != ' "bitter",\n')
s = "[[package]]".join(block for block in s.split("[[package]]") if not block.startswith('\nname = "bitter"\n'))
p.write_text(s)
PY
cargo +1.97.1 build --locked --release --target wasm32-unknown-unknown
"$dir/$tool/wasm-bindgen" --target web --out-dir "$out" --no-typescript target/wasm32-unknown-unknown/release/demoparser2.wasm
