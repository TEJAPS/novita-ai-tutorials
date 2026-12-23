"""Demonstrate Python errors, timeout and recovery."""
from src.sandbox_manager import managed_sandbox, execute_python

with managed_sandbox(offline=True) as sandbox:
    failure = execute_python(sandbox, "print(1 / 0)")
    print("Expected failure:", failure.as_dict())
    assert failure.exit_code != 0 and "ZeroDivisionError" in failure.stderr
    slow = execute_python(sandbox, "import time; time.sleep(30)")
    print("Expected timeout:", slow.as_dict())
    assert slow.exit_code == 124
    fixed = execute_python(sandbox, "print(1 / 2)")
    print("Recovered:", fixed.as_dict())
    assert fixed.exit_code == 0
