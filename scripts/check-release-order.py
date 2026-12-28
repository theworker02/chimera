"""Check both upload lists against the local Cargo workspace without publishing."""

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_order(script: str, declaration: str) -> list[str]:
    text = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    block = text.split(declaration, 1)[1].split(")", 1)[0]
    return re.findall(r'^\s*"?([a-z0-9_-]+)"?,?\s*$', block, re.MULTILINE)


def main() -> None:
    metadata = json.loads(
        subprocess.check_output(
            [
                "cargo",
                "metadata",
                "--locked",
                "--offline",
                "--no-deps",
                "--format-version",
                "1",
            ],
            cwd=ROOT,
        )
    )
    packages = {p["name"]: p for p in metadata["packages"] if p["publish"] != []}
    orders = {
        "Bash": read_order("publish-crates.sh", "CRATES=("),
        "PowerShell": read_order("publish-crates.ps1", "$Crates = @("),
    }
    errors = []
    for label, order in orders.items():
        seen = set()
        for name in order:
            if name in seen or name not in packages:
                errors.append(f"{label}: duplicate or unexpected package {name}")
                continue
            for dep in packages[name]["dependencies"]:
                if dep.get("path") and dep["kind"] != "dev" and dep["name"] not in seen:
                    errors.append(f"{label}: {name} requires {dep['name']} first")
            seen.add(name)
        for missing in sorted(packages.keys() - seen):
            errors.append(f"{label}: missing {missing}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Verified both upload orders for {len(packages)} packages.")


if __name__ == "__main__":
    main()
