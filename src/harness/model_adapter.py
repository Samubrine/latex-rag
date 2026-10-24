from abc import ABC, abstractmethod

class BaseModelAdapter(ABC):
    @abstractmethod
    def generate(self, prompt, model_id, params=None):
        pass

class MockModel(BaseModelAdapter):
    def __init__(self, task_lookup=None):
        self.task_lookup = task_lookup or {}

    def generate(self, prompt, model_id, params=None):
        params = params or {}
        mode = params.get("mode", "reference")
        task_id = params.get("task_id")

        task = self.task_lookup.get(task_id, {})
        ref = task.get("reference_code", "\\documentclass{article}\n\\begin{document}\nHello\n\\end{document}")

        if mode == "broken":
            text = ref.replace("\\begin{document}", "\\begin{undefined_broken_env}")
        else:
            text = ref

        return {
            "text": text,
            "raw": text,
            "meta": {
                "model_id": model_id,
                "mode": mode,
                "task_id": task_id
            }
        }

class CliModel(BaseModelAdapter):
    def generate(self, prompt, model_id, params=None):
        raise NotImplementedError("fill in after route is chosen")
