# 01 — Building an AI Agent with Novita Agent Sandbox for Secure Code Execution

An independent tutorial implementing an AI analyst that calls a Python execution tool in a Novita cloud sandbox. Examples 01 and 02 have been successfully run by Teja. Remaining examples and the complete agent require live validation.

## Run from this directory (PowerShell)

```powershell
uv sync
uv run python -m unittest discover -s tests -v
uv run python -m examples.03_sandbox_lifecycle
uv run python -m examples.04_file_operations
uv run python -m examples.05_code_execution
uv run python -m examples.06_error_handling
uv run python -m examples.07_security_demo
uv run python -m examples.08_llm_integration
uv run python -m examples.09_agent_tool_calling
uv run streamlit run app.py --server.address 127.0.0.1
```

Keep your existing .env file. Set NOVITA_MODEL to a tool-capable model available on your Novita key if the default qwen/qwen3-coder-30b-a3b-instruct is not accessible. If a model is unavailable, run `uv run python -m examples.08_list_models` to list your accessible model IDs, then select a model documented to support function calling. The expanded project dependencies require regenerating uv.lock using uv sync; commit the new lockfile after successful installation.

## Expected results

- 03: sandbox creation latency, session-ok, cleanup.
- 04: 12 sales rows; downloaded outputs/report.txt.
- 05: 5050.
- 06: ZeroDivisionError, timeout code 124, and successful retry (0.5).
- 07: key not present and sample TLS handshake unavailable (TCP handshake status is reported separately).
- 08: LLM response (NOVITA_OK expected).
- 09: tool execution and total revenue of 763500 from the sample dataset; inspect model results.
- App: data preview, grounded response, optional chart, tool trace.

## Security and scope

Only synthetic data. Never pass secrets or private data to the sandbox. The agent requests no outbound internet access, explicitly sets the documented deny-all CIDR, and disables anonymous public port access. The sample uses a certificate-validated TLS handshake rather than treating TCP connection establishment alone as evidence of access. Unexpected TLS protocol/certificate errors fail closed. If the SDK rejects the egress option, stop and verify the installed SDK; do not silently enable internet access for generated code. The agent refuses to begin if a sample credential or egress check fails; this probe is not exhaustive. Fixed-command examples 03 and 04 do not request outbound restrictions. Sandboxes have a finite lifetime; each generated command has a foreground timeout, limited file output, and the agent caps tool calls and model rounds. The app runs locally, not as a public multi-tenant service. This is a teaching implementation, not a security audit or production assurance.

## References

- [Novita SDK](https://docs.novita.ai/guides/sandbox-installation)
- [Create Sandbox](https://docs.novita.ai/guides/sandbox-create)
- [Access authentication update](https://docs.novita.ai/changelog/22-12-26)
- [Sandbox internet access](https://docs.novita.ai/guides/sandbox-internet-access)
- [LLM API overview](https://docs.novita.ai/api-reference/api-reference-overview)
