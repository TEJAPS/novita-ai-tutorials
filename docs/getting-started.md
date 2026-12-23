# Getting started

Install Git, Python 3.12, and uv from their official sites.

On Windows (PowerShell):

```powershell
git clone https://github.com/TEJAPS/novita-ai-tutorials.git
cd novita-ai-tutorials
cd 01-agent-sandbox-secure-code-execution
uv sync
Copy-Item .env.example .env
```

On macOS or Linux, use `cp .env.example .env` instead of `Copy-Item`.

Create an API key in your [Novita account](https://novita.ai/) and edit your local .env file. Never share it in recordings, commits, chat messages, or sandbox environment variables.

Each tutorial has its own Python environment. Run commands from the tutorial directory.

Cloud examples may incur usage costs. Start with short-lived sandboxes and verify cleanup.
