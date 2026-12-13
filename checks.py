import os
import sys
import subprocess
from pathlib import Path

CHECKS = [
    "black --check --diff src tests",
    "flake8 src --extend-ignore=CCR001",
    "flake8 src --max-cognitive-complexity=7 --select=CCR001",
    "pyrefly check",
    "vulture src vulture_whitelist.py",
    "bandit -r src",
    "pytest -q",
]
AUDIT = ["vulture tests", "bandit -r tests"]


def run(command: str) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, "-m", *command.split()],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "NO_COLOR": "1"},
    )
    output = result.stdout.replace(str(Path.cwd()), ".")
    print(command, result.returncode, flush=True)
    return result.returncode, output


def main() -> int:
    report = ["# Статический анализ и тесты", ""]
    failed = False
    for cmd in CHECKS + AUDIT:
        if cmd == AUDIT[0]:
            report.extend(["## Дополнительный анализ тестов", ""])
        code, output = run(cmd)
        if cmd in CHECKS or code not in (0, 1 if cmd.startswith("bandit") else 3):
            failed |= code != 0
        report.extend(
            [
                f"### `{cmd}`",
                "",
                f"Код возврата {code}",
                "",
                "```text",
                output.rstrip() or "Нет замечаний",
                "```",
                "",
            ]
        )
    Path("report.md").write_text("\n".join(report), encoding="utf-8")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
