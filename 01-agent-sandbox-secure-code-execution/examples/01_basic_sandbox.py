"""Run a fixed Python command inside a short-lived Novita sandbox."""

import os
from pathlib import Path

from dotenv import load_dotenv
from novita_sandbox.code_interpreter import Sandbox


def main() -> None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    if not os.environ.get("NOVITA_API_KEY"):
        raise SystemExit("Set NOVITA_API_KEY in the tutorial's local .env file.")

    sandbox = Sandbox.create(
        timeout=120,
        network={"allow_public_traffic": False},
    )
    try:
        result = sandbox.commands.run("python3 -c 'print(6 * 7)'")
        if result.exit_code != 0:
            raise RuntimeError("Sandbox command failed.")
        print(result.stdout.strip())
    finally:
        sandbox.kill()


if __name__ == "__main__":
    main()
