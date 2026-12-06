#!/usr/bin/env python3
"""Build and compile-verify the E3 multi-hop fault benchmark (n=40, 10 per family).

Each item pairs:
- broken_code: contains a multi-hop constraint fault (option_dep, conflicts_with,
  load_before, class_only)
- golden_code: minimal constraint-satisfying fix

Every item is verified with pdflatex (TL2023 primary + TL2026 robustness) so that:
1) broken_code FAILS to compile (rc != 0), AND
2) golden_code COMPILES (rc == 0).
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "e1"))
from error_guidance import GraphKnowledge, format_prompt_guidance

TL2023 = r"D:\texlive\2023\bin\windows\pdflatex.exe"
TL2026 = r"D:\texlive\2026\bin\windows\pdflatex.exe"


def make_items() -> list[dict]:
    items: list[dict] = []

    # 1. option_dep (10 items: 5 xcolor[table]->colortbl, 5 xcolor[dvipsnames/svgnames])
    table_specs = [
        ("E3_OPT_01", "Create a striped summary table of quarterly revenue with a gray header row.",
         "\\begin{tabular}{lrr}\n\\hline\n\\rowcolor{gray!25} Quarter & Revenue & Margin \\\\\n\\hline\nQ1 & 120 & 18\\% \\\\\nQ2 & 145 & 21\\% \\\\\n\\hline\n\\end{tabular}"),
        ("E3_OPT_02", "Create a comparison table using alternating row colors via \\rowcolors.",
         "\\rowcolors{2}{blue!10}{white}\n\\begin{tabular}{lll}\n\\hline\nModel & Params & Status \\\\\n\\hline\nAlpha & 2B & Ready \\\\\nBeta & 7B & Queued \\\\\nGamma & 13B & Done \\\\\n\\hline\n\\end{tabular}"),
        ("E3_OPT_03", "Highlight specific status cells in a tabularx table using \\cellcolor.",
         "\\begin{tabularx}{0.9\\linewidth}{lXc}\n\\hline\nTask & Description & Result \\\\\n\\hline\nBuild & Compile pipeline & \\cellcolor{green!20}PASS \\\\\nAudit & Check hashes & \\cellcolor{yellow!25}WARN \\\\\n\\hline\n\\end{tabularx}",
         "\\usepackage{tabularx}\n"),
        ("E3_OPT_04", "Highlight an entire key column in a matrix table using \\columncolor.",
         "\\begin{tabular}{>{\\columncolor{cyan!12}}lrr}\n\\hline\nMetric & Baseline & Method \\\\\n\\hline\nCompile & 71.7 & 88.4 \\\\\nRecall & 38.0 & 64.2 \\\\\n\\hline\n\\end{tabular}",
         "\\usepackage{array}\n"),
        ("E3_OPT_05", "Build a two-row header table using booktabs rules and \\rowcolor.",
         "\\begin{tabular}{lccc}\n\\toprule\n\\rowcolor{orange!15} System & Precision & Recall & F1 \\\\\n\\midrule\nRule-A & 0.88 & 0.42 & 0.57 \\\\\nGraph-B & 0.91 & 0.68 & 0.78 \\\\\n\\bottomrule\n\\end{tabular}",
         "\\usepackage{booktabs}\n"),
    ]
    for idx, spec in enumerate(table_specs):
        tid, prompt, body = spec[0], spec[1], spec[2]
        extra = spec[3] if len(spec) > 3 else ""
        broken = f"\\documentclass{{article}}\n\\usepackage{{xcolor}}\n{extra}\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{article}}\n\\usepackage[table]{{xcolor}}\n{extra}\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="option_dep", chain="xcolor[table]->colortbl", task=prompt, broken_code=broken, golden_code=golden))

    color_specs = [
        ("E3_OPT_06", "dvipsnames", "RoyalBlue", "Write a section heading and highlight box using RoyalBlue text."),
        ("E3_OPT_07", "dvipsnames", "ForestGreen", "Format a verified-status callout line in ForestGreen."),
        ("E3_OPT_08", "dvipsnames", "MidnightBlue", "Format an executive summary title block in MidnightBlue."),
        ("E3_OPT_09", "svgnames", "DarkSlateGray", "Style an architecture note paragraph using DarkSlateGray."),
        ("E3_OPT_10", "svgnames", "FireBrick", "Highlight a critical warning banner using FireBrick."),
    ]
    for tid, opt, cname, prompt in color_specs:
        body = f"\\section*{{Status Note}}\n\\textcolor{{{cname}}}{{\\textbf{{Notice:}} Constraint verification complete for {cname}.}}\n\\par\\noindent\\rule{{\\linewidth}}{{0.4pt}}"
        broken = f"\\documentclass{{article}}\n\\usepackage{{xcolor}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{article}}\n\\usepackage[{opt}]{{xcolor}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="option_dep", chain=f"xcolor[{opt}]->{cname}", task=prompt, broken_code=broken, golden_code=golden))

    # 2. conflicts_with (10 items: 5 algorithm+algorithm2e, 5 algorithmic+algpseudocode)
    alg2e_bodies = [
        ("E3_CONF_01", "Write a binary search algorithm using algorithm2e syntax.",
         "\\begin{algorithm}[H]\n\\KwIn{Sorted array $A$, target $x$}\n\\KwOut{Index or $-1$}\n$l \\leftarrow 1$; $r \\leftarrow n$\\;\n\\While{$l \\le r$}{\n  $m \\leftarrow \\lfloor(l+r)/2\\rfloor$\\;\n  \\If{$A[m]=x$}{\\Return $m$}\n}\n\\caption{Binary Search}\n\\end{algorithm}"),
        ("E3_CONF_02", "Write a breadth-first search (BFS) algorithm using algorithm2e.",
         "\\begin{algorithm}[H]\n\\KwIn{Graph $G=(V,E)$, source $s$}\nMark $s$ visited and enqueue $s$\\;\n\\While{queue not empty}{\n  pop $u$ and visit neighbors $v$\\;\n}\n\\caption{BFS Traversal}\n\\end{algorithm}"),
        ("E3_CONF_03", "Write Dijkstra's shortest-path relaxation loop using algorithm2e.",
         "\\begin{algorithm}[H]\n\\KwIn{Weighted graph $G$, source $s$}\n$d[s] \\leftarrow 0$\\;\n\\For{each edge $(u,v)$}{\n  \\If{$d[u]+w(u,v) < d[v]$}{$d[v] \\leftarrow d[u]+w(u,v)$}\n}\n\\caption{Dijkstra Step}\n\\end{algorithm}"),
        ("E3_CONF_04", "Write a gradient descent update loop using algorithm2e.",
         "\\begin{algorithm}[H]\n\\KwIn{Initial $\\theta_0$, learning rate $\\eta$}\n\\For{$t = 1$ \\KwTo $T$}{\n  $\\theta_t \\leftarrow \\theta_{t-1} - \\eta \\nabla L(\\theta_{t-1})$\\;\n}\n\\Return $\\theta_T$\\;\n\\caption{Gradient Descent}\n\\end{algorithm}"),
        ("E3_CONF_05", "Write an insertion sort pass using algorithm2e.",
         "\\begin{algorithm}[H]\n\\KwIn{Array $A[1..n]$}\n\\For{$i \\leftarrow 2$ \\KwTo $n$}{\n  $k \\leftarrow A[i]$; insert $k$ into $A[1..i-1]$\\;\n}\n\\caption{Insertion Sort}\n\\end{algorithm}"),
    ]
    for tid, prompt, body in alg2e_bodies:
        broken = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage{{algorithm}}\n\\usepackage[ruled,vlined]{{algorithm2e}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage[ruled,vlined]{{algorithm2e}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="conflicts_with", chain="algorithm CONFLICTS_WITH algorithm2e", task=prompt, broken_code=broken, golden_code=golden))

    algp_bodies = [
        ("E3_CONF_06", "Write a recursive quicksort partition procedure using algpseudocode inside algorithm.",
         "\\begin{algorithm}\n\\caption{Partition}\\begin{algorithmic}[1]\n\\State $p \\gets A[r]$\n\\For{$j = l$ \\textbf{to} $r-1$}\n  \\If{$A[j] \\le p$}\\State swap $A[i]$ and $A[j]$\\EndIf\n\\EndFor\n\\end{algorithmic}\n\\end{algorithm}"),
        ("E3_CONF_07", "Write a depth-first search (DFS) visit procedure using algpseudocode.",
         "\\begin{algorithm}\n\\caption{DFS Visit}\\begin{algorithmic}[1]\n\\State mark $u$ as visited\n\\ForAll{$v \\in N(u)$}\n  \\If{$v$ unvisited}\\State DFS($v$)\\EndIf\n\\EndFor\n\\end{algorithmic}\n\\end{algorithm}"),
        ("E3_CONF_08", "Write a dynamic programming Fibonacci loop using algpseudocode.",
         "\\begin{algorithm}\n\\caption{DP Fibonacci}\\begin{algorithmic}[1]\n\\State $F[0] \\gets 0, F[1] \\gets 1$\n\\For{$i = 2$ \\textbf{to} $n$}\n  \\State $F[i] \\gets F[i-1] + F[i-2]$\n\\EndFor\n\\end{algorithmic}\n\\end{algorithm}"),
        ("E3_CONF_09", "Write Newton-Raphson root finding iterations using algpseudocode.",
         "\\begin{algorithm}\n\\caption{Newton Step}\\begin{algorithmic}[1]\n\\Repeat\n  \\State $x \\gets x - f(x)/f'(x)$\n\\Until{$|f(x)| < \\epsilon$}\n\\end{algorithmic}\n\\end{algorithm}"),
        ("E3_CONF_10", "Write a k-means assignment step using algpseudocode.",
         "\\begin{algorithm}\n\\caption{K-Means Assign}\\begin{algorithmic}[1]\n\\ForAll{point $x_i$}\n  \\State $c_i \\gets \\arg\\min_k \\|x_i - \\mu_k\\|^2$\n\\EndFor\n\\end{algorithmic}\n\\end{algorithm}"),
    ]
    for tid, prompt, body in algp_bodies:
        broken = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage{{algorithm}}\n\\usepackage{{algorithmic}}\n\\usepackage{{algpseudocode}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage{{algorithm}}\n\\usepackage{{algpseudocode}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="conflicts_with", chain="algorithmic CONFLICTS_WITH algpseudocode", task=prompt, broken_code=broken, golden_code=golden))

    # 3. load_before (10 items: 5 cleveref before amsmath, 5 cleveref before hyperref)
    ams_cref_specs = [
        ("E3_ORD_01", "Typeset a numbered quadratic equation and reference it using \\cref.",
         "\\begin{equation}\\label{eq:quad}\nx^2 + bx + c = 0\n\\end{equation}\nAs shown in \\cref{eq:quad}, the discriminant governs roots."),
        ("E3_ORD_02", "Typeset an align environment with two equations and cite both with \\cref.",
         "\\begin{align}\na &= b + c \\label{eq:one}\\\\\nd &= e + f \\label{eq:two}\n\\end{align}\nCombining \\cref{eq:one,eq:two} yields the identity."),
        ("E3_ORD_03", "Define a gather environment for conservation laws and reference it via \\cref.",
         "\\begin{gather}\n\\nabla \\cdot E = \\rho \\label{eq:gauss}\\\\\n\\nabla \\cdot B = 0 \\label{eq:mag}\n\\end{gather}\nSee \\cref{eq:gauss} and \\cref{eq:mag}."),
        ("E3_ORD_04", "Use subequations for primal-dual constraints and refer to them with \\cref.",
         "\\begin{subequations}\\label{eq:pd}\n\\begin{align}\nAx &= b \\label{eq:primal}\\\\\nA^T y &\\le c \\label{eq:dual}\n\\end{align}\n\\end{subequations}\nWe solve \\cref{eq:pd} via \\cref{eq:primal}."),
        ("E3_ORD_05", "Write a piecewise function using cases inside equation and reference via \\cref.",
         "\\begin{equation}\\label{eq:relu}\n\\sigma(z) = \\begin{cases} z & z > 0 \\\\ 0 & z \\le 0 \\end{cases}\n\\end{equation}\nActivation \\cref{eq:relu} is piecewise linear."),
    ]
    for tid, prompt, body in ams_cref_specs:
        broken = f"\\documentclass{{article}}\n\\usepackage{{cleveref}}\n\\usepackage{{amsmath}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage{{cleveref}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="load_before", chain="amsmath LOAD_BEFORE cleveref", task=prompt, broken_code=broken, golden_code=golden))

    hyp_cref_specs = [
        ("E3_ORD_06", "Cross-reference two numbered sections with hyperref links and \\cref.",
         "\\section{Introduction}\\label{sec:intro}\nOverview text.\n\\section{Method}\\label{sec:method}\nFollows \\cref{sec:intro}."),
        ("E3_ORD_07", "Cross-reference a table and a section with hyperref and \\cref.",
         "\\section{Results}\\label{sec:res}\nSee \\cref{tab:main}.\n\\begin{table}[h]\\centering\\caption{Scores}\\label{tab:main}\\begin{tabular}{lr}\\hline A & 1\\\\\\hline\\end{tabular}\\end{table}"),
        ("E3_ORD_08", "Cross-reference a figure caption with hyperref and \\cref.",
         "\\section{Visual}\\label{sec:vis}\nShown in \\cref{fig:diag}.\n\\begin{figure}[h]\\centering\\fbox{Diagram}\\caption{Pipeline}\\label{fig:diag}\\end{figure}"),
        ("E3_ORD_09", "Reference a theorem and section together using amsthm, hyperref, and \\cref.",
         "\\section{Theory}\\label{sec:th}\n\\begin{equation}\\label{eq:bound} x \\le 1 \\end{equation}\nBy \\cref{sec:th} and \\cref{eq:bound}, stability holds."),
        ("E3_ORD_10", "Include an external URL alongside internal \\cref section links.",
         "\\section{Artifacts}\\label{sec:art}\nRepository: \\url{https://example.org}. Details in \\cref{sec:art}."),
    ]
    for tid, prompt, body in hyp_cref_specs:
        broken = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage{{cleveref}}\n\\usepackage{{hyperref}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{article}}\n\\usepackage{{amsmath}}\n\\usepackage{{hyperref}}\n\\usepackage{{cleveref}}\n\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="load_before", chain="hyperref LOAD_BEFORE cleveref", task=prompt, broken_code=broken, golden_code=golden))

    # 4. class_only (10 items: 5 \chapter in article->report, 5 beamer frame/frametitle in article->beamer)
    chapter_specs = [
        ("E3_CLS_01", "Write a two-chapter technical report with a table of contents.",
         "\\tableofcontents\n\\chapter{Introduction}\nBackground overview.\n\\chapter{Architecture}\nSystem components."),
        ("E3_CLS_02", "Write a chapter with numbered subsections and an aligned derivation.",
         "\\chapter{Mathematical Formulation}\n\\section{Objective}\n\\begin{align} J(w) &= \\frac{1}{2}\\|w\\|^2 \\end{align}",
         "\\usepackage{amsmath}\n"),
        ("E3_CLS_03", "Write a chapter containing a booktabs summary table.",
         "\\chapter{Experimental Setup}\n\\begin{table}[h]\\centering\\begin{tabular}{ll}\\toprule Dataset & Size\\\\\\midrule TeXpert & 440\\\\\\bottomrule\\end{tabular}\\caption{Data}\\end{table}",
         "\\usepackage{booktabs}\n"),
        ("E3_CLS_04", "Write a chapter followed by an appendix chapter.",
         "\\chapter{Main Findings}\nCore observations.\n\\appendix\n\\chapter{Supplementary Logs}\nFull details."),
        ("E3_CLS_05", "Write a thesis chapter with bulleted requirements and cross-references.",
         "\\chapter{Methodology}\\label{ch:meth}\n\\begin{itemize}\\item Step one\\item Step two\\end{itemize}\nAs stated in Chapter~\\ref{ch:meth}."),
    ]
    for spec in chapter_specs:
        tid, prompt, body = spec[0], spec[1], spec[2]
        extra = spec[3] if len(spec) > 3 else ""
        broken = f"\\documentclass{{article}}\n{extra}\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{report}}\n{extra}\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="class_only", chain="\\chapter REQUIRES_CLS report/book", task=prompt, broken_code=broken, golden_code=golden))

    book_specs = [
        ("E3_CLS_06", "Write a book structure with frontmatter preface, mainmatter chapters, and backmatter index note.",
         "\\frontmatter\n\\tableofcontents\n\\chapter{Preface}\nAcknowledgements.\n\\mainmatter\n\\chapter{Core Theory}\nMain derivation.\n\\backmatter\n\\chapter{Notes}\nClosing remarks."),
        ("E3_CLS_07", "Write a monograph using book frontmatter and mainmatter with numbered equations.",
         "\\frontmatter\n\\chapter{Foreword}\nScope of the monograph.\n\\mainmatter\n\\chapter{Foundations}\n\\begin{equation} E = mc^2 \\end{equation}",
         "\\usepackage{amsmath}\n"),
    ]
    for spec in book_specs:
        tid, prompt, body = spec[0], spec[1], spec[2]
        extra = spec[3] if len(spec) > 3 else ""
        broken = f"\\documentclass{{article}}\n{extra}\\begin{{document}}\n{body}\n\\end{{document}}"
        golden = f"\\documentclass{{book}}\n{extra}\\begin{{document}}\n{body}\n\\end{{document}}"
        items.append(dict(key=tid, category="class_only", chain="\\frontmatter/\\mainmatter/\\backmatter REQUIRES_CLS book", task=prompt, broken_code=broken, golden_code=golden))

    letter_specs = [
        ("E3_CLS_08", "Write a formal recommendation letter using standard LaTeX letter commands.",
         "\\signature{Dr. Adi\\newline Department Chair}\n\\address{ITS Informatics\\\\Surabaya}\n\\begin{document}\n\\begin{letter}{Admissions Committee}\n\\opening{Dear Committee Members,}\nI strongly recommend this candidate.\n\\closing{Sincerely,}\n\\end{letter}\n\\end{document}"),
        ("E3_CLS_09", "Write a formal inquiry letter with cc and encl lines using the letter class.",
         "\\signature{Ibra Pratama}\n\\address{Lab 402}\n\\begin{document}\n\\begin{letter}{Editorial Office}\n\\opening{Dear Editor,}\nPlease find our revised manuscript attached.\n\\closing{Best regards,}\n\\cc{Co-authors}\n\\encl{Revised PDF}\n\\end{letter}\n\\end{document}"),
        ("E3_CLS_10", "Write a formal project approval memo using LaTeX letter opening, closing, and postscript.",
         "\\signature{Project Lead}\n\\address{Governance Unit}\n\\begin{document}\n\\begin{letter}{Steering Board}\n\\opening{To the Board,}\nPhase 1 verification is complete.\n\\closing{Respectfully,}\n\\ps{P.S. Hashes are archived in STATUS.md.}\n\\end{letter}\n\\end{document}"),
    ]
    for tid, prompt, body_with_doc in letter_specs:
        broken = f"\\documentclass{{article}}\n{body_with_doc}"
        golden = f"\\documentclass{{letter}}\n{body_with_doc}"
        items.append(dict(key=tid, category="class_only", chain="\\opening/\\closing/\\signature REQUIRES_CLS letter", task=prompt, broken_code=broken, golden_code=golden))

    return items


def compile_code(pdflatex_exe: str, code: str) -> tuple[bool, str, str]:
    dd = tempfile.mkdtemp()
    Path(dd, "t.tex").write_text(code, encoding="utf-8")
    try:
        p = subprocess.run(
            [pdflatex_exe, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "t.tex"],
            cwd=dd,
            capture_output=True,
            text=True,
            timeout=60,
            errors="replace",
        )
        ok = p.returncode == 0
        out = p.stdout
    except subprocess.TimeoutExpired:
        ok = False
        out = "timeout"
    shutil.rmtree(dd, ignore_errors=True)
    i = out.find("\n! ")
    excerpt = out[i + 1 : i + 1 + 700] if i >= 0 else out[-700:]
    m = re.search(r"^! (.*)$", out, re.M)
    err = m.group(1) if m else ""
    return ok, err, excerpt


def verify_item(it: dict) -> dict:
    b23, err23, log23 = compile_code(TL2023, it["broken_code"])
    g23, gerr23, _ = compile_code(TL2023, it["golden_code"])
    b26, _, _ = compile_code(TL2026, it["broken_code"])
    g26, _, _ = compile_code(TL2026, it["golden_code"])
    return dict(
        it,
        tl2023_broken_ok=b23,
        tl2023_golden_ok=g23,
        tl2026_broken_ok=b26,
        tl2026_golden_ok=g26,
        err=err23,
        log=log23,
        golden_err=gerr23,
    )


def main() -> None:
    items = make_items()
    with ThreadPoolExecutor(8) as ex:
        verified = list(ex.map(verify_item, items))

    gk = GraphKnowledge()
    out_path = ROOT / "data" / "e3_multihop_faults.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    r1_dir = ROOT / "runs" / "e3"
    r1_dir.mkdir(parents=True, exist_ok=True)
    r1_path = r1_dir / "round1_prompts.jsonl"

    bad = []
    prompt_rows = []
    with open(out_path, "w", encoding="utf-8") as f_out:
        for row in verified:
            diag = gk.retrieve(row["broken_code"], row["err"], row["log"])
            row["pattern_id"] = diag["pattern_id"]
            row["texfix_category"] = diag["texfix_category"]
            row["facts"] = diag["facts"]
            row["guidance"] = diag["guidance"]
            f_out.write(json.dumps(row, ensure_ascii=False) + "\n")

            if row["tl2023_broken_ok"] or not row["tl2023_golden_ok"] or row["tl2026_broken_ok"] or not row["tl2026_golden_ok"]:
                bad.append((row["key"], row["tl2023_broken_ok"], row["tl2023_golden_ok"], row["tl2026_broken_ok"], row["tl2026_golden_ok"], row["golden_err"]))

            base_prompt = (
                f"You are a LaTeX expert. The LaTeX document below failed to compile with pdflatex (TeX Live 2023).\n\n"
                f"Task:\n{row['task']}\n\n"
                f"Broken LaTeX code:\n```latex\n{row['broken_code']}\n```\n\n"
                f"pdflatex error:\n{row['log']}\n\n"
            )
            p_sd = base_prompt + "Fix the code so it compiles while preserving the original content. Return ONLY one ```latex code block."
            p_sdg = base_prompt + format_prompt_guidance(diag) + "\n\nFix the code so it compiles while preserving the original content. Return ONLY one ```latex code block."
            prompt_rows.append(dict(task_id=row["key"], arm="SELF_DEBUG", prompt=p_sd))
            prompt_rows.append(dict(task_id=row["key"], arm="SELF_DEBUG_GRAPH", prompt=p_sdg))

    with open(r1_path, "w", encoding="utf-8") as f_p:
        for pr in prompt_rows:
            f_p.write(json.dumps(pr, ensure_ascii=False) + "\n")

    h_data = hashlib.sha256(out_path.read_bytes()).hexdigest()
    h_prompts = hashlib.sha256(r1_path.read_bytes()).hexdigest()
    facts_hit = sum(1 for r in verified if r["facts"])
    print(f"Total E3 items: {len(verified)}, facts retrieved: {facts_hit}/{len(verified)}, verification failures: {len(bad)}")
    if bad:
        print("FAILURES:", bad)
    print("e3_multihop_faults.jsonl sha256:", h_data)
    print("e3 round1_prompts.jsonl sha256:", h_prompts)


if __name__ == "__main__":
    main()
