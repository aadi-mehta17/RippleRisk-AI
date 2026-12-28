"""Reproduce the local supplier case studies and their dashboard exhibit."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
stages = ["hero_shutdown_case", "compare_disruptions", "customer_share_study",
          "non_lumax_study", "product_match_study", "supplier_window_audit", "supplier_graph_model", "publish_supplier_study"]

if __name__ == "__main__":
    for stage in stages:
        print(f"Running {stage}", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / f"{stage}.py")],
                       cwd=ROOT, check=True)
    subprocess.run([sys.executable, "-m", "unittest", "test_supplier_research"],
                   cwd=ROOT, check=True)
