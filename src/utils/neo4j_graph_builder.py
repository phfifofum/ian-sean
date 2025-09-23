"""
Neo4j Graph Builder for LLM-Inferred Knowledge Graphs
Creates proper graph structures from LLM-extracted entities and relationships
"""

import logging
from typing import Dict, Any, List
from neo4j import GraphDatabase
import os

logger = logging.getLogger(__name__)

class Neo4jGraphBuilder:
    """Builds Neo4j knowledge graphs from LLM-extracted entities"""
    
    def __init__(self):
        self.driver = GraphDatabase.driver(
            os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
            auth=(os.getenv('NEO4J_USER', 'neo4j'), os.getenv('NEO4J_PASSWORD', 'devpassword'))
        )
    
    def close(self):
        """Close Neo4j connection"""
        if self.driver:
            self.driver.close()
    
    async def create_kyc_knowledge_graph(self, article_data: Dict[str, Any], kyc_entities: Any, node_label: str = "KYC_Document") -> str:
        """Create KYC knowledge graph from article and LLM-extracted entities"""
        
        article_id = article_data['id']
        title = article_data.get('title', 'Untitled')
        
        logger.info(f"🕸️ Creating KYC knowledge graph for: {title[:50]}...")
        
        with self.driver.session() as session:
            # 1. Create lightweight document node with specified label
            session.run(f"""
                MERGE (a:{node_label} {{id: $id}})
                SET a.title = $title,
                    a.source = $source,
                    a.domain = 'kyc',
                    a.created_at = datetime(),
                    a.content_length = $content_length
            """, 
            id=article_id,
            title=title,
            source=article_data.get('source', ''),
            content_length=len(article_data.get('content', ''))
            )
            
            # 2. Create Regulatory Concept nodes
            for concept in kyc_entities.regulatory_concepts:
                session.run(f"""
                    MERGE (c:Regulatory_Concept {{name: $concept}})
                    SET c.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:MENTIONS]->(c)
                """, concept=concept, article_id=article_id)
            
            # 3. Create Compliance Procedure nodes
            for procedure in kyc_entities.compliance_procedures:
                session.run(f"""
                    MERGE (p:Compliance_Procedure {{name: $procedure}})
                    SET p.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:DESCRIBES]->(p)
                """, procedure=procedure, article_id=article_id)
            
            # 4. Create Risk Factor nodes
            for risk in kyc_entities.risk_factors:
                session.run(f"""
                    MERGE (r:Risk_Factor {{name: $risk}})
                    SET r.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:IDENTIFIES]->(r)
                """, risk=risk, article_id=article_id)
            
            # 5. Create Documentation Requirement nodes
            for doc_req in kyc_entities.documentation_requirements:
                session.run(f"""
                    MERGE (d:Documentation_Requirement {{name: $doc_req}})
                    SET d.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:SPECIFIES]->(d)
                """, doc_req=doc_req, article_id=article_id)
            
            # 6. Create Regulatory Authority nodes
            for authority in kyc_entities.regulatory_authorities:
                session.run(f"""
                    MERGE (auth:Regulatory_Authority {{name: $authority}})
                    SET auth.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:REFERENCES]->(auth)
                """, authority=authority, article_id=article_id)
            
            # 7. Create Threshold nodes with context
            for threshold in kyc_entities.thresholds_and_limits:
                session.run(f"""
                    MERGE (t:Threshold {{value: $threshold, context: $context}})
                    SET t.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:DEFINES]->(t)
                """,
                threshold=threshold.get('threshold', ''),
                context=threshold.get('context', ''),
                article_id=article_id)
            
            # 8. Create Key Definition nodes
            for definition in kyc_entities.key_definitions:
                session.run(f"""
                    MERGE (def:Definition {{term: $term}})
                    SET def.explanation = $definition,
                        def.domain = 'kyc'

                    MERGE (a:{node_label} {{id: $article_id}})
                    MERGE (a)-[:DEFINES]->(def)
                """,
                term=definition.get('term', ''),
                definition=definition.get('definition', ''),
                article_id=article_id)
            
            # 9. Create LLM-inferred relationships between entities
            for relationship in kyc_entities.relationships:
                rel_type = relationship.get('relationship', 'RELATES_TO').upper()
                from_entity = relationship.get('from', '')
                to_entity = relationship.get('to', '')
                
                if from_entity and to_entity:
                    # Create relationship between any two entities (flexible matching)
                    session.run(f"""
                        MATCH (from_node)
                        WHERE from_node.name = $from_entity OR from_node.term = $from_entity
                        
                        MATCH (to_node) 
                        WHERE to_node.name = $to_entity OR to_node.term = $to_entity
                        
                        MERGE (from_node)-[r:{rel_type}]->(to_node)
                        SET r.inferred_by = 'llm',
                            r.source_article = $article_id,
                            r.created_at = datetime()
                    """, 
                    from_entity=from_entity,
                    to_entity=to_entity,
                    article_id=article_id)
        
        logger.info(f"✅ Created KYC knowledge graph with {len(kyc_entities.regulatory_concepts + kyc_entities.compliance_procedures + kyc_entities.risk_factors)} entities")
        return article_id
    
    async def create_news_knowledge_graph(self, article_data: Dict[str, Any], news_entities: Any, node_label: str = "NEWS_Article") -> str:
        """Create news knowledge graph from article and LLM-extracted entities"""
        
        article_id = article_data['id']
        title = article_data.get('title', 'Untitled')
        
        logger.info(f"🕸️ Creating news knowledge graph for: {title[:50]}...")
        
        with self.driver.session() as session:
            # 1. Create lightweight Article node with specified label
            session.run(f"""
                MERGE (a:{node_label} {{id: $id}})
                SET a.title = $title,
                    a.source = $source,
                    a.domain = 'news',
                    a.created_at = datetime(),
                    a.content_length = $content_length
            """, 
            id=article_id,
            title=title,
            source=article_data.get('source', ''),
            content_length=len(article_data.get('content', ''))
            )
            
            # 2. Create Market Concept nodes
            for concept in news_entities.market_concepts:
                session.run("""
                    MERGE (c:Market_Concept {name: $concept})
                    SET c.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:DISCUSSES]->(c)
                """, concept=concept, article_id=article_id)
            
            # 3. Create Financial Instrument nodes
            for instrument in news_entities.financial_instruments:
                session.run("""
                    MERGE (i:Financial_Instrument {name: $instrument})
                    SET i.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:MENTIONS]->(i)
                """, instrument=instrument, article_id=article_id)
            
            # 4. Create Economic Indicator nodes
            for indicator in news_entities.economic_indicators:
                session.run("""
                    MERGE (ind:Economic_Indicator {name: $indicator})
                    SET ind.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:REFERENCES]->(ind)
                """, indicator=indicator, article_id=article_id)
            
            # 5. Create Institution nodes
            for institution in news_entities.institutions_and_organizations:
                session.run("""
                    MERGE (inst:Institution {name: $institution})
                    SET inst.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:MENTIONS]->(inst)
                """, institution=institution, article_id=article_id)
            
            # 6. Create Person nodes
            for person in news_entities.people_and_officials:
                session.run("""
                    MERGE (p:Person {name: $person})
                    SET p.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:QUOTES]->(p)
                """, person=person, article_id=article_id)
            
            # 7. Create Geographic Region nodes
            for region in news_entities.geographical_regions:
                session.run("""
                    MERGE (geo:Geographic_Region {name: $region})
                    SET geo.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:COVERS]->(geo)
                """, region=region, article_id=article_id)
            
            # 8. Create Market Event nodes
            for event in news_entities.market_events:
                session.run("""
                    MERGE (e:Market_Event {name: $event})
                    SET e.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:REPORTS]->(e)
                """, event=event, article_id=article_id)
            
            # 9. Create Sentiment Driver nodes
            for sentiment in news_entities.sentiment_drivers:
                session.run("""
                    MERGE (s:Sentiment_Driver {factor: $factor})
                    SET s.impact = $impact,
                        s.domain = 'news'
                    
                    MERGE (a:{node_label} {id: $article_id})
                    MERGE (a)-[:IDENTIFIES]->(s)
                """, 
                factor=sentiment.get('factor', ''),
                impact=sentiment.get('impact', ''),
                article_id=article_id)
            
            # 10. Create LLM-inferred relationships
            for relationship in news_entities.relationships:
                rel_type = relationship.get('relationship', 'RELATES_TO').upper()
                from_entity = relationship.get('from', '')
                to_entity = relationship.get('to', '')
                
                if from_entity and to_entity:
                    session.run(f"""
                        MATCH (from_node)
                        WHERE from_node.name = $from_entity OR from_node.factor = $from_entity
                        
                        MATCH (to_node) 
                        WHERE to_node.name = $to_entity OR to_node.factor = $to_entity
                        
                        MERGE (from_node)-[r:{rel_type}]->(to_node)
                        SET r.inferred_by = 'llm',
                            r.source_article = $article_id,
                            r.created_at = datetime()
                    """, 
                    from_entity=from_entity,
                    to_entity=to_entity,
                    article_id=article_id)
        
        logger.info(f"✅ Created news knowledge graph with {len(news_entities.market_concepts + news_entities.financial_instruments + news_entities.economic_indicators)} entities")
        return article_id


# Convenience functions
async def create_kyc_graph(article_data: Dict[str, Any], kyc_entities: Any) -> str:
    """Convenience function for creating KYC knowledge graph"""
    builder = Neo4jGraphBuilder()
    try:
        return await builder.create_kyc_knowledge_graph(article_data, kyc_entities)
    finally:
        builder.close()

async def create_news_graph(article_data: Dict[str, Any], news_entities: Any) -> str:
    """Convenience function for creating news knowledge graph"""
    builder = Neo4jGraphBuilder()
    try:
        return await builder.create_news_knowledge_graph(article_data, news_entities)
    finally:
        builder.close()