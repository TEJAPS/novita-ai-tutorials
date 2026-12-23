"""Compare the local Python process with a Novita cloud sandbox."""

import hashlib
import json
import os
import platform
import shlex
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from novita_sandbox.code_interpreter import Sandbox


def print_environment(label: str, info: dict) -> None:
    print(f"\n--- {label} ---")
    for key, value in info.items():
        print(f"{key}: {value}")


def main() -> None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    if not os.environ.get("NOVITA_API_KEY"):
        raise SystemExit("Set NOVITA_API_KEY in the tutorial's local .env file.")

    # Create a harmless, unique marker locally. Cleanup is automatic.
    with tempfile.TemporaryDirectory(prefix="novita-demo-") as directory:
        marker = Path(directory) / "local_only.txt"
        marker.write_text("This is a synthetic local test file.", encoding="utf-8")

        local_info = {
            "Operating system": platform.system(),
            "Python version": platform.python_version(),
            "Hostname fingerprint": hashlib.sha256(
                platform.node().encode()
            ).hexdigest()[:12],
            "Working directory name": Path.cwd().name,
            "Demo marker exists": marker.is_file(),
        }
        print_environment("LOCAL MACHINE", local_info)

        # Look for the same relative marker path in the remote temp directory.
        # Only the generated directory name is sent, not the file or local path.
        remote_code = f"""
import hashlib
import json
import platform
import tempfile
from pathlib import Path

marker = Path(tempfile.gettempdir()) / {Path(directory).name!r} / "local_only.txt"
print(json.dumps({{
    "Operating system": platform.system(),
    "Python version": platform.python_version(),
    "Hostname fingerprint": hashlib.sha256(
        platform.node().encode()
    ).hexdigest()[:12],
    "Working directory name": Path.cwd().name,
    "Demo marker exists": marker.is_file(),
}}))
"""

        sandbox = Sandbox.create(
            timeout=120,
            network={"allow_public_traffic": False},
        )
        try:
            print(f"\nCreated sandbox: {sandbox.sandbox_id}")

            # shlex.quote safely wraps this fixed Python script for the remote shell.
            result = sandbox.commands.run(
                f"python3 -c {shlex.quote(remote_code)}"
            )
            if result.exit_code != 0:
                raise RuntimeError(f"Remote command failed: {result.stderr}")

            remote_info = json.loads(result.stdout)
            print_environment("NOVITA SANDBOX", remote_info)

            if remote_info["Demo marker exists"]:
                raise RuntimeError("Unexpected test marker in the remote temp directory.")

            print("\nResult: the local demo file was not found in the remote temp directory.")
            print("This demonstrates separate filesystem state for this test,")
            print("not a comprehensive verification of sandbox security.")
        finally:
            sandbox.kill()
            print("\nSandbox terminated.")


if __name__ == "__main__":
    main()
