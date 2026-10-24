import os
import sys
import glob
import json
import re

def parse_args(sig):
    """
    Parse argument schema from signature string after the command name.
    Finds {} and [] parameters.
    """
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

def parse_cwl_file(filepath, pkg_name, via_include=None):
    filename = os.path.basename(filepath)
    raw_nodes = []
    edges = []
    skipped = []

    # Node for the package itself
    pkg_node = {
        "type": "NODE",
        "node_type": "PKG",
        "id": pkg_name,
        "condition": None,
        "evidence": {"file": filename, "line": 1},
        "source": "cwl"
    }
    if via_include:
        pkg_node["via_include"] = via_include
    raw_nodes.append(pkg_node)

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    in_keyvals = False
    option_stack = []

    for line_num, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line:
            continue

        # Condition tracking with stack
        if line.startswith("#ifOption:"):
            opt_name = line[len("#ifOption:"):].strip()
            option_stack.append(opt_name)
            continue

        if line.startswith("#endif"):
            if option_stack:
                option_stack.pop()
            continue

        current_condition = option_stack[-1] if option_stack else None

        # Keyvals block
        if line.startswith("#keyvals"):
            in_keyvals = True
            continue
        if line.startswith("#endkeyvals"):
            in_keyvals = False
            continue
        if in_keyvals:
            continue

        # Directive: #include:<packagename>
        if line.startswith("#include:"):
            dep = line[len("#include:"):].strip().split()[0].split('#')[0].strip()
            if dep:
                e = {
                    "type": "EDGE",
                    "edge_type": "REQUIRES_DEP",
                    "src": pkg_name,
                    "dst": dep,
                    "condition": current_condition,
                    "evidence": {"file": filename, "line": line_num},
                    "source": "cwl"
                }
                if via_include:
                    e["via_include"] = via_include
                edges.append(e)
            else:
                skipped.append((filename, line_num, line, "Empty #include target"))
            continue

        # Other comment directives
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
            if via_include:
                env_node["via_include"] = via_include
            raw_nodes.append(env_node)

            e = {
                "type": "EDGE",
                "edge_type": "REQUIRES_PKG",
                "src": env_name,
                "src_type": "ENV",
                "dst": pkg_name,
                "condition": current_condition,
                "evidence": {"file": filename, "line": line_num},
                "source": "cwl"
            }
            if via_include:
                e["via_include"] = via_include
            edges.append(e)
            continue

        # Command definitions: starts with \
        if line.startswith("\\"):
            scope_envs = []
            code_part = line
            if "#/" in line:
                parts = line.split("#/", 1)
                code_part = parts[0]
                scope_part = parts[1].split("#")[0].strip()
                if scope_part:
                    # Could be comma-separated list of environments per doc: /env1,env2,...
                    scope_envs = [s.strip() for s in scope_part.split(",") if s.strip()]
            elif "#" in line:
                code_part = line.split("#")[0]

            m_cmd = re.match(r"^(\\[a-zA-Z@]+|\\[^a-zA-Z@s])(.*)$", code_part)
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
            if via_include:
                cmd_node["via_include"] = via_include
            raw_nodes.append(cmd_node)

            e_req = {
                "type": "EDGE",
                "edge_type": "REQUIRES_PKG",
                "src": cmd_name,
                "src_type": "CMD",
                "dst": pkg_name,
                "condition": current_condition,
                "evidence": {"file": filename, "line": line_num},
                "source": "cwl"
            }
            if via_include:
                e_req["via_include"] = via_include
            edges.append(e_req)

            for se in scope_envs:
                e_scope = {
                    "type": "EDGE",
                    "edge_type": "SCOPED_TO",
                    "src": cmd_name,
                    "dst": se,
                    "condition": current_condition,
                    "evidence": {"file": filename, "line": line_num},
                    "source": "cwl"
                }
                if via_include:
                    e_scope["via_include"] = via_include
                edges.append(e_scope)

            args = parse_args(sig_part)
            if args:
                e_arg = {
                    "type": "EDGE",
                    "edge_type": "ARG_SCHEMA",
                    "src": cmd_name,
                    "args": args,
                    "condition": current_condition,
                    "evidence": {"file": filename, "line": line_num},
                    "source": "cwl"
                }
                if via_include:
                    e_arg["via_include"] = via_include
                edges.append(e_arg)
            continue

        skipped.append((filename, line_num, line, "Non-command non-directive line"))

    return raw_nodes, edges, skipped

