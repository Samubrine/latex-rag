import os
import json
import hashlib
from datetime import datetime, timezone

class RunLogger:
    def __init__(self, run_id, base_dir="runs"):
        self.run_id = run_id
        self.run_dir = os.path.join(base_dir, run_id)
        self.raw_dir = os.path.join(self.run_dir, "raw")
        self.log_file = os.path.join(self.run_dir, "run.jsonl")

        if os.path.exists(self.run_dir):
            raise FileExistsError(f"Refusing to overwrite existing run directory: {self.run_dir}")

        os.makedirs(self.raw_dir, exist_ok=True)

    def log(self, task_id, model_id, route, arm, prompt_sha256, raw_output):
        output_sha256 = hashlib.sha256(raw_output.encode("utf-8")).hexdigest()
        raw_file = os.path.join(self.raw_dir, f"{task_id}.txt")
        with open(raw_file, "w", encoding="utf-8") as f:
            f.write(raw_output)

        entry = {
            "run_id": self.run_id,
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "model_id": model_id,
            "route": route,
            "arm": arm,
            "task_id": task_id,
            "prompt_sha256": prompt_sha256,
            "output_sha256": output_sha256,
            "raw_path": raw_file
        }

        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        return entry
