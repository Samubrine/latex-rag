
import tempfile, subprocess, os, shutil

temp_dir = tempfile.mkdtemp()
subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", "https://github.com/texstudio-org/texstudio.git", temp_dir], check=True, stdout=subprocess.DEVNULL)
subprocess.run(["git", "-C", temp_dir, "sparse-checkout", "set", "completion"], check=True, stdout=subprocess.DEVNULL)

completion_dir = os.path.join(temp_dir, "completion")
all_files = os.listdir(completion_dir)

article_matches = [f for f in all_files if "article" in f.lower()]
math_matches = [f for f in all_files if "math" in f.lower()]
class_matches = [f for f in all_files if f.startswith("class-")]

with open("art_results.txt", "w", encoding="utf-8") as out:
    out.write(f"Article matches: {article_matches}\n")
    out.write(f"Math matches: {math_matches}\n")
    out.write(f"Class matches: {class_matches}\n")

shutil.rmtree(temp_dir)
