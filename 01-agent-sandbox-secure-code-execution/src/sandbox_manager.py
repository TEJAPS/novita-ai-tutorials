"""One short-lived sandbox per task; generated Python never executes locally."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import shlex
import json
import uuid

from .config import MAX_CSV_BYTES, load_config

DATA_PATH = "/tmp/tutorial_sales.csv"
MAX_CODE_CHARS = 12_000
MAX_OUTPUT_CHARS = 8_000
COMMAND_SECONDS = 12


@contextmanager
def managed_sandbox(*, lifetime=180, offline=True):
    from novita_sandbox.code_interpreter import Sandbox

    load_config()
    options = {"timeout": lifetime, "network": {"allow_public_traffic": False}}
    if offline:
        # Do not silently fall back to a sandbox with outbound internet access.
        options["allow_internet_access"] = False
    sandbox = Sandbox.create(**options)
    try:
        yield sandbox
    finally:
        sandbox.kill()


@dataclass
class Execution:
    exit_code: int
    stdout: str
    stderr: str

    def as_dict(self):
        return asdict(self)


def upload_csv(sandbox, data: bytes):
    if not data or len(data) > MAX_CSV_BYTES:
        raise ValueError("CSV must be nonempty and at most 100 KB.")
    text = data.decode("utf-8-sig")
    sandbox.files.write(DATA_PATH, text)


def execute_python(sandbox, code: str) -> Execution:
    """Execute a script in Linux with a time and output budget."""
    if not isinstance(code, str) or not code.strip() or len(code) > MAX_CODE_CHARS:
        raise ValueError("Python code must contain 1–12000 characters.")
    prefix = "/tmp/novita_" + uuid.uuid4().hex
    script, stdout, stderr = (prefix + suffix for suffix in (".py", ".out", ".err"))
    sandbox.files.write(script, code)
    # The shell command is fixed except for internally generated paths.
    # ulimit limits regular file sizes; timeout bounds the foreground process.
    command = (
        f"(ulimit -f 64; timeout -k 2s {COMMAND_SECONDS}s "
        f"python3 -I {shlex.quote(script)}) "
        f">{shlex.quote(stdout)} 2>{shlex.quote(stderr)}; "
        "rc=$?; "
        f"printf '%s\\n' \"$rc\"; "
        f"head -c {MAX_OUTPUT_CHARS} {shlex.quote(stdout)}; "
        "printf '\\n---STDERR---\\n'; "
        f"head -c {MAX_OUTPUT_CHARS} {shlex.quote(stderr)}"
    )
    result = sandbox.commands.run(command, timeout=25)
    if result.exit_code != 0:
        return Execution(result.exit_code, "", str(result.stderr)[:MAX_OUTPUT_CHARS])
    first, sep, rest = result.stdout.partition("\n")
    out, marker, err = rest.rpartition("\n---STDERR---\n")
    if not sep or not marker:
        raise RuntimeError("Unexpected sandbox output protocol.")
    return Execution(int(first), out[:MAX_OUTPUT_CHARS], err[:MAX_OUTPUT_CHARS])


def verify_sample_security(sandbox):
    """Fail closed if the credential or a sample external connection is present."""
    code = """
import os
import json
import socket
result = {"novita_key_present": bool(os.getenv("NOVITA_API_KEY"))}
try:
    with socket.create_connection(("example.com", 443), timeout=3):
        result["sample_egress_reachable"] = True
except OSError:
    result["sample_egress_reachable"] = False
print(json.dumps(result))
"""
    execution = execute_python(sandbox, code)
    if execution.exit_code != 0:
        raise RuntimeError("Sandbox security probe did not finish.")
    details = json.loads(execution.stdout)
    # Report only booleans, never the key itself or other environment variables.
    if not isinstance(details, dict):
        raise RuntimeError("Invalid security probe response; refusing generated code.")
    key_present = details.get("novita_key_present")
    reachable = details.get("sample_egress_reachable")
    if type(key_present) is not bool or type(reachable) is not bool:
        raise RuntimeError("Invalid security probe response; refusing generated code.")
    if key_present or reachable:
        raise RuntimeError(
            "Sandbox security probe failed; refusing generated code. "
            f"novita_key_present={key_present}, "
            f"sample_egress_reachable={reachable}"
        )
    return details
