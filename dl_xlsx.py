
import urllib.request, hashlib, os

# Target commit: 32accdb
# URL: https://raw.githubusercontent.com/knowledge-verse-ai/TeXpert/32accdb/TeXpert_Dataset.xlsx
# Or repository blob/raw
url = "https://github.com/knowledge-verse-ai/TeXpert/raw/32accdb/TeXpert_Dataset.xlsx"
os.makedirs("data/external", exist_ok=True)
dest = os.path.join("data", "external", "TeXpert_Dataset.xlsx")

print("Downloading from:", url)
urllib.request.urlretrieve(url, dest)

with open(dest, "rb") as f:
    h = hashlib.sha256(f.read()).hexdigest()

print("Computed SHA256:", h)
expected = "9f771cba6172edd5567de88e98b5ab0e07ff4014bbfc40e01d2fd86196c79681"
if h == expected:
    print("SHA256 MATCHES EXPECTED!")
else:
    print("SHA256 MISMATCH! Expected:", expected)
