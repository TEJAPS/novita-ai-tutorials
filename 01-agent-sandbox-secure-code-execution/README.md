# 01 — Building an AI Agent with Novita Agent Sandbox for Secure Code Execution

**Status:** Starter project; the AI agent and UI will be developed in subsequent steps.

## Goal

Build an AI data analyst that receives a question about a synthetic CSV, generates Python through an LLM, executes it in a cloud sandbox, and returns grounded results.

## Learning path

1. Create a sandbox and run a fixed Python command.
2. Explore lifecycle, file operations, isolation and execution errors.
3. Connect a Novita LLM and define the code execution tool.
4. Add bounded tool calling, error recovery and output validation.
5. Build a data analysis application and test it.

## First smoke test

From this directory:

```powershell
uv sync
Copy-Item .env.example .env
```

Set `NOVITA_API_KEY` in the local .env file. Then run:

```powershell
uv run python examples/01_basic_sandbox.py
```

Expected output: `42`. The initial example executes only a fixed command remotely and terminates its sandbox in a finally block.

This example has not yet been live-tested against a Novita account. The SDK minimum is based on the December 22 authentication update; versions will be locked after local verification.

## Security boundary

- No local execution of generated code.
- No API keys intentionally passed to the sandbox.
- Disable public access to mapped ports explicitly. This is not the same as disabling outbound network access.
- Use short lifetimes, bounded execution and cleanup.
- Use synthetic data only in this tutorial; additional controls are needed before accepting arbitrary untrusted input.

## Official documentation

- [Install the SDK](https://docs.novita.ai/guides/sandbox-installation)
- [Create a sandbox](https://docs.novita.ai/guides/sandbox-create)
- [Access authentication update](https://docs.novita.ai/changelog/22-12-26)
