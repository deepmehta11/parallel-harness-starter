"""Run two trusted local builders, assemble their outputs and check one export."""

import argparse
import csv
import io
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

FIXTURES = Path(__file__).resolve().parent / "fixtures"
ORDER = {"id": "A17", "item": "Tea, green"}
OWNERS = {"api": "api.py", "download": "download.py"}


def build(role: str, workspace: Path, mismatch: bool) -> None:
    """Replace this fixture writer with a trusted builder for each role."""
    filename = OWNERS[role]
    source = (FIXTURES / filename).read_text(encoding="utf-8")
    if mismatch and role == "download":
        source = source.replace('"orders"', '"rows"')
    (workspace / filename).write_text(source, encoding="utf-8")


def execute(workspace: Path, role: str, payload: str = "") -> str:
    result = subprocess.run(
        [sys.executable, "-I", "-B", OWNERS[role]],
        cwd=workspace,
        env={},
        input=payload,
        text=True,
        capture_output=True,
        timeout=10,
        check=True,
    )
    return result.stdout


def check_export(output: str) -> None:
    rows = list(csv.DictReader(io.StringIO(output)))
    if rows != [ORDER]:
        raise ValueError(f"expected order {ORDER['id']} in the CSV, got {rows!r}")


def task(role: str, workspace: Path, mismatch: bool) -> bytes:
    workspace.mkdir()
    build(role, workspace, mismatch)
    artifact = workspace / OWNERS[role]
    if (
        artifact.is_symlink()
        or not artifact.is_file()
        or list(workspace.iterdir()) != [artifact]
    ):
        raise ValueError(f"{role} must produce only {artifact.name}")

    candidate = artifact.read_bytes()
    if role == "api":
        if json.loads(execute(workspace, role)) != {"orders": [ORDER]}:
            raise ValueError("unexpected API response")
    else:
        # This mock shares the download handler's assumption about the field name.
        mock = {"rows" if mismatch else "orders": [ORDER]}
        check_export(execute(workspace, role, json.dumps(mock)))
    return candidate


def run(root: Path, mismatch: bool) -> None:
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {role: pool.submit(task, role, root / role, mismatch) for role in OWNERS}
        outputs = {role: job.result() for role, job in jobs.items()}
    print("PASS  API returns order A17")
    print("PASS  Download exports A17 from its mock")

    merged = root / "combined"
    merged.mkdir()
    for role, data in outputs.items():
        with (merged / OWNERS[role]).open("xb") as file:
            file.write(data)

    # No mock here. Only the API's actual response can reach the download handler.
    payload = execute(merged, "api")
    check_export(execute(merged, "download", payload))
    print("PASS  Combined export contains order A17")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mismatch",
        action="store_true",
        help="Make the download handler and its mock expect rows instead of orders.",
    )
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as directory:
            run(Path(directory), args.mismatch)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"BLOCKED  {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
