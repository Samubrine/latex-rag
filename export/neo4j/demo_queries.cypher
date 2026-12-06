// 1. Which package provides \captionof?  (the pilot-3 example)
MATCH (c:Command {name: '\\captionof'})-[r:REQUIRES_PKG]->(p:Package)
RETURN c.name, p.name, r.evidence;

// 2. What does tikz load behind the scenes? (dependency chain: the part that needs a graph)
MATCH path = (p:Package {name: 'tikz'})-[:REQUIRES_DEP*1..3]->(q:Package)
RETURN path;

// 3. Commands that exist only in report/book (not article)
MATCH (c:Command)-[:REQUIRES_CLS]->(k:Class) WHERE k.name IN ['report', 'book']
RETURN c.name, collect(k.name) LIMIT 25;

// 4. Compile-tested conflicts and load-order rules
MATCH (a:Package)-[r:CONFLICTS_WITH|LOAD_BEFORE]->(b:Package)
RETURN a.name, type(r), b.name;

// 5. Commands only valid inside one environment
MATCH (c:Command)-[:SCOPED_TO]->(e:Environment {name: 'itemize'})
RETURN c.name LIMIT 25;

// 6. Overview for a slide: counts per node kind and per relationship type
MATCH (n:TeXNode) RETURN n.kind, count(*) ORDER BY count(*) DESC;
MATCH ()-[r]->() RETURN type(r), count(*) ORDER BY count(*) DESC;
