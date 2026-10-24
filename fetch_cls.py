
import tempfile, subprocess, os, shutil

temp_dir = tempfile.mkdtemp()
print("Cloning to temp dir:", temp_dir)

subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", "https://github.com/texstudio-org/texstudio.git", temp_dir], check=True)
subprocess.run(["git", "-C", temp_dir, "sparse-checkout", "set", "completion"], check=True)

completion_dir = os.path.join(temp_dir, "completion")
out_cls_dir = os.path.join("data", "cwl_cls")
os.makedirs(out_cls_dir, exist_ok=True)

targets = [
    "class-article.cwl",
    "class-report.cwl",
    "class-book.cwl",
    "class-letter.cwl",
    "class-beamer.cwl",
    "latex-document.cwl",
    "latex-mathsymbols.cwl"
]

found = []
missing = []

for t in targets:
    src = os.path.join(completion_dir, t)
    dst = os.path.join(out_cls_dir, t)
    if os.path.exists(src):
        shutil.copyfile(src, dst)
        found.append(t)
    else:
        # Check if there are similar files in completion_dir
        matches = [f for f in os.listdir(completion_dir) if t.split(".")[0] in f.lower()]
        missing.append((t, matches))

shutil.rmtree(temp_dir)
print("Found files:", found)
print("Missing files:", missing)
