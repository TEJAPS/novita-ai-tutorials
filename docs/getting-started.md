# Getting started (shared setup)

Each tutorial is a separate uv project. You only need to install Git, uv and an editor once.

## 1. Prerequisites

Install [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/getting-started/installation/) and an editor (Cursor or VS Code with Python support). You do not need a local GPU, Conda, Docker or a local model download for tutorial 01.

Check the terminal:

```powershell
git --version
uv --version
python --version
```

A global Python 3.14 installation is fine: tutorial 01 uses its own Python 3.12. Teja validated the tutorial with global Python 3.14.2, project Python 3.12.12, uv 0.13.15, Cursor 2.2.44 and Windows. These are observed versions, not mandatory exact versions.

## 2. Clone and open the tutorial

```powershell
git clone https://github.com/TEJAPS/novita-ai-tutorials.git
cd novita-ai-tutorials
cd 01-agent-sandbox-secure-code-execution
uv python install 3.12
uv python pin 3.12
uv sync
uv run python --version
```

If already cloned, update using `git pull origin main` from the project and skip cloning. Run commands inside the relevant tutorial directory. `uv sync` creates or updates the local .venv and installs dependencies from pyproject.toml and uv.lock.

Verify key dependencies:

```powershell
uv pip show python-dotenv novita-sandbox openai streamlit pandas
uv run python -c "import dotenv; import novita_sandbox; print('Imports OK')"
```

## 3. Select the project interpreter in Cursor

Open the tutorial folder or the repository in Cursor. Press Ctrl+Shift+P, choose **Python: Select Interpreter**, then choose **Enter interpreter path** and browse to the tutorial's `.venv\Scripts\python.exe` on Windows (macOS/Linux: `.venv/bin/python`). Do not select the global Python or uv's base interpreter as a substitute for the environment. Use `uv run` in the terminal regardless of editor selection.

On Windows, verify the executable:

```powershell
uv run python -c "import sys; print(sys.executable)"
```

If the interpreter is missing, run uv sync first and refresh the interpreter list. No manual activation is necessary when using uv run.

## 4. Local configuration

Create an API key in your [Novita account](https://novita.ai/). Copy the example file only if .env does not already exist. Never overwrite a working key.

PowerShell:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Windows Command Prompt:

```bat
if not exist .env copy .env.example .env
```

macOS/Linux:

```bash
test -f .env || cp .env.example .env
```

Open .env locally and populate NOVITA_API_KEY with your own key. For tutorial 01, NOVITA_MODEL defaults to qwen/qwen4-35b-a3b; choose a supported model from your account if needed. The python-dotenv package lets application code load .env values into the local Python process; it is not a standalone service and requires no separate installation after uv sync. An existing environment variable can override the value loaded with load_dotenv's default behavior.

Never print the key, include it in a screenshot, upload it to the sandbox or commit it. Only .env.example belongs in Git. The repository ignores .env and .venv.

## 5. Reproducibility and cleanup

Run the tutorial's offline tests before live examples. Keep uv.lock versioned when dependencies change. Review `git status` and stage only intended files. Model calls and sandbox resources may incur costs. Use short-lived sandboxes and verify their cleanup. Stop Streamlit with Ctrl+C when finished.

Continue to [Tutorial 01](../01-agent-sandbox-secure-code-execution/).
