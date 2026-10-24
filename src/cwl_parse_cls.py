import os
import sys
import glob
import json
import re
import hashlib

def parse_args(sig):
    args = []
    i = 0
    n = len(sig)
    while i < n:
        if sig[i] == '{':
            j = i + 1
            depth = 1
            while j < n and depth > 0:
                if sig[j] == '{':
                    depth += 1
                elif sig[j] == '}':
                    depth -= 1
                j += 1
            if depth == 0:
                content = sig[i+1:j-1]
                args.append({"type": "req", "name": content})
                i = j
            else:
                break
        elif sig[i] == '[':
            j = i + 1
            depth = 1
            while j < n and depth > 0:
                if sig[j] == '[':
                    depth += 1
                elif sig[j] == ']':
                    depth -= 1
                j += 1
            if depth == 0:
                content = sig[i+1:j-1]
                args.append({"type": "opt", "name": content})
                i = j
            else:
                break
        else:
            i += 1
    return args

def parse_cls_file(filepath, target_id, is_core=False):
    filename = os.path.basename(filepath)
    raw_nodes = []
    edges = []
    skipped = []

    # Node for CLS or LATEX_CORE
    if not is_core:
        cls_node = {
            "type": "NODE",
            "node_type": "CLS",
            "id": target_id,
            "condition": None,
            "evidence": {"file": filename, "line": 1},
            "source": "cwl"
        }
        raw_nodes.append(cls_node)
    else:
        core_node = {
            "type": "NODE",
            "node_type": "CORE",
            "id": "LATEX_CORE",
            "condition": None,
            "evidence": {"file": filename, "line": 1},
            "source": "cwl"
        }
        raw_nodes.append(core_node)

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    in_keyvals = False
    option_stack = []

    for line_num, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("#ifOption:"):
            opt_name = line[len("#ifOption:"):].strip()
            option_stack.append(opt_name)
            continue
        if line.startswith("#endif"):
            if option_stack:
                option_stack.pop()
            continue

        current_condition = option_stack[-1] if option_stack else None

        if line.startswith("#keyvals"):
            in_keyvals = True
            continue
        if line.startswith("#endkeyvals"):
            in_keyvals = False
            continue
        if in_keyvals:
            continue

        if line.startswith("#include:"):
            dep = line[len("#include:"):].strip().split()[0].split('#')[0].strip()
            if dep:
                e = {
                    "type": "EDGE",
                    "edge_type": "REQUIRES_DEP",
                    "src": target_id if not is_core else "LATEX_CORE",
                    "dst": dep,
                    "condition": current_condition,
                    "evidence": {"file": filename, "line": line_num},
                    "source": "cwl"
                }
                edges.append(e)
            continue

        if line.startswith("#"):
            continue

        # Environment definitions: \begin{envname}
        if line.startswith("\\begin{"):
            m = re.match(r"^\\begin{([^}]+)}(.*)$", line)
            if not m:
                skipped.append((filename, line_num, line, "Malformed \\begin line"))
                continue
            env_name = m.group(1).strip()
            rest = m.group(2)

            env_node = {
                "type": "NODE",
                "node_type": "ENV",
                "id": env_name,
                "condition": current_condition,
                "evidence": {"file": filename, "line": line_num},
                "source": "cwl"
            }
            raw_nodes.append(env_node)

            e = {
                "type": "EDGE",
                "edge_type": "REQUIRES_CLS",
                "src": env_name,
                "src_type": "ENV",
                "dst": target_id if not is_core else "LATEX_CORE",
                "condition": current_condition,
                "evidence": {"file": filename, "line": line_num},
                "source": "cwl"
            }
            edges.append(e)
            continue

        # Commands: starts with \
        if line.startswith("\\"):
            scope_envs = []
            code_part = line
            if "#/" in line:
                parts = line.split("#/", 1)
                code_part = parts[0]
                scope_part = parts[1].split("#")[0].strip()
                if scope_part:
                    scope_envs = [s.strip() for s in scope_part.split(",") if s.strip()]
            elif "#" in line:
                code_part = line.split("#")[0]

            m_cmd = re.match(r"^(\\[a-zA-Z@]+|\\[^a-zA-Z@\s])(.*)$", code_part)
            if not m_cmd:
                skipped.append((filename, line_num, line, "Unrecognized command pattern"))
                continue

            cmd_name = m_cmd.group(1)
            sig_part = m_cmd.group(2)

            cmd_node = {
                "type": "NODE",
                "node_type": "CMD",
                "id": cmd_name,
                "condition": current_condition,
                "evidence": {"file": filename, "line": line_num},
                "source": "cwl"
            }
            raw_nodes.append(cmd_node)

            e_req = {
                "type": "EDGE",
                "edge_type": "REQUIRES_CLS",
                "src": cmd_name,
                "src_type": "CMD",
                "dst": target_id if not is_core else "LATEX_CORE",
                "condition": current_condition,
                "evidence": {"file": filename, "line": line_num},
                "source": "cwl"
            }
            edges.append(e_req)

            for se in scope_envs:
                edges.append({
                    "type": "EDGE",
                    "edge_type": "SCOPED_TO",
                    "src": cmd_name,
                    "dst": se,
                    "condition": current_condition,
                    "evidence": {"file": filename, "line": line_num},
                    "source": "cwl"
                })

            args = parse_args(sig_part)
            if args:
                edges.append({
                    "type": "EDGE",
                    "edge_type": "ARG_SCHEMA",
                    "src": cmd_name,
                    "args": args,
                    "condition": current_condition,
                    "evidence": {"file": filename, "line": line_num},
                    "source": "cwl"
                })
            continue

        skipped.append((filename, line_num, line, "Non-command non-directive line"))

    return raw_nodes, edges, skipped

