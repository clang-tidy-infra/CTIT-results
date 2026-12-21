"""Small PR snapshots for review tools. Full diagnostic lists stay in runs/."""

import json
import posixpath
import re
from collections import defaultdict
from urllib.parse import quote

from .model import Run, diff
from .writer import Site, run_href


def snapshot(site: Site, run: Run) -> dict:
    data = run.data
    revision = data.get("llvm_revision") or ""
    base, _, digest = revision.partition("+patch:")
    baseline = (data.get("baseline") or {}).get("llvm_revision")
    complete = run.status == "COMPLETED" and bool(run.projects)
    projects: list[dict] = []
    comparable = 0
    for name, project in run.projects.items():
        previous = (run.baseline or {}).get(name)
        complete &= project.status == "COMPLETED"
        added = None
        if (
            previous
            and baseline == base
            and base
            and previous.status == project.status == "COMPLETED"
        ):
            comparable += 1
            # diff returns the original objects, including individual duplicates.
            added = {id(d) for d in diff(previous.diagnostics, project.diagnostics)[0]}
        examples = []
        source = run.sources.get(name)
        for d in project.diagnostics:
            if d.verdict != "FP":
                continue
            path = posixpath.normpath(d.file)
            url = None
            if source and not path.startswith(("../", "/")):
                url = f"{source}/{quote(path)}#L{d.line}"
            examples.append(
                {
                    "file": d.file,
                    "line": d.line,
                    "column": d.column,
                    "message": d.message,
                    "url": url,
                    "change": (
                        "unknown"
                        if added is None
                        else "new" if id(d) in added else "existing"
                    ),
                }
            )
        projects.append(
            {
                "name": name,
                "status": project.status,
                "warnings": len(project.diagnostics),
                "examples": examples,
            }
        )
    fp = run.total("FP")
    tp = run.total("TP")
    return {
        "id": run.id,
        "report": run_href(run),
        "json": site.results_url(run),
        "date": data["started_at"],
        "check": run.check,
        "arch": data.get("runner_arch"),
        "config": data.get("check_config") or {},
        "toolchain": run.toolchain,
        "llvm_revision": revision,
        "patch": digest if re.fullmatch("[0-9a-f]{64}", digest) else None,
        "status": run.status,
        "complete": complete,
        "baseline": baseline,
        "comparable": comparable,
        "project_count": len(run.projects),
        "warnings": run.total(),
        "fp": fp,
        "tp": tp,
        "unclassified": run.total() - fp - tp,
        "new": sum(e["change"] == "new" for p in projects for e in p["examples"]),
        "existing": sum(
            e["change"] == "existing" for p in projects for e in p["examples"]
        ),
        "projects": sorted(projects, key=lambda p: not p["examples"]),
    }


def build_api(site: Site, runs: list[Run]) -> None:
    api = site.out / "api"
    (api / "pr").mkdir(parents=True, exist_ok=True)
    index: dict[int, list[dict]] = defaultdict(list)
    records: dict[int, list[dict]] = defaultdict(list)
    seen = set()
    for run in reversed(runs):
        if not run.pr:
            continue
        row = snapshot(site, run)
        key = json.dumps(
            [
                run.pr,
                row["patch"],
                run.check,
                row["arch"],
                row["config"],
                run.toolchain,
            ],
            sort_keys=True,
        )
        records[run.pr].append(row)
        if key in seen:
            row["repeat"] = True
            del row["projects"]
            continue
        seen.add(key)
        summary = {k: v for k, v in row.items() if k != "projects"}
        summary["groups"] = {
            p["name"]: len(p["examples"]) for p in row["projects"] if p["examples"]
        }
        summary["new_examples"] = [
            {"project": p["name"], **example}
            for p in row["projects"]
            for example in p["examples"]
            if example["change"] == "new"
        ]
        index[run.pr].append(summary)
    for pr, rows in records.items():
        (api / f"pr/{pr}.json").write_text(
            json.dumps({"pr": pr, "runs": rows}, separators=(",", ":"))
        )
    (api / "index.json").write_text(json.dumps(index, separators=(",", ":")))
