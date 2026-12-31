# Optional upstream decoder build

The [standard wheel installation](../README.md#try-it) uses the published `demoparser2`
wheel. An optional local build checks this project against LaihoE's newer
upstream decoder. It builds upstream commit
[`818034590d2b101c70b47b525c14b1d212718cbf`](https://github.com/LaihoE/demoparser/commit/818034590d2b101c70b47b525c14b1d212718cbf)
as `demoparser2 0.42.2+upstream.8180345`, then installs that wheel into the
active Python environment. The suffix identifies this build separately from a
release published on PyPI.

This optional build requires Python 3.11, Rust 1.97.1, Git, and a working C
toolchain. Run it from an activated virtual environment so the decoder install
stays in that environment. Install Maturin and this project in that environment
before running the script. It does not alter the project's declared dependencies
or package version.

```sh
git clone https://github.com/NextRoundDev/nextround-cs2-parser.git
cd nextround-cs2-parser
python -m pip install . "maturin>=1,<2"
python tools/build_upstream_decoder.py
python -m unittest discover -s tests -v
nextround-cs2 --help
```

The build uses protocol bindings committed in the pinned upstream source and
does not fetch a mutable game-tracking checkout. The **Upstream decoder compatibility** workflow runs the build and tests when the installer or workflow changes. Maintainers can also run it manually. It does not publish a wheel or a GitHub release.

To return to the published decoder inside the same virtual environment, run
`python -m pip install --force-reinstall --no-deps "demoparser2==0.42.2"`.

This project uses the public `LaihoE/demoparser` source, created by LaihoE and
maintained with its contributors. Their code reads CS2 demo files. This
repository handles demo archives, matches events with completed rounds and
exports JSON or CSV. See [their repository](https://github.com/LaihoE/demoparser)
for upstream source and licensing information.
