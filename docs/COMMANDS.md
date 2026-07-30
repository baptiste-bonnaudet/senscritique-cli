# Command reference

Generated from the CLI by `make docs`. Edit the commands, not this file.

Commands take ids or URLs, never titles: `search` is how you find one. Where a
command takes a universe and you omit it, it comes from `SENSCRITIQUE_UNIVERSE`,
falling back to `movie`.

See the [README](../README.md) for the output formats, the environment
variables and the exit codes.

## Shared flags

Every command accepts these.

- `--format`, `-f` (table|json|ndjson|csv, default table): Output format. csv flattens nested fields with dotted keys and omits deeply nested collections such as cast.
- `--output`, `-o` (path): Write to this file instead of stdout.
- `--verbose`, `-v` (integer, default 0): Show the library's logs on stderr: -v for INFO, -vv for DEBUG.
- `--log-json` (flag): Emit the library's JSON log records on stderr.

## search

Find works, users, lists, polls and people. A bare query searches works, so 'sc search dune' is 'sc search works dune'.

### `sc search works <query>`

Search for works, across every universe unless --universe narrows it.

- `query` (text): What to search for.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc search users <query>`

Search for users by username or display name.

- `query` (text): What to search for.
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc search lists <query>`

Search for lists by title.

- `query` (text): What to search for.
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc search polls <query>`

Search for polls by title.

- `query` (text): What to search for.
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc search people <query>`

Search for people: a director, actor, author, or a company such as a label or studio.

- `query` (text): What to search for.
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc search suggest <keywords>`

Autocomplete works and people as you type, across every universe by default.

- `keywords` (text): Partial text to autocomplete.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--limit` (integer, default 20): How many items to fetch.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

## work

Details, reviews and shouts of one work.

### `sc work details <work>`

Everything SensCritique knows about one work.

