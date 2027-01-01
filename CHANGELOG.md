# Changelog

All notable changes to LBTAS will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- The offline `scale` command in all four reference CLIs prints the six rating
  definitions without opening the ratings file.
- `--storage <path>` before the command selects a ratings file in the Rust and
  TypeScript CLIs, as in the Go CLI.

### Fixed

- The TypeScript CLI accepts only whole-number ratings from -1 to 4. It used
  to store `2.9` as 2 and `3abc` as 3. A rejected `add` now exits with status 1
  and leaves the ratings file unchanged, and the interactive prompt asks again.

### Fixed

- The Go `rate` command reads every category from one input buffer, so ratings
  piped in together are all stored. If input ends before every category is
  rated, it exits with status 1 and leaves the ratings file unchanged instead
  of prompting forever.

### Fixed

- The Python CLI no longer reports success when it cannot save. `add` and
  `rate` now exit with status 1 and name the ratings file, instead of printing
  a warning and returning 0 with nothing on disk. Python's
  `LevesonRatingSystem.save_to_file()` raises `OSError` rather than printing a
  warning, and a failed save leaves the in-memory ratings as they were. Saves
  write a temporary file and rename it over the store, so a failure partway
  through no longer truncates existing ratings. The file keeps its permissions
  and, where the system allows it, its owner, so one `add` run with `sudo` does
  not lock out later ones.

## [2.0.0] - 2026-06-28

Distribution release. **Breaking change to the read API:** ratings are no
longer averaged. A reputation is now the count of ratings at each level
(`-1`..`+4`) plus the total. See `CLAUDE.md` for the canonical model.

### Changed (breaking)

- **No averaging.** `view_ratings()` now returns a per-category distribution
  (`{distribution, total}`) instead of a mean. `generate_report()` returns
  overall, per-category, and per-exchange distributions. Removed
  `system_average`, `category_averages`, and the average-ranked
  `top_performers` / `bottom_performers`. Reputation is a distribution, never a
  mean — a single `-1` ("No Trust") is never diluted by surrounding praise.
- **License correction.** The authoritative license for LBTAS is and has been
  AGPL-3.0 (GNU **Affero** General Public License v3.0), consistent with NTARI's
  Licensing and Enforcement Strategy (P2-004). Any earlier MIT or plain
  `GPL-3.0` designation was a documentation error; the full AGPL-3.0 text is
  present as `LICENSE`, and every source header plus `init.py` now declare
  AGPL-3.0. Use under previously stated terms prior to this correction is
  honored; new derivative work follows AGPL-3.0.
- **Attribution clarified.** Professor Nancy Leveson, whose safety-critical
  software assessment methodology LBTAS adapts, has been informed of this work
  and does not endorse the application of her methodology to commerce
  assessment; she has not restricted NTARI's use of the underlying framework.
  LBTAS is an independent application of methods she developed for other
  purposes; any errors in the adaptation are NTARI's alone.

### Added

- **`harm_flagged`** in `generate_report()`: every exchange that received one or
  more `-1` ratings, sorted by `-1` count descending. `list` appends a
  `, Nx -1 No Trust` flag to any exchange that has a `-1`.
- **Reputation count as signal.** `view` and `report` surface the stored
  creation date as `In service since:` and label the total as transaction
  volume (`Total ratings (transaction volume): N`).
- **`CLAUDE.md`** — canonical guidance: the no-averaging rule, the
  count-as-signal rationale, the API surface (served on NTARIHQ), the mandatory
  `-1` comment (≤500 words, enforced at the API boundary), the event-store data
  model, and the authorization posture.

### Fixed

- **Build files renamed** to the names their toolchains expect:
  `view cargo.toml` → `Cargo.toml`, `view go.mod` → `go.mod`.
- **Python module renamed** `LBTAS.py` → `lbtas.py`, fixing the case mismatch
  with `init.py`'s `from .lbtas import …` that fails on case-sensitive Linux.
- **CSV export** uses a 1-based `index` column instead of a fabricated per-row
  timestamp; all four implementations share one header
  (`exchange,category,rating,index`).
- **TypeScript** `ExchangeData` typing no longer breaks `tsc --strict`.

### Notes

The four reference CLIs (`lbtas.py`, `lbtas.go`, `lbtas.rs`, `lbtas.ts`) were
migrated together and remain behaviourally identical. The CLI JSON storage shape
is unchanged (`exchange → { category: [int…], _metadata }`); distributions are
computed on read, so existing data files remain readable.

## [1.0.0]

Initial multi-language release: the `LevesonRatingSystem` class, the 6-point
scale from `-1` to `+4`, the four default criteria (reliability, usability,
performance, support), the interactive `rate_exchange()` workflow, and JSON file
storage — implemented in Python, Go, Rust, and TypeScript.

For the research framing of LBTAS, see the
[LBTAS whitepaper](https://www.ntari.org/post/lbtas-leveson-based-trade-assessment-scale).

---

[2.0.0]: https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale/releases/tag/v2.0.0
[1.0.0]: https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale/releases/tag/v1.0.0
