#!/usr/bin/env python3
"""Error-keyed graph retrieval and guidance for E1/E2/E3.

Maps a pdflatex error message + log excerpt via data/error_guidance.jsonl to:
1) a TeXFix-Bench fault category,
2) targeted constraint-graph facts (REQUIRES_PKG, REQUIRES_CLS, CONFLICTS_WITH,
   LOAD_BEFORE, option-dependent loading, and preamble structure), and
3) concise repair guidance.

Applies the verified v3 graph fixes (STATUS 2026-10-19 & notes/pilot3-plan.md):
- \\chapter -> only book/report (drop LATEX_CORE)
- \\theHchapter -> class fact dropped
- LATEX_CORE kernel class facts dropped
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GRAPH = ROOT / "data" / "graph_candidates_v3.jsonl"
DEFAULT_GUIDANCE = ROOT / "data" / "error_guidance.jsonl"
DEFAULT_BASE_CMDS = ROOT / "src" / "static" / "base_cmds.json"
DEFAULT_BASE_ENVS = ROOT / "src" / "static" / "base_envs.json"

CONFLICTS_WITH: List[Tuple[str, str]] = [
    ("algorithm", "algorithm2e"),
    ("algorithmic", "algpseudocode"),
]

LOAD_BEFORE: List[Tuple[str, str]] = [
    ("amsmath", "cleveref"),
    ("hyperref", "cleveref"),
]

OPTION_DEPS: Dict[Tuple[str, str], Set[str]] = {
    ("xcolor", "table"): {"colortbl", "array"},
}

OPTION_PROVIDERS: Dict[str, Tuple[str, str, str]] = {
    "\\rowcolor": ("colortbl", "xcolor", "table"),
    "\\rowcolors": ("colortbl", "xcolor", "table"),
    "\\cellcolor": ("colortbl", "xcolor", "table"),
    "\\columncolor": ("colortbl", "xcolor", "table"),
}

DVIPSNAMES = {
    "Apricot", "Aquamarine", "Bittersweet", "Black", "Blue", "BlueGreen",
    "BlueViolet", "BrickRed", "Brown", "BurntOrange", "CadetBlue",
    "CarnationPink", "Cerulean", "CornflowerBlue", "Cyan", "Dandelion",
    "DarkOrchid", "Emerald", "ForestGreen", "Fuchsia", "Goldenrod", "Gray",
    "Green", "GreenYellow", "JungleGreen", "Lavender", "LimeGreen", "Magenta",
    "Mahogany", "Maroon", "Melon", "MidnightBlue", "Mulberry", "NavyBlue",
    "OliveGreen", "Orange", "OrangeRed", "Orchid", "Peach", "Periwinkle",
    "PineGreen", "Plum", "ProcessBlue", "Purple", "RawSienna", "Red",
    "RedOrange", "RedViolet", "Rhodamine", "RoyalBlue", "RoyalPurple",
    "RubineRed", "Salmon", "SeaGreen", "Sepia", "SkyBlue", "SpringGreen",
    "Tan", "TealBlue", "Thistle", "Turquoise", "Violet", "VioletRed",
    "White", "WildStrawberry", "Yellow", "YellowGreen", "YellowOrange",
}

SVGNAMES_SAMPLE = {
    "AliceBlue", "AntiqueWhite", "CadetBlue", "Chartreuse", "Coral",
    "Crimson", "DarkBlue", "DarkCyan", "DarkGoldenrod", "DarkGray",
    "DarkGreen", "DarkKhaki", "DarkMagenta", "DarkOliveGreen", "DarkOrange",
    "DarkOrchid", "DarkRed", "DarkSalmon", "DarkSeaGreen", "DarkSlateBlue",
    "DarkSlateGray", "DarkTurquoise", "DarkViolet", "DeepPink", "DeepSkyBlue",
    "DodgerBlue", "FireBrick", "FloralWhite", "ForestGreen", "Gainsboro",
    "Gold", "Goldenrod", "Honeydew", "HotPink", "IndianRed", "Indigo",
    "Ivory", "Khaki", "Lavender", "LightBlue", "LightCoral", "LightCyan",
    "LightGray", "LightGreen", "LightPink", "LightSalmon", "LightSeaGreen",
    "LightSkyBlue", "LightSlateGray", "LightSteelBlue", "MidnightBlue",
    "MistyRose", "Moccasin", "NavajoWhite", "Navy", "OldLace", "OliveDrab",
    "OrangeRed", "Orchid", "PaleGoldenrod", "PaleGreen", "PaleTurquoise",
    "PaleVioletRed", "PeachPuff", "Peru", "PowderBlue", "RosyBrown",
    "RoyalBlue", "SaddleBrown", "SandyBrown", "SeaGreen", "Sienna",
    "Silver", "SkyBlue", "SlateBlue", "SlateGray", "Snow", "SpringGreen",
    "SteelBlue", "Teal", "Thistle", "Tomato", "Turquoise", "Wheat",
}

DEFRE = re.compile(
    r"\\(?:re)?newcommand\*?\s*\{?\s*\\([A-Za-z]+)"
    r"|\\providecommand\*?\s*\{?\s*\\([A-Za-z]+)"
    r"|\\def\s*\\([A-Za-z]+)"
    r"|\\let\s*\\([A-Za-z]+)"
    r"|\\DeclareMathOperator\*?\s*\{?\s*\\([A-Za-z]+)"
    r"|\\(?:New|Renew|Provide|Declare)(?:Document)?Command\s*\{?\s*\\([A-Za-z]+)"
    r"|\\newcounter\{([A-Za-z]+)\}"
    r"|\\newif\s*\\([A-Za-z]+)"
    r"|\\DeclarePairedDelimiter\s*\{?\s*\\([A-Za-z]+)"
)
ENVDEF = re.compile(
    r"\\(?:re)?newenvironment\*?\{([A-Za-z*]+)\}"
    r"|\\newtheorem\*?\{([A-Za-z*]+)\}"
    r"|\\NewDocumentEnvironment\{([A-Za-z*]+)\}"
    r"|\\lstnewenvironment\{([A-Za-z*]+)\}"
    r"|\\newmdenv|\\surroundwithmdframed"
)


class GraphKnowledge:
    """In-memory constraint graph + error-pattern guidance table."""

    def __init__(
        self,
        graph_path: Path = DEFAULT_GRAPH,
        guidance_path: Path = DEFAULT_GUIDANCE,
        base_cmds_path: Path = DEFAULT_BASE_CMDS,
        base_envs_path: Path = DEFAULT_BASE_ENVS,
        drop_edge_fraction: float = 0.0,
        seed: int = 0,
    ) -> None:
        self.cmd_pkg: Dict[str, Set[str]] = collections.defaultdict(set)
        self.cmd_cls: Dict[str, Set[str]] = collections.defaultdict(set)
        self.env_pkg: Dict[str, Set[str]] = collections.defaultdict(set)
        self.dep: Dict[str, Set[str]] = collections.defaultdict(set)
        self.envs: Set[str] = set()
        self.pkgs: Set[str] = set()

        edges: List[dict] = []
        with open(graph_path, encoding="utf-8") as fh:
            for line in fh:
                g = json.loads(line)
                if g["type"] == "NODE":
                    if g["node_type"] == "ENV":
                        self.envs.add(g["id"])
                    elif g["node_type"] == "PKG":
                        self.pkgs.add(g["id"])
                else:
                    if g.get("condition") is None:
                        edges.append(g)

        if drop_edge_fraction > 0.0:
            import random
            rng = random.Random(seed)
            keep_n = int(round(len(edges) * (1.0 - drop_edge_fraction)))
            idxs = list(range(len(edges)))
            rng.shuffle(idxs)
            edges = [edges[i] for i in sorted(idxs[:keep_n])]

        for g in edges:
            t = g["edge_type"]
            if t == "REQUIRES_PKG":
                target = self.env_pkg if g["src"] in self.envs else self.cmd_pkg
                target[g["src"]].add(g["dst"])
            elif t == "REQUIRES_CLS":
                self.cmd_cls[g["src"]].add(g["dst"])
            elif t == "REQUIRES_DEP":
                self.dep[g["src"]].add(g["dst"])

        with open(base_cmds_path, encoding="utf-8") as fh:
            self.base_cmds: Dict[str, Set[str]] = {
                k: set(v) for k, v in json.load(fh).items()
            }
        self.base_cmds.pop("beamer", None)
        with open(base_envs_path, encoding="utf-8") as fh:
            self.base_envs: Dict[str, Set[str]] = {
                k: set(v) for k, v in json.load(fh).items()
            }

        with open(guidance_path, encoding="utf-8") as fh:
            self.patterns: List[dict] = [
                json.loads(l) for l in fh if l.strip()
            ]

    def closure(self, pk: Iterable[str]) -> Set[str]:
        seen = set(pk)
        stack = list(pk)
        while stack:
            p = stack.pop()
            for d in self.dep.get(p, ()):
                if d not in seen:
                    seen.add(d)
                    stack.append(d)
        return seen

    @staticmethod
    def clean(code: str) -> str:
        code = re.sub(r"(?<!\\)%.*", "", code)
        code = re.sub(
            r"\\begin\{(verbatim|lstlisting|minted)\*?\}.*?\\end\{\1\*?\}",
            "",
            code,
            flags=re.S,
        )
        return code

    @staticmethod
    def parse_packages(code: str) -> Tuple[List[str], Set[str]]:
        c = GraphKnowledge.clean(code)
        order: List[str] = []
        extra_opts: Set[str] = set()
        for u in re.finditer(
            r"\\(?:usepackage|RequirePackage)(?:\[([^\]]*)\])?\{([^}]*)\}", c
        ):
            opts = {o.strip() for o in (u.group(1) or "").split(",") if o.strip()}
            names = [x.strip() for x in u.group(2).split(",") if x.strip()]
            order.extend(names)
            for n in names:
                for o in opts:
                    extra_opts.update(OPTION_DEPS.get((n, o), ()))
        return order, extra_opts

    def match_error(self, err: str, log: str = "") -> dict:
        text = f"{err}\n{log}"
        for entry in self.patterns:
            if re.search(entry["regex"], text, re.I | re.S):
                return entry
        return self.patterns[-1]

    @staticmethod
    def extract_undefined_from_log(log: str, err: str) -> Optional[Tuple[str, str]]:
        if "Undefined control sequence" in err or "Undefined control sequence" in log:
            m = re.search(r"^l\.\d+ .*?(\\[A-Za-z@]+)\s*$", log, re.M)
            if m:
                return ("cmd", m.group(1))
            m2 = re.search(
                r"Undefined control sequence\.\s*\n(?:<[^>]+>\s*.*?(\\[A-Za-z@]+)\s*\n)?.*?l\.\d+\s+(\\[A-Za-z@]+)",
                log,
                re.S,
            )
            if m2:
                cmd = m2.group(1) or m2.group(2)
                if cmd:
                    return ("cmd", cmd)
            m3 = re.search(r"Undefined control sequence\.\s*\n<argument>\s*.*?(\\[A-Za-z@]+)", log)
            if m3:
                return ("cmd", m3.group(1))
        m = re.search(r"Environment (\S+) undefined", f"{err}\n{log}")
        if m:
            return ("env", m.group(1))
        return None

    def static_missing(self, code: str) -> List[Tuple[str, str]]:
        c = self.clean(code)
        flags: List[Tuple[str, str]] = []
        m = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]*)\}", c)
        if not m:
            return [("no_documentclass", "")]
        if re.search(r"\\usepackage", c[: m.start()]):
            flags.append(("pkg_before_class", ""))
        cls = m.group(1).strip()
        pk_order, opt_pkgs = self.parse_packages(c)
        loaded = self.closure(set(pk_order) | opt_pkgs) | {cls}
        base = set(self.base_cmds.get(cls, self.base_cmds["article"]))
        local = {x for t in DEFRE.findall(c) for x in t if x}
        body = c[m.end() :]
        if cls in self.base_cmds:
            for cmd in sorted(set(re.findall(r"\\([A-Za-z]+)", body))):
                if cmd in base or cmd in local:
                    continue
                full = "\\" + cmd
                prov = self.cmd_pkg.get(full, set())
                cl = self._filtered_cls(full)
                if not prov and not cl:
                    continue
                if prov & loaded or cl & loaded:
                    continue
                flags.append(("cmd", full))
            envl = {
                x
                for t in ENVDEF.findall(c)
                if isinstance(t, tuple)
                for x in t
                if x
            }
            benv = self.base_envs.get(cls, self.base_envs["article"])
            for e in sorted(set(re.findall(r"\\begin\{([A-Za-z*]+)\}", body))):
                if e in envl or e == "document" or e in benv:
                    continue
                prov = self.env_pkg.get(e, set())
                if not prov or prov & loaded:
                    continue
                flags.append(("env", e))
        return flags

    def _filtered_cls(self, cmd: str) -> Set[str]:
        if cmd == "\\theHchapter":
            return set()
        raw = self.cmd_cls.get(cmd, set())
        if cmd == "\\chapter":
            return {x for x in raw if x in ("book", "report")}
        return {x for x in raw if x != "LATEX_CORE"}

    def retrieve(self, code: str, err: str, log: str = "") -> dict:
        entry = self.match_error(err, log)
        queries = set(entry["graph_queries"])
        pk_order, opt_pkgs = self.parse_packages(code)
        pk_set = set(pk_order)
        loaded = self.closure(pk_set | opt_pkgs)
        cls_m = re.search(r"\\documentclass(?:\[[^\]]*\])?\{([^}]*)\}", self.clean(code))
        cur_cls = cls_m.group(1).strip() if cls_m else None

        facts: List[str] = []
        seen_facts: Set[str] = set()

        def add_fact(text: str) -> None:
            if text not in seen_facts:
                seen_facts.add(text)
                facts.append(text)

        names: Set[Tuple[str, str]] = set()
        u = self.extract_undefined_from_log(log, err)
        if u:
            names.add(u)
        static_flags = self.static_missing(code)
        for kind, name in static_flags:
            if kind in ("cmd", "env"):
                names.add((kind, name))

        if queries & {"cmd_pkg", "cmd_cls", "env_pkg", "env_cls", "option_dep", "static_all"}:
            for kind, name in sorted(names):
                if kind == "cmd" and queries & {"cmd_pkg", "cmd_cls", "option_dep", "static_all"}:
                    if name in OPTION_PROVIDERS and "xcolor" in pk_set and "colortbl" not in loaded:
                        pkg, parent, opt = OPTION_PROVIDERS[name]
                        add_fact(
                            f"`{name}` requires `{pkg}`, which `{parent}` loads only with option `[{opt}]` "
                            f"(use `\\usepackage[{opt}]{{{parent}}}` or `\\usepackage{{{pkg}}}`)"
                        )
                    p = sorted(self.cmd_pkg.get(name, ()))
                    if p and (queries & {"cmd_pkg", "static_all"}):
                        missing_note = " (none loaded)" if not (set(p) & loaded) else ""
                        add_fact(f"`{name}` is provided by package(s): {', '.join(p[:4])}{missing_note}")
                    c = sorted(self._filtered_cls(name))
                    if c and (queries & {"cmd_cls", "static_all"}):
                        cls_note = f" (current class `{cur_cls}` does not define it)" if cur_cls and cur_cls not in c else ""
                        add_fact(f"`{name}` exists only in document class(es): {', '.join(c[:4])}{cls_note}")
                elif kind == "env" and queries & {"env_pkg", "env_cls", "static_all"}:
                    p = sorted(self.env_pkg.get(name, ()))
                    if p:
                        missing_note = " (none loaded)" if not (set(p) & loaded) else ""
                        add_fact(f"environment `{name}` is provided by package(s): {', '.join(p[:4])}{missing_note}")

        if queries & {"option_dep", "static_all"}:
            cm = re.search(r"Undefined color `([^']+)'", f"{err}\n{log}")
            if cm:
                cname = cm.group(1)
                opts_needed = []
                if cname in DVIPSNAMES:
                    opts_needed.append("dvipsnames")
                if cname in SVGNAMES_SAMPLE:
                    opts_needed.append("svgnames")
                if opts_needed:
                    add_fact(
                        f"OPTION_DEP: color `{cname}` is not defined in default `xcolor`; "
                        f"load `\\usepackage[{', '.join(opts_needed[:1])}]{{xcolor}}` "
                        f"(options matching `{cname}`: {', '.join(opts_needed)})"
                    )

        if queries & {"conflicts", "static_all"}:
            for a, b in CONFLICTS_WITH:
                if a in pk_set and b in pk_set:
                    add_fact(f"CONFLICTS_WITH: packages `{a}` and `{b}` conflict when loaded together (compile-tested)")

        if queries & {"load_order", "preamble_order", "static_all"}:
            for a, b in LOAD_BEFORE:
                if a in pk_order and b in pk_order and pk_order.index(b) < pk_order.index(a):
                    add_fact(f"LOAD_BEFORE: `{a}` must be loaded before `{b}` (compile-tested)")

        if queries & {"documentclass", "preamble_order", "static_all"}:
            if any(k == "no_documentclass" for k, _ in static_flags):
                add_fact("missing \\documentclass; complete document requires \\documentclass ... \\begin{document} ... \\end{document}")
            if any(k == "pkg_before_class" for k, _ in static_flags):
                add_fact("\\usepackage appears before \\documentclass; move \\documentclass first")

        return {
            "pattern_id": entry["pattern_id"],
            "texfix_category": entry["texfix_category"],
            "guidance": entry["guidance"],
            "facts": facts,
        }


def format_prompt_guidance(result: dict) -> str:
    lines = [
        f"Diagnosed error category (TeXFix-Bench): {result['texfix_category']} [{result['pattern_id']}]",
        f"Repair guidance: {result['guidance']}",
    ]
    if result["facts"]:
        lines.append("Verified TeXGraph facts:")
        for f in result["facts"]:
            lines.append(f"- {f}")
    else:
        lines.append("Verified TeXGraph facts: (no matching graph constraint beyond compiler output)")
    return "\n".join(lines)
