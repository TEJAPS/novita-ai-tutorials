"""Measure provisioning and verify state across separate commands."""
from time import perf_counter
from src.sandbox_manager import managed_sandbox

start = perf_counter()
with managed_sandbox(offline=False) as sandbox:
    print("Sandbox ID:", sandbox.sandbox_id)
    print(f"Observed create latency: {(perf_counter() - start)*1000:.0f} ms")
    sandbox.commands.run("printf session-ok > /tmp/tutorial_state.txt")
    result = sandbox.commands.run("cat /tmp/tutorial_state.txt")
    assert result.stdout.strip() == "session-ok"
    print("Session state:", result.stdout.strip())
print("Sandbox terminated.")

# SDK versions can differ in their status helper. Report only what is verified.
if hasattr(sandbox, "is_running"):
    try:
        running = sandbox.is_running()
    except Exception as exc:
        print("Post-termination status unavailable:", type(exc).__name__)
    else:
        print("Post-termination running:", running)
        assert running is False
