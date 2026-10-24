
import tempfile, subprocess, os, shutil, glob

# Let's clone completion sparse folder outside workspace
temp_dir = tempfile.mkdtemp()
print("Cloning to temp dir:", temp_dir)

subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", "https://github.com/texstudio-org/texstudio.git", temp_dir], check=True)
subprocess.run(["git", "-C", temp_dir, "sparse-checkout", "set", "completion"], check=True)

completion_dir = os.path.join(temp_dir, "completion")
out_inc_dir = os.path.join("data", "cwl_inc")
os.makedirs(out_inc_dir, exist_ok=True)

# Helper to find unconditional includes from a cwl file
def get_unconditional_includes(filepath):
    incs = []
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        stack = []
        for line in f:
            s = line.strip()
            if s.startswith("#ifOption:"):
                stack.append(s[len("#ifOption:"):].strip())
            elif s.startswith("#endif"):
                if stack:
                    stack.pop()
            elif s.startswith("#include:"):
                if not stack:
                    dep = s[len("#include:"):].strip().split()[0].split('#')[0].strip()
                    if dep:
                        incs.append(dep)
    return incs

# Seed with packages from data/packages.txt
with open(os.path.join("data", "packages.txt"), "r", encoding="utf-8") as f:
    packages = [line.strip() for line in f if line.strip()]

# Depth 1 includes
depth1 = {}
for pkg in packages:
    cwl_path = os.path.join("data", "cwl", f"{pkg}.cwl")
    if os.path.exists(cwl_path):
        for dep in get_unconditional_includes(cwl_path):
            if dep not in packages and dep not in depth1:
                depth1[dep] = pkg

print(f"Depth 1 non-base packages to fetch: {len(depth1)}")

# Fetch depth 1
depth2 = {}
for dep, parent in depth1.items():
    src_file = os.path.join(completion_dir, f"{dep}.cwl")
    dst_file = os.path.join(out_inc_dir, f"{dep}.cwl")
    if os.path.exists(src_file):
        shutil.copyfile(src_file, dst_file)
        # check depth 2
        for dep2 in get_unconditional_includes(dst_file):
            if dep2 not in packages and dep2 not in depth1 and dep2 not in depth2:
                depth2[dep2] = dep
    else:
        print(f"  Warning: {dep}.cwl not found in completion/")

print(f"Depth 2 non-base packages to fetch: {len(depth2)}")
for dep, parent in depth2.items():
    src_file = os.path.join(completion_dir, f"{dep}.cwl")
    dst_file = os.path.join(out_inc_dir, f"{dep}.cwl")
    if os.path.exists(src_file):
        shutil.copyfile(src_file, dst_file)
    else:
        print(f"  Warning: {dep}.cwl not found in completion/")

# Clean up temp dir
shutil.rmtree(temp_dir)
print("Cleaned up temp dir. Done fetching include closure!")