def main():
    # Load v2 records
    v2_path = os.path.join("data", "graph_candidates_v2.jsonl")
    v2_lines = []
    with open(v2_path, "r", encoding="utf-8") as f:
        v2_lines = [l.strip() for l in f if l.strip()]

    print(f"Loaded v2 lines: {len(v2_lines)}")

    v2_nodes_by_key = {}
    v2_edges = []
    for l in v2_lines:
        rec = json.loads(l)
        if rec.get("type") == "NODE":
            v2_nodes_by_key[(rec["node_type"], rec["id"])] = rec
        else:
            v2_edges.append(rec)

    # Class & core files in data/cwl_cls
    cls_files = [
        ("class-book.cwl", "book", False),
        ("class-report.cwl", "report", False),
        ("class-letter.cwl", "letter", False),
        ("class-beamer.cwl", "beamer", False),
        ("latex-document.cwl", "latex-document", True)
    ]

    new_raw_nodes = []
    new_edges = []
    for fn, target_id, is_core in cls_files:
        fp = os.path.join("data", "cwl_cls", fn)
        if os.path.exists(fp):
            rn, ed, sk = parse_cls_file(fp, target_id, is_core=is_core)
            new_raw_nodes.extend(rn)
            new_edges.extend(ed)

    # Merge nodes with v2 nodes (zero duplicate (node_type, id) allowed)
    for n in new_raw_nodes:
        k = (n["node_type"], n["id"])
        if k in v2_nodes_by_key:
            # Append evidence to evidence_all
            v2_nodes_by_key[k]["evidence_all"].append(n["evidence"])
        else:
            n_copy = dict(n)
            n_copy["evidence_all"] = [n["evidence"]]
            v2_nodes_by_key[k] = n_copy

    final_nodes = list(v2_nodes_by_key.values())
    final_edges = v2_edges + new_edges

    # Output data/graph_candidates_v3.jsonl
    v3_path = os.path.join("data", "graph_candidates_v3.jsonl")
    with open(v3_path, "w", encoding="utf-8") as f:
        for n in final_nodes:
            f.write(json.dumps(n) + "\n")
        for e in final_edges:
            f.write(json.dumps(e) + "\n")

    with open(v3_path, "rb") as f:
        v3_sha = hashlib.sha256(f.read()).hexdigest()

    counts = {
        "v2_records_count": len(v2_lines),
        "v3_total_records": len(final_nodes) + len(final_edges),
        "v3_nodes_count": len(final_nodes),
        "v3_edges_count": len(final_edges),
        "new_edges_count": len(new_edges),
        "nodes_by_type": {},
        "edges_by_type": {},
        "v3_sha256": v3_sha
    }
    for n in final_nodes:
        counts["nodes_by_type"][n["node_type"]] = counts["nodes_by_type"].get(n["node_type"], 0) + 1
    for e in final_edges:
        counts["edges_by_type"][e["edge_type"]] = counts["edges_by_type"].get(e["edge_type"], 0) + 1

    summary_path = os.path.join("handoff", "outbox", "007-summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(counts, f, indent=2)

    print("Task 007 parsing completed:")
    print(json.dumps(counts, indent=2))

if __name__ == "__main__":
    main()
