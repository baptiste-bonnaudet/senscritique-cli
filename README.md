# senscritique-cli

A terminal front-end to [SensCritique](https://www.senscritique.com), and just
as usable as a data-export tool. It wraps the
[`senscritique`](https://github.com/baptiste-bonnaudet/senscritique-python-library) Python library and exposes
essentially every read-only operation it offers, rendering results for a human
by default and writing machine formats on request.

```console
$ sc top chart movie --limit 3
#   Id       Title                            Original title                    Year   Rating   Universe
1   370894   Douze Hommes en colère           12 Angry Men                      1957   8.7      movie
2   402373   Harakiri                         Seppuku                           1963   8.6      movie
3   368376   Le Bon, la Brute et le Truand    Il buono, il brutto, il cattivo   1968   8.5      movie

$ sc search dune --limit 3
$ sc work details 370894
$ sc user collection bbo8 -u movie --all -f csv -o collection.csv
```

It is not a tracker, not a sync tool and not a personal collection manager.
Those belong to other consumers of the same library.

The design decisions behind it are recorded in [docs/DESIGN.md](docs/DESIGN.md),
and the domain vocabulary in [CONTEXT.md](CONTEXT.md).

## Install

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv tool install git+https://github.com/baptiste-bonnaudet/senscritique-cli
```

Two console scripts are installed: `senscritique`, and `sc` for interactive use.
They are the same program.

From a checkout:

```bash
uv sync          # creates .venv and installs everything, including the library
uv run sc --help
```

Neither package is on PyPI (`senscritique` there is an unrelated project), so uv
installs the library from its GitHub repository at the commit pinned in
`pyproject.toml`. Moving to a newer library means changing that
`rev` and running `uv lock`.

Shell completion:

```bash
sc --install-completion
```

## Commands

Operations are grouped under domain nouns, one level deep. Every flag of every
command is listed in the [command reference](docs/COMMANDS.md), which is
generated from the CLI itself, and `--help` says the same thing at the prompt.

| Command | What it does |
| --- | --- |
| `search <query>` | Search works (shorthand for `search works <query>`) |
| `search users <query>` | Search user accounts |
| `search lists <query>` | Search lists |
| `search polls <query>` | Search polls |
| `search people <query>` | Search people, companies and labels |
| `search suggest <keywords>` | Instant-search suggestions: works and people mixed |
| `work details <id\|url>` | Everything about one work |
| `work reviews <id\|url>` | Reviews written about a work |
| `work shouts <id\|url>` | Short comments on a work |
| `work review <url\|id>` | One review in full |
| `user profile <username>` | A user's public profile and counters |
| `user collection <username>` | What a user has marked, rated and reviewed |
| `list show <id\|url>` | A list's metadata |
| `list items <id\|url>` | The works in a list, in order |
| `poll show <id\|url>` | A poll's metadata |
| `poll works <id\|url>` | A poll's ranked works |
| `poll browse` | Browse polls |
| `poll top` | The currently featured polls |
| `person show <id\|url>` | A person, company or label |
| `person works <id\|url>` | The works a person is credited on |
| `top chart <universe>` | SensCritique's own ranking, such as the Top 111 |
| `top ten <universe>` | The aggregated "Top 100 of Top 10s" list |
| `browse genres <universe>` | A universe's genres and their ids |
| `browse genre <universe> [genre-id]` | Works of a universe, optionally one genre |
| `browse release <universe>` | Works by release, most recent first |
| `browse month <year> <month>` | Works released in one month |
| `browse day <year> <month> <day>` | Works released on one date |
| `browse franchise <franchise-id>` | The works in a franchise |
| `browse providers` | The streaming services SensCritique knows about |
| `browse streaming <universe>` | What is streaming, filtered like the site's explorer |
| `discover <universe>` | Two suggestions from the discovery roulette |

Universes are spelled `movie`, `tv-show` and `book`. Where a command takes one
and you omit it, it comes from `SENSCRITIQUE_UNIVERSE`, falling back to `movie`.
The other four SensCritique universes (game, comic, album, track) are deferred
in the library's roadmap; adding them here means extending `UniverseChoice`
once the library maps them.

No command resolves a title to a work: that would cost an extra rate-limited
request and risk operating on the wrong work silently. Use `search` to find an
id, then pass the id or the SensCritique URL to any other command.

## Recipes

**Find something, then act on its id.** This two-step motion is the whole tool.
Search returns ids in the first column; every other command takes one, or the
SensCritique URL it came with.

```bash
sc search "blade runner" -u movie --limit 5
sc work details 7938578
sc work reviews 7938578 --sort-by LIKE_POSITIVE_COUNT --limit 10
```

**Everything a director made.** People are searched separately from works, and
`--profession` narrows a person's credits to one role. The valid tags for a
person are the professions listed by `person show`.

```bash
sc search people "Denis Villeneuve" --limit 3
sc person works 42786 --profession directors --limit 20
```

**Export a collection to a spreadsheet.** Reading and exporting are the same
command. `--all` walks every page, which is the slow, explicit path.

```bash
sc user collection bbo8 -u movie --all -f csv -o collection.csv
```

**Feed a pipeline.** `ndjson` gives one object per line, and stdout stays clean
because notices, progress and logs all go to stderr.

```bash
sc top chart movie --limit 50 -f ndjson | jq -r 'select(.work.rating > 8.4) | .work.title'
```

**Browse a universe by genre.** Genre ids differ per universe, so list them
first; the filters never take labels.

```bash
sc browse genres tv-show
sc browse genre tv-show 9758 --order RATING_DESC --limit 10
```

**Check what is streaming.** Provider ids come from `browse providers`, and the
year and rating filters are inclusive bounds passed twice.

```bash
sc browse providers
sc browse streaming movie --provider 1 --year 2020 --year 2025 --rating 7 --rating 10
```

**Use it in CI.** `--strict` turns a skipped malformed item into exit 6 instead
of a warning, which is what you want in a drift canary.

```bash
sc list items 27708 --all --strict -f json -o list.json || echo "failed with $?"
```

## Output

`--format` / `-f` takes `table`, `json`, `ndjson` or `csv`, and `-o` writes to a
file. Exporting is therefore the same command as reading, with different flags.

- **table** (the default) shows a curated column set chosen for readability.
  Only its rendering adapts to context: a Rich table with borders, colour and
  truncation when stdout is a terminal, plain tab-separated columns when it is
  not. The data never changes shape based on invisible context.
- **json** and **ndjson** are the Pydantic model dumped faithfully: nesting
  intact, snake_case, nothing dropped or renamed.
- **csv** flattens that same dump with dotted keys (`stats.rating`) and joins
  simple lists with `|`. Deeply nested collections such as a work's cast are
  omitted.

Paginated commands return 20 items by default. `--limit N` takes more, `--all`
takes everything. The cheap behaviour is the default and the expensive one is
always asked for explicitly, which matters when a 1000-item collection costs
roughly 45 minutes under the rate limiter. `--all` prints a notice and a
progress bar on stderr, and only when stderr is a terminal: stdout carries data
and nothing else, so piping is always clean.

Bulk reads are lenient, as in the library. Malformed items are skipped and the
count is reported on stderr, still exiting 0, so an export never silently loses
rows. `--strict` turns any skip into exit 6, which is the mode for CI and drift
canaries.

## Configuration

There is no config file and no cache; the CLI owns no state (see
[ADR 0001](docs/adr/0001-the-cli-owns-no-state.md)). Defaults come from the
environment and flags override them.

| Variable | Meaning | Default |
| --- | --- | --- |
| `SENSCRITIQUE_USER` | Username used when a command's username is omitted | unset |
| `SENSCRITIQUE_UNIVERSE` | Universe used when a command's universe is omitted | `movie` |
| `SENSCRITIQUE_RATE_LIMIT` | Seconds between requests, `0` to disable | `2.5` |

## Logging

The library's structured logs are suppressed below WARNING by default. `-v`
shows INFO as short human lines, `-vv` adds DEBUG including request timing and
retries, and `--log-json` emits the library's JSON records untouched for piping
into a log tool. All of it goes to stderr, and whenever logs are enabled the
progress bar is disabled so the two never fight over it.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | success |
| 2 | usage error |
| 3 | not found |
| 4 | rate limited |
| 5 | transport failure |
| 6 | unexpected API shape |

Errors print a short human sentence on stderr. Under `--format json` the same
failure is additionally emitted there as a JSON object, so pipelines get
structured failures rather than prose:

```json
{"error": {"code": 3, "kind": "not_found", "message": "Not found on SensCritique (unknown id?)."}}
```

## Development

```bash
make install     # uv sync
make lint        # ruff check
make format      # ruff format
make typecheck   # mypy
make test        # pytest (unit)
make check       # lint + typecheck + test
```

Unit tests run the real commands through Typer's `CliRunner` against a stubbed
client returning model objects, and assert rendered table, CSV and JSON output
against [syrupy](https://github.com/syrupy-project/syrupy) snapshots. The suite
is offline and fast, so a failure points at CLI code rather than at the
library's transport or parsing, which are covered next door.

```bash
uv run pytest tests/unit                      # offline, the default
uv run pytest tests/integration -m integration # hits the live API
uv run pytest --snapshot-update               # after an intentional output change
```

`tests/integration` hits the live API and stays out of default CI, mirroring the
library's arrangement.

## Releasing

`make release version=X.Y.Z` bumps `pyproject.toml`, refreshes `uv.lock`,
commits, tags and pushes; the tag runs the release workflow, which attaches the
built wheel and sdist to a GitHub release. Nothing is published to PyPI: the
`senscritique` name there belongs to an unrelated project, so a PyPI install would
pull the wrong library.

## Licence

MIT.
