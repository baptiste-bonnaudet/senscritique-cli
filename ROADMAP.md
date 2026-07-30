# Roadmap

Deferred work, in rough priority order.

## A live integration suite

`tests/integration` exists but is empty. [DESIGN.md](docs/DESIGN.md) calls for a
suite marked `integration` that hits the live API and stays out of default CI,
mirroring the library's arrangement, and the README already points readers at
it.

What it should cover, kept to a handful of requests because of the rate
limiter, and verified by hand on 2026-07-30 while building the CLI:

- `search dune --limit 3`, then `work details <id>` on a result, which proves
  the two-step id workflow the CLI is built around.
- `top chart movie --limit 5` and `browse providers`, both stable enough to
  assert shape rather than content.
- One export end to end: `list items <id> --limit 4 -f csv -o <file>`, checking
  the dotted keys (`work.title`) actually land in the file.
- The failure contract: an unknown work id exits 3, and under `-f json` the
  structured error object appears on stderr.
- stdout purity: a command run with `-v` puts logs on stderr only.

Assert shapes and exit codes, never exact titles or ratings, which change under
the CLI's feet.

## A man page

`docs/COMMANDS.md` is generated from the CLI and the README carries the
recipes, but there is no `man sc`. Typer has no man output of its own, so this
means either rendering the same tree from `_reference.py` into roff, or running
the Markdown through pandoc at release time.

## Universes beyond the three the library maps

The CLI supports whatever `senscritique.Universe` exposes. Game, comic, album
and track are deferred in the library's own roadmap, and they appear here for
free when it grows: `UniverseChoice` in `client.py` is the only place that
needs the new kebab-case spellings.

## Auth-gated operations

Several library operations return empty or meaningless data without a session:
the discovery roulette's wish and recommendation slots, and the poll completion
filters (`--sort-by complete/incomplete/not-started` on `poll browse`). The CLI
exposes what exists and says so in the help. If the library ever handles
credentials, these become real.

## Docker

`make docker` runs `uv sync --locked`, and the lockfile resolves `senscritique`
to `../senscritique-python-library`, which is outside the build context. The
image cannot build until the library is on PyPI. This is the same "publish the
library first" constraint DESIGN.md already records, so the Dockerfile is left
honest rather than diverged from the lockfile.
