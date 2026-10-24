
import tempfile, subprocess, os

temp_dir = tempfile.mkdtemp()
subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", "https://github.com/texstudio-org/texstudio.git", temp_dir], check=True)
subprocess.run(["git", "-C", temp_dir, "sparse-checkout", "set", "completion"], check=True)

completion_dir = os.path.join(temp_dir, "completion")
all_files = os.listdir(completion_dir)

article_matches = [f for f in all_files if "article" in f.lower()]
math_matches = [f for f in all_files if "math" in f.lower()]
class_matches = [f for f in all_files if f.startswith("class-")]

print("Article matches:", article_matches)
print("Math matches:", math_matches)
print("Class matches:", class_matches)

shutil_rm = True
import shutil
shutil.rmtree(temp_dir)
