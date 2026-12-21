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

## Universes beyond the three CLI choices

The library now maps game, comic book, music album and music track, and the CLI
renders them (kebab-case, for example `comic-book`) in output. They are not yet
accepted by `--universe`: add them to `UniverseChoice` in `client.py` once each
command is checked against them end to end.

## Authenticated operations

The library now handles credentials, and the commit pinned in `pyproject.toml`
ships it, so this is CLI work only. `AuthenticatedSensCritique` logs in with an
email and a password, holds the session in memory, and adds thirteen writes
(rate, wishlist, mark finished, set the finished date, recommend, set in
progress, like a person, and the undo of each) plus four reads that need a
session. See the library's
[docs/api/auth.md](https://github.com/baptiste-bonnaudet/senscritique-python-library/blob/ddabbd7d90c8295e976f9148870ca05ffbdf68d2/docs/api/auth.md) for the
verified contract and
[ADR 0001](https://github.com/baptiste-bonnaudet/senscritique-python-library/blob/ddabbd7d90c8295e976f9148870ca05ffbdf68d2/docs/adr/0001-authenticated-writes.md)
for why it landed as an opt-in subclass rather than in the default client.

Two things become possible here, and they are separable.

**The auth-gated reads.** The discovery roulette's wish and recommendation
slots, the poll completion filters (`--sort-by complete/incomplete/not-started`
on `poll browse`), a `versus` comparison against another user, and the
author-only minimal view of your own lists. The CLI exposes what exists today
and says so in the help; with a session these stop being empty.

**The writes.** `sc rate`, `sc finished`, `sc wishlist`, `sc like` and their
removals, acting on the account whose credentials the CLI was given.

### The decision that blocks this

[ADR 0001](docs/adr/0001-the-cli-owns-no-state.md) says the CLI owns no state:
no config file, no cache, every default from `SENSCRITIQUE_*` environment
variables. A `sc login` command that stores a session token contradicts it head
on. Either the CLI stays stateless, reading `SENSCRITIQUE_EMAIL` and
`SENSCRITIQUE_PASSWORD` (or a `SENSCRITIQUE_TOKEN`) from the environment on
every invocation and logging in each time, or that ADR is superseded by a new
one that carves out an exception for the session and says where the token
lives.

The stateless path is the one to reach for first: it keeps the ADR intact, it
costs one extra request per invocation (about 2.5 seconds under the limiter),
and a session lasts roughly fifty days, so an install that wants to skip that
cost can log in once by other means and export the token. What it cannot do is
offer `sc login` as a first-run experience.

### Also open, once that is settled

- Which verbs, and how they spell the collection statuses. The sibling MCP
  server settled on `finished`, `wishlist`, `in-progress` and `recommended`,
  which the CLI already speaks; the writes should not invent a second
  vocabulary.
- Whether a removal needs a confirmation prompt or a `--yes` flag. Unrating a
  work destroys something the user typed and the API has no undo.
- The README currently promises a read-only tool ("exposes essentially every
  read-only operation"). That claim gets rewritten if writes land.
- Every write is refused with `auth/user-email-not-validated` until the
  account's own email address is validated. That deserves a named exit code and
  a message that says what to do, rather than a generic API error.
- Rating a work also marks it finished, and removing the rating does not unmark
  it. The help text has to say so, because the behaviour surprises people.
