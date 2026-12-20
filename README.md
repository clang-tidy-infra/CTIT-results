# CTIT Results

This repository stores the results of the
[Clang-Tidy Integration Tester](https://github.com/clang-tidy-infra/CTIT)
(CTIT) and builds the website that shows them:
<https://clang-tidy.com/CTIT-results/>.

CTIT commits the files under `runs/` and `timings/` automatically. To test
your own clang-tidy change, follow the instructions in the
[CTIT repository](https://github.com/clang-tidy-infra/CTIT).

## PR API

The site builds `api/index.json` keyed by LLVM PR number and `api/pr/<number>.json`
with `pr` and `runs` (newest first). The index groups possible false positives
by project. Per-PR records include AI FP examples with source links when built
with `--ctit`. The report and original JSON contain all other diagnostics.
Only the latest run per patch, check, architecture, options and toolchain enters
the index. Older attempts remain in history as `repeat` without project details.

`patch` is the SHA-256 suffix of `llvm_revision`, or null. `new` and `existing`
compare diagnostics, regardless of verdict, against the embedded baseline at
the same LLVM base for projects completed on both sides. Other examples have
`change: unknown`. An incomplete run or unclassified warnings can hide issues.

## Runs

Each CTIT run writes one JSON file:

```text
runs/YYYY/MM/pr-<number>-<github-run-id>-<attempt>-<architecture>.json
runs/YYYY/MM/main-<check>-<github-run-id>-<attempt>-<architecture>.json
```

The `main-` form is for runs without a pull request, which test a check on
unpatched LLVM.

## Check timings

The daily check timings run writes one JSON file:

```text
timings/YYYY/MM/<YYYY-MM-DD>-<github-run-id>-<attempt>-<architecture>.json
```

The per-project check times are stored by column:
`project_checks[<project>][i]` is the time of `check_names[i]`, or `null` if
that check did not run on the project.

## Building the site

The site is built by `site/build.py`, which needs only Python. GitHub Pages
rebuilds it on every push to `main` that changes `runs/`, `timings/`, or
`site/`. To build it locally:

```bash
python3 site/build.py --results . --out _site
```

Pass `--ctit <path to a CTIT clone>` to link warnings to the project sources.
The build reads the clone's history of `testers/projects.json`, so it needs
`git` and the full commit history.
