# TeXGraph in Neo4j (demo export)

Generated 2026-11-28 by `export_neo4j.py` from `data/graph_candidates_v3.jsonl`.

## What is in it
- `nodes.csv`: 7,876 nodes. Command 7,532 · Environment 195 · Package 144 · Class 4 · Core 1. (7,842 declared nodes + 34 packages/environments that edges point to but the parser did not declare.) Command argument schemas (ARG_SCHEMA, 5,758 records) are a node property `arg_schemas`, not relationships.
- `edges.csv`: 10,345 relationships. REQUIRES_PKG 8,884 · SCOPED_TO 651 · REQUIRES_CLS 568 · REQUIRES_DEP 238 · CONFLICTS_WITH 2 · LOAD_BEFORE 2. The raw file has 18,286 edge records because the same fact is cited on several .cwl lines; here they are merged and every citation is kept in `evidence`.
- Fixes applied: `\chapter` no longer linked to the kernel (only report/book); `\theHchapter` class edge dropped (5 edges removed). Conflict/load-order rules added from the compile mining (notes/003-conflict-mining.md).

## Load it (Neo4j Desktop or Aura, Neo4j 5, no plugins)
1. Create a database and start it.
2. Copy `nodes.csv` and `edges.csv` into the database's `import` folder (Desktop: ... > Open folder > Import).
3. Run `import.cypher` in Neo4j Browser.
4. Run the queries in `demo_queries.cypher`. Query 2 (tikz's dependency chain) is the best live visual.

## Note for the presentation
Neo4j is used here for exploration and the demo only. The experiments use the same facts from the JSONL file in memory; results do not depend on Neo4j.
