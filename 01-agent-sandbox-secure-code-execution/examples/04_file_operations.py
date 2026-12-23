"""Upload a synthetic CSV, process it remotely, download a text report."""
from pathlib import Path
from src.config import ROOT, SAMPLE_CSV
from src.sandbox_manager import DATA_PATH, managed_sandbox, upload_csv

with managed_sandbox(offline=False) as sandbox:
    upload_csv(sandbox, SAMPLE_CSV.read_bytes())
    result = sandbox.commands.run(
        f"python3 -c \"import csv; print(sum(1 for _ in csv.DictReader(open('{DATA_PATH}'))))\""
    )
    assert result.stdout.strip() == "12"
    report = "Sales rows: " + result.stdout.strip()
    sandbox.files.write("/tmp/tutorial_report.txt", report)
    downloaded = sandbox.files.read("/tmp/tutorial_report.txt")
    output = ROOT / "outputs" / "report.txt"
    output.parent.mkdir(exist_ok=True)
    output.write_text(downloaded, encoding="utf-8")
    print(downloaded)
    print("Saved:", output.relative_to(ROOT))
