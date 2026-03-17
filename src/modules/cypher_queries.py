"""
Cypher queries used for Neo4j graph database operations.

These queries define the graph schema and data manipulation
patterns for the legal case knowledge graph.
"""

cypher_query_check_case_graph_exists = """
OPTIONAL MATCH (n:CaseDetails {CaseID: $case_id})
RETURN n IS NOT NULL AS exists
"""

cypher_query_clean_graph = """
MATCH (n:CaseDetails {CaseID: $case_id})
OPTIONAL MATCH (n)-[r]->(k)
DETACH DELETE n, k
"""

cypher_query_to_upload_case_details = """
MERGE (c:CaseDetails {CaseID: $CaseID})
SET c += $props
RETURN id(c) AS node_id
"""

cypher_query_to_upload_case_linkage_2 = """
MERGE (n:{label} {{id: $id}})
SET n += $props
WITH n
MATCH (c:CaseDetails {{CaseID: $case_id}})
MERGE (c)-[:HAS_{label_upper}]->(n)
"""

cypher_query_to_upload_arguments_linkage = """
MERGE (n:{label} {{id: $id}})
SET n += $props
WITH n
MATCH (c:CaseDetails {{CaseID: $case_id}})-[]->(p: {label_party})
MERGE (p)-[:HAS_{label_upper}]->(n)
"""

cypher_query_to_link_issue_laws = """
MATCH (i:issue_of_law {id: $id})
OPTIONAL MATCH (c:Case {ILOCaseNo: $case_id})
WITH i, c
WHERE i IS NOT NULL AND c IS NOT NULL
MERGE (i)-[:CASE_REFERRED]->(c)
RETURN i, c
"""

cypher_query_to_retrieve_graph_using_caseid = """
MATCH (start:CaseDetails {CaseID: $case_id})
CALL apoc.path.subgraphAll(start, {})
YIELD nodes, relationships
RETURN nodes, relationships
"""

cypher_query_for_new_data_section_retrieval = """
MATCH (sec:section {legislation_name: $act_name})
WHERE sec.tag_id in ["section_138", "section_139",
"section_140","section_141","section_142","section_143"]
RETURN sec.content as SectionContent, sec.tag_id as SectionNumber, sec.legislation_name as ActName
"""