- `work` (text): Work id or URL.
- Plus the [shared flags](#shared-flags).

### `sc work reviews <work>`

Reviews written about a work.

- `work` (text): Work id or URL.
- `--filter` (NEGATIVE|POSITIVE|RECOMMEND|SCOUT): Only reviews matching this filter.
- `--sort-by` (DATE_ASC|DATE_DESC|LIKE_POSITIVE_COUNT): Sort order for the listing.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc work shouts <work>`

Shouts: short, untitled comments left on a work.

- `work` (text): Work id or URL.
- `--order` (DATE_ASC|DATE_DESC): Sort order for the listing.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc work review <review>`

A single review, by id or URL. Shows the raw text, not the rendered HTML.

- `review` (text): Review id or URL.
- Plus the [shared flags](#shared-flags).

## user

Public profile and collection of a user.

### `sc user profile [username]`

A user's public profile: basics and their activity counters.

- `username` (text): Username. Optional: falls back to $SENSCRITIQUE_USER.
- Plus the [shared flags](#shared-flags).

### `sc user collection [username]`

A user's collection: what they marked done, and their rating for each.

A full collection can run past a thousand items; --all walks every one of
them under the rate limiter, which for a 1030-item collection takes
roughly 45 minutes.

- `username` (text): Username. Optional: falls back to $SENSCRITIQUE_USER.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--action` (CURRENT|DONE|RATING|RECENT|RECOMMEND|SHOPPING_LIST|WISH): Which action to filter by [done].
- `--genre-id` (integer): Restrict to this genre id.
- `--year` (integer): The year the user marked the work done, not the work's release year.
- `--keywords` (text): Filter by keywords.
- `--order` (DATE_RELEASE_DESC|LAST_ACTION_DESC|MY_RATING_DESC|POPULARITY_DESC|RATING_DESC|TITLE_ASC|USER_RATING_DESC): Server-side sort order.
- `--agenda`, `--no-agenda` (flag): Restrict to (or exclude) agenda items.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

## list

User-curated lists of works.

### `sc list show <list_id>`

Details about a list: its label, author, description and size.

- `list_id` (text): List id or URL.
- Plus the [shared flags](#shared-flags).

### `sc list items <list_id>`

The works on a list, in order, with each curator's annotation.

- `list_id` (text): List id or URL.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

## poll

SensCritique polls and their ranked works.

### `sc poll show <id_or_url>`

A poll's label, description, answers and participants.

- `id_or_url` (text): Poll id or URL.
- Plus the [shared flags](#shared-flags).

### `sc poll works <id_or_url>`

The works ranked in a poll, in order.

- `id_or_url` (text): Poll id or URL.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc poll browse`

Browse polls, across every universe unless one is given.

- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--sort-by` (ALL|NEW|COMPLETE|INCOMPLETE|NOT_STARTED): How to order the polls. COMPLETE, INCOMPLETE and NOT_STARTED are meaningless without authentication.
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc poll top`

The polls SensCritique is currently featuring.

- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

## person

People, companies and labels credited on works.

### `sc person show <person>`

A person's public profile: bio, professions, nationalities and dates.

Also covers companies, labels and studios, which SensCritique credits the
same way as people.

- `person` (text): Person id or URL.
- Plus the [shared flags](#shared-flags).

### `sc person works <person>`

Works credited to a person, company, label or studio.

- `person` (text): Person id or URL.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--profession` (text): Filter to one credit, e.g. 'directors' or 'actors'. See 'person show' for this person's valid tags.
- `--order` (DATE_OF_PRODUCTION_DESC|DATE_RELEASE_DESC|LAST_ACTION_DESC|MY_RATING_DESC|POPULARITY_DESC|RATING_DESC|SCOUT_RATING_DESC|TITLE_ASC): Server-side sort order. The per-user orders need a session and do nothing here.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

## top

SensCritique's own rankings.

### `sc top chart [universe]`

SensCritique's own top chart for a universe, such as the Top 111.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--subtype` (top-111|top-111-anime|top-100-of-top-10, default top-111): Which top chart to fetch.
- `--limit` (integer, default 20): How many items to fetch.
- `--offset` (integer, default 0): How many items to skip first.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc top ten [universe]`

The Top 100 of Top 10s list itself, not its entries: see list items <id>.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- Plus the [shared flags](#shared-flags).

## browse

Walk the catalogue by genre, release date, franchise or provider.

### `sc browse genres [universe]`

List a universe's genres.

Genre ids, never labels, are what 'browse genre' and a collection's genre
filter expect, and ids differ from one universe to another.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse genre [universe] [genre_id]`

Browse a universe's works, optionally narrowed to one genre.

A universe holds six figures of works, so --all here can mean a very long,
rate-limited walk when no genre id narrows it down.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `genre_id` (integer): A genre id from 'browse genres'. Omit for the whole universe.
- `--order` (DATE_RELEASE_DESC|LAST_ACTION_DESC|MY_RATING_DESC|POPULARITY_DESC|RATING_DESC|TITLE_ASC): Server-side sort order. The per-user orders need a session and do nothing here.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse release [universe]`

Browse a universe by release, most recent releases first.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--year` (integer): Narrow to one release year.
- `--sort-by` (POPULARITY|RATING): Server-side sort order.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse month <year> <month>`

Browse the works released in one calendar month.

- `year` (integer): Release year, e.g. 2025.
- `month` (integer): Release month, 1 to 12.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse day <year> <month> <day>`

Browse the works released on one date.

Backed by the API's misnamed 'productsByWeek' field, which really returns
the works released on one date, not a week. Most French releases land on
Wednesdays.

- `year` (integer): Release year, e.g. 2025.
- `month` (integer): Release month, 1 to 12.
- `day` (integer): Release day of the month.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse franchise <franchise_id>`

List the works of a franchise, such as a film series.

A franchise can span universes. Without --universe, works of universes
the library does not map yet are skipped leniently.

- `franchise_id` (integer): Franchise id: the /groupe/ URL segment, also Franchise.id on work details.
- `--universe`, `-u` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--order` (DATE_RELEASE_DESC|LAST_ACTION_DESC|MY_RATING_DESC|POPULARITY_DESC|RATING_DESC|TITLE_ASC): Server-side sort order. The per-user orders need a session and do nothing here.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse providers`

List the streaming services SensCritique knows about.

Provider ids feed 'browse streaming'.

- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

### `sc browse streaming [universe]`

Browse what is streaming, filtered like the site's streaming explorer.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--provider` (integer, repeatable): Provider id from 'browse providers'.
- `--genre` (integer, repeatable): Genre id from 'browse genres'.
- `--year` (integer, repeatable): Inclusive release year bounds, lowest then highest (pass twice).
- `--rating` (integer, repeatable): Inclusive rating bounds, lowest then highest (pass twice).
- `--country` (integer, repeatable): Country id.
- `--popular`, `--no-popular` (flag): Only popular works, or exclude them.
- `--order` (DATE_RELEASE_DESC|POPULARITY_DESC|RATING_DESC): Server-side sort order.
- `--limit` (integer): How many items to fetch [20].
- `--all` (flag): Fetch every item. Slow: the API is rate limited.
- `--strict` (flag): Exit 6 instead of skipping a malformed item.
- Plus the [shared flags](#shared-flags).

## discover

### `sc discover [universe]`

Draw suggestions from the site's discovery roulette.

- `universe` (movie|tv-show|book): movie, tv-show or book [$SENSCRITIQUE_UNIVERSE, else movie]
- `--mood` (AMBIGUOUS|ANGRY|ANIMALS|BAD_VIBES|CHRISTMAS|CRIME|ENGAGED|ESCAPE|FEAR|FIGHT|FOCUS|GOOD_VIBES|HUMOR|KIDS|LOVE|SUPERHERO|TIRED): Mood filter.
- `--type` (BANGER|DUD|GUILTY_PLEASURE|MID): Quality bucket: banger, dud, mid, or guilty pleasure.
- `--exclude` (integer, repeatable): Work id to exclude, repeatable.
- Plus the [shared flags](#shared-flags).
