def build_prompt_B1(task):
    """Zero-shot baseline prompt template."""
    return f"You are a LaTeX expert. Generate complete, compilation-safe LaTeX code for the following task:\n\nTask: {task['instruction']}\n\nReturn ONLY the LaTeX code block."

def build_prompt_B2(task):
    raise NotImplementedError("Claude will write prompt B2")

def build_prompt_B3(task):
    raise NotImplementedError("Claude will write prompt B3")

def build_prompt_OursA(task):
    raise NotImplementedError("Claude will write prompt OursA")

def build_prompt_OursFull(task):
    raise NotImplementedError("Claude will write prompt OursFull")