def deduplicate_nodes(raw_nodes):
    deduped = {}
    for n in raw_nodes:
        key = (n["node_type"], n["id"])
        if key not in deduped:
            node_copy = dict(n)
            node_copy["evidence_all"] = [n["evidence"]]
            deduped[key] = node_copy
        else:
            deduped[key]["evidence_all"].append(n["evidence"])
            # If an existing node has condition and this one is unconditional, update condition
            if deduped[key].get("condition") is not None and n.get("condition") is None:
                deduped[key]["condition"] = None
    return list(deduped.values())

def main():
    pkg_list_path = os.path.join("data", "packages.txt")
    with open(pkg_list_path, "r", encoding="utf-8") as f:
        packages = [p.strip() for p in f if p.strip()]

    cwl_dir = os.path.join("data", "cwl")
    cwl_inc_dir = os.path.join("data", "cwl_inc")

    all_raw_nodes = []
    all_edges = []
    all_skipped = []
    missing_cwl = []

    # 1. Parse base packages
    for pkg in packages:
        cwl_path = os.path.join(cwl_dir, f"{pkg}.cwl")
        if not os.path.exists(cwl_path):
            missing_cwl.append(pkg)
            continue
        nodes, edges, skipped = parse_cwl_file(cwl_path, pkg)
        all_raw_nodes.extend(nodes)
        all_edges.extend(edges)
        all_skipped.extend(skipped)

    # 2. Parse include-closure packages in data/cwl_inc
    # Map which parent included them
    inc_parent_map = {}
    for e in all_edges:
        if e["edge_type"] == "REQUIRES_DEP" and e.get("condition") is None:
            dep = e["dst"]
            if dep not in packages and dep not in inc_parent_map:
                inc_parent_map[dep] = e["src"]

    if os.path.exists(cwl_inc_dir):
        inc_files = glob.glob(os.path.join(cwl_inc_dir, "*.cwl"))
        for p in inc_files:
            inc_pkg = os.path.basename(p)[:-4]
            parent = inc_parent_map.get(inc_pkg, "include_closure")
            nodes, edges, skipped = parse_cwl_file(p, inc_pkg, via_include=parent)
            all_raw_nodes.extend(nodes)
            all_edges.extend(edges)
            all_skipped.extend(skipped)

    raw_nodes_count = len(all_raw_nodes)
    deduped_nodes = deduplicate_nodes(all_raw_nodes)
    deduped_nodes_count = len(deduped_nodes)

    counts = {
        "nodes_before_dedup": raw_nodes_count,
        "nodes_after_dedup": deduped_nodes_count,
        "nodes_by_type": {},
        "edges_by_type": {},
        "conditional_edges": sum(1 for e in all_edges if e.get("condition") is not None),
        "unconditional_edges": sum(1 for e in all_edges if e.get("condition") is None)
    }

    for n in deduped_nodes:
        counts["nodes_by_type"][n["node_type"]] = counts["nodes_by_type"].get(n["node_type"], 0) + 1
    for e in all_edges:
        counts["edges_by_type"][e["edge_type"]] = counts["edges_by_type"].get(e["edge_type"], 0) + 1

    # Output data/graph_candidates_v2.jsonl
    out_graph_path = os.path.join("data", "graph_candidates_v2.jsonl")
    with open(out_graph_path, "w", encoding="utf-8") as f:
        for n in deduped_nodes:
            f.write(json.dumps(n) + "\n")
        for e in all_edges:
            f.write(json.dumps(e) + "\n")

    summary = {
        "counts": counts,
        "total_records": deduped_nodes_count + len(all_edges),
        "missing_cwl_packages": missing_cwl,
        "include_closure_count": len(glob.glob(os.path.join(cwl_inc_dir, "*.cwl"))) if os.path.exists(cwl_inc_dir) else 0,
        "command_used": "python src/cwl_parse.py"
    }

    summary_path = os.path.join("handoff", "outbox", "002-b-summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("002-b parsing finished:")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
