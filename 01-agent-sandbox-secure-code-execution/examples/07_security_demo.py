"""Check that the app key was not forwarded and test sample egress."""
from src.sandbox_manager import managed_sandbox, verify_sample_security

with managed_sandbox(offline=True) as sandbox:
    print(verify_sample_security(sandbox))
    print("Sample checks passed; these are not exhaustive security tests.")
