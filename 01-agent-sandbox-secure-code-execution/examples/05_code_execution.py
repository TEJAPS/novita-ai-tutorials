"""Run Python supplied as a string, not locally."""
from src.sandbox_manager import managed_sandbox, execute_python

with managed_sandbox(offline=True) as sandbox:
    result = execute_python(sandbox, "print(sum(range(1, 101)))")
    print(result.as_dict())
    assert result.exit_code == 0 and result.stdout.strip() == "5050"
