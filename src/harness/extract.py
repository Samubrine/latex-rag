import re

def extract_latex(text):
    if not isinstance(text, str):
        return ""
    text_clean = text.strip()
    # 1. Look for all fenced blocks ```(?:latex|tex)? ... ```
    fenced_blocks = re.findall(r"```(?:latex|tex)?[ \t]*\r?\n?(.*?)```", text_clean, re.S | re.I)
    if fenced_blocks:
        return max(fenced_blocks, key=len).strip()
    # 2. Look for unterminated fence ```(?:latex|tex)? ...
    m_open = re.search(r"^```(?:latex|tex)?[ \t]*\r?\n?(.*)$", text_clean, re.S | re.I)
    if m_open:
        candidate = m_open.group(1).strip()
        # strip any trailing fence if exists
        candidate = re.sub(r"```$", "", candidate).strip()
        return candidate
    # 3. No fences
    return text_clean
