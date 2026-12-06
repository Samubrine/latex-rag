// TeXGraph -> Neo4j (no plugins needed). Copy nodes.csv and edges.csv into the database's import folder,
// then run this whole file in Neo4j Browser (the :auto prefix is needed for IN TRANSACTIONS).
CREATE CONSTRAINT texgraph_id IF NOT EXISTS FOR (n:TeXNode) REQUIRE n.id IS UNIQUE;

:auto LOAD CSV WITH HEADERS FROM 'file:///nodes.csv' AS r
CALL { WITH r MERGE (n:TeXNode {id: r.id}) SET n.name = r.name, n.kind = r.label, n.evidence = r.evidence, n.arg_schemas = r.arg_schemas } IN TRANSACTIONS OF 2000 ROWS;

MATCH (n:TeXNode {kind: 'Command'}) SET n:Command;
MATCH (n:TeXNode {kind: 'Environment'}) SET n:Environment;
MATCH (n:TeXNode {kind: 'Package'}) SET n:Package;
MATCH (n:TeXNode {kind: 'Class'}) SET n:Class;
MATCH (n:TeXNode {kind: 'Core'}) SET n:Core;

:auto LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS r WITH r WHERE r.type = 'REQUIRES_PKG'
CALL { WITH r MATCH (a:TeXNode {id: r.start}), (b:TeXNode {id: r.end}) CREATE (a)-[:REQUIRES_PKG {condition: r.condition, evidence: r.evidence, source: r.source}]->(b) } IN TRANSACTIONS OF 2000 ROWS;
:auto LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS r WITH r WHERE r.type = 'REQUIRES_CLS'
CALL { WITH r MATCH (a:TeXNode {id: r.start}), (b:TeXNode {id: r.end}) CREATE (a)-[:REQUIRES_CLS {condition: r.condition, evidence: r.evidence, source: r.source}]->(b) } IN TRANSACTIONS OF 2000 ROWS;
:auto LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS r WITH r WHERE r.type = 'REQUIRES_DEP'
CALL { WITH r MATCH (a:TeXNode {id: r.start}), (b:TeXNode {id: r.end}) CREATE (a)-[:REQUIRES_DEP {condition: r.condition, evidence: r.evidence, source: r.source}]->(b) } IN TRANSACTIONS OF 2000 ROWS;
:auto LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS r WITH r WHERE r.type = 'SCOPED_TO'
CALL { WITH r MATCH (a:TeXNode {id: r.start}), (b:TeXNode {id: r.end}) CREATE (a)-[:SCOPED_TO {condition: r.condition, evidence: r.evidence, source: r.source}]->(b) } IN TRANSACTIONS OF 2000 ROWS;
:auto LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS r WITH r WHERE r.type = 'CONFLICTS_WITH'
CALL { WITH r MATCH (a:TeXNode {id: r.start}), (b:TeXNode {id: r.end}) CREATE (a)-[:CONFLICTS_WITH {condition: r.condition, evidence: r.evidence, source: r.source}]->(b) } IN TRANSACTIONS OF 2000 ROWS;
:auto LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS r WITH r WHERE r.type = 'LOAD_BEFORE'
CALL { WITH r MATCH (a:TeXNode {id: r.start}), (b:TeXNode {id: r.end}) CREATE (a)-[:LOAD_BEFORE {condition: r.condition, evidence: r.evidence, source: r.source}]->(b) } IN TRANSACTIONS OF 2000 ROWS;

// Check: should return 7876 nodes and 10345 relationships
MATCH (n:TeXNode) RETURN count(n);
MATCH ()-[r]->() RETURN count(r);
