"""
KYC Communication Supervisor - Handles Staff Queries and Compliance Search
==========================================================================

Processes internal staff queries about KYC compliance, policies, and procedures.
Uses ElasticAndNeoSearch for comprehensive knowledge base search.

Key Features:
- LLM-powered query interpretation
- Elasticsearch + Neo4j Graph RAG search
- Comprehensive compliance responses
- Search result deduplication
- Confidence scoring and reference tracking
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime
import logging
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from utils.llm_models import get_supervisor_llm
from utils.elastic_and_neo_search import ElasticAndNeoSearch

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== STATE SCHEMA ====================

class CommunicationState(TypedDict):
    """Communication supervisor state for staff queries"""
    
    # SHARED KEYS WITH MASTER STATE - these must match exactly
    messages: Annotated[List[BaseMessage], add_messages]
    customer_id: str
    customer_data: Dict[str, Any]
    
    # QUERY PROCESSING KEYS
    user_query: Optional[str]
    query_type: str  # 'policy', 'regulation', 'procedure', 'general'
    query_response: Optional[str]
    
    # SEARCH RESULTS
    search_results: Optional[Dict[str, Any]]
    search_references: Optional[List[Dict[str, Any]]]
    
    # WORKFLOW TRACKING
    workflow_status: str
    confidence_score: float
    reasoning: List[str]

# ==================== LLM RESPONSE SCHEMAS ====================

class QueryAnalysis(BaseModel):
    """LLM response for query interpretation"""
    query_type: str = Field(description="Type of query: policy, regulation, procedure, or general")
    search_terms: List[str] = Field(description="Key terms to search for")
    expected_sources: List[str] = Field(description="Expected document types or sources")
    complexity: str = Field(description="Query complexity: simple, moderate, or complex")
    reasoning: str = Field(description="Analysis reasoning")

class ComplianceResponse(BaseModel):
    """LLM response for compliance guidance"""
    primary_answer: str = Field(description="Main answer to the query")
    key_requirements: List[str] = Field(description="Key compliance requirements")
    practical_steps: List[str] = Field(description="Practical implementation steps")
    applicable_thresholds: Dict[str, str] = Field(description="Relevant thresholds or limits")
    confidence_score: float = Field(description="Response confidence 0-1")
    elasticsearch_summary: str = Field(description="Summary of Elasticsearch results")
    graph_relationships_summary: str = Field(description="Summary of graph relationship findings")

# ==================== SUPERVISOR IMPLEMENTATION ====================

class CommunicationSupervisor:
    """Communication Supervisor for handling staff queries with search-based responses"""
    
    def __init__(self):
        self.llm = get_supervisor_llm()
        self.search_util = None
        
    async def initialize_search(self) -> None:
        """Initialize search utility for KYC knowledge base"""
        try:
            self.search_util = ElasticAndNeoSearch(
                elasticsearch_index=['kyc_knowledge_base'],
                neo4j_domain_config={
                    'name': 'kyc_compliance',
                    'entity_label': 'Entity',
                    'article_label': 'Regulation', 
                    'topic_label': 'Topic',
                    'source_label': 'Source',
                    'mentions_relationship': 'MENTIONS',
                    'covers_relationship': 'COVERS',
                    'published_by_relationship': 'PUBLISHED_BY',
                    'implemented_by_relationship': 'IMPLEMENTED_BY',
                    'defines_relationship': 'DEFINES'
                }
            )
            logger.info("✅ Communication supervisor: Search utility initialized")
        except Exception as e:
            logger.error(f"❌ Communication supervisor: Search initialization failed: {e}")
            raise

    async def analyze_query(self, query_text: str) -> QueryAnalysis:
        """Analyze staff query to determine search strategy"""
        logger.info(f"🔍 Analyzing query: {query_text}")
        
        analysis_prompt = f"""
        Analyze this KYC staff query and determine the best search strategy:
        
        Query: "{query_text}"
        
        Classify the query type and identify key search terms:
        
        Query Types:
        - policy: Company internal policies and procedures
        - regulation: AML/KYC regulations and legal requirements  
        - procedure: Step-by-step processes and workflows
        - general: General compliance questions
        
        For each query, identify:
        1. The most appropriate query type
        2. Key search terms to use
        3. Expected document sources
        4. Query complexity level
        """
        
        try:
            llm_with_structured_output = self.llm.with_structured_output(QueryAnalysis)
            analysis = await llm_with_structured_output.ainvoke([
                SystemMessage(content="You are a KYC compliance analyst. Analyze queries to optimize search strategy."),
                HumanMessage(content=analysis_prompt)
            ])
            
            logger.info(f"✅ Query analysis: {analysis.query_type} - {analysis.complexity}")
            return analysis
            
        except Exception as e:
            logger.error(f"❌ Query analysis failed: {e}")
            # Fallback analysis
            return QueryAnalysis(
                query_type="general",
                search_terms=[query_text],
                expected_sources=["kyc_knowledge_base"],
                complexity="simple",
                reasoning=f"Fallback analysis due to error: {e}"
            )

    async def search_knowledge_base(self, analysis: QueryAnalysis) -> Dict[str, Any]:
        """Search knowledge base using analyzed query"""
        logger.info(f"🔍 Searching knowledge base with {len(analysis.search_terms)} terms")
        
        if not self.search_util:
            await self.initialize_search()
            
        try:
            # Construct search query from analysis
            search_query = " ".join(analysis.search_terms)
            
            # Use unified search utility
            search_results = await self.search_util.db_search(
                query=search_query,
                agent_type="kyc", 
                limit=10,
                graph_service=True  # Enable graph RAG
            )
            
            logger.info(f"✅ Search completed: {search_results.get('summary', {}).get('final_unique_count', 0)} results")
            return search_results
            
        except Exception as e:
            logger.error(f"❌ Knowledge base search failed: {e}")
            return {
                "articles": [],
                "graph_results": [],
                "summary": {"final_unique_count": 0}
            }

    async def generate_compliance_response(
        self, 
        query_text: str, 
        search_results: Dict[str, Any], 
        analysis: QueryAnalysis
    ) -> ComplianceResponse:
        """Generate comprehensive compliance response using LLM"""
        logger.info("🧠 Generating compliance response with LLM")
        
        # Prepare search context for LLM
        elasticsearch_context = []
        for result in search_results.get("elasticsearch_results", [])[:5]:
            elasticsearch_context.append({
                "title": result.get("title", ""),
                "content": result.get("content", "")[:500],  # First 500 chars
                "document_type": result.get("document_type", ""),
                "score": result.get("score", 0.0)
            })
        
        graph_context = []
        for result in search_results.get("graph_results", [])[:3]:
            graph_context.append({
                "relationship_type": result.get("relationship_type", ""),
                "connected_topics": result.get("connected_topics", []),
                "strength": result.get("relationship_strength", 0.0)
            })
        
        response_prompt = f"""
        Generate a comprehensive compliance response for this KYC staff query:
        
        Query: "{query_text}"
        Query Type: {analysis.query_type}
        
        Search Results Context:
        
        Elasticsearch Results ({len(elasticsearch_context)} found):
        {elasticsearch_context}
        
        Graph Relationships ({len(graph_context)} found):
        {graph_context}
        
        Provide:
        1. A clear, actionable answer to the query
        2. Key compliance requirements that apply
        3. Practical steps for implementation
        4. Any relevant thresholds or limits
        5. Confidence score based on available information
        6. Summary of search results used
        """
        
        try:
            llm_with_structured_output = self.llm.with_structured_output(ComplianceResponse)
            response = await llm_with_structured_output.ainvoke([
                SystemMessage(content="You are a KYC compliance expert. Provide comprehensive, accurate guidance based on search results."),
                HumanMessage(content=response_prompt)
            ])
            
            logger.info(f"✅ Response generated with confidence: {response.confidence_score}")
            return response
            
        except Exception as e:
            logger.error(f"❌ Response generation failed: {e}")
            # Fallback response
            return ComplianceResponse(
                primary_answer=f"Based on available information for '{query_text}': Please consult compliance documentation for specific guidance.",
                key_requirements=[],
                practical_steps=[],
                applicable_thresholds={},
                confidence_score=0.3,
                elasticsearch_summary="Search results unavailable due to processing error",
                graph_relationships_summary="Graph analysis unavailable"
            )

    @staticmethod
    def create_compiled_subgraph():
        """Create compiled communication supervisor subgraph"""
        return CommunicationSupervisor._create_workflow().compile()
        
    @staticmethod
    def _create_workflow() -> StateGraph:
        """Create the communication supervisor workflow"""
        
        async def communication_supervisor_node(state: CommunicationState) -> Dict[str, Any]:
            """Main communication supervisor processing node"""
            logger.info("=== COMMUNICATION SUPERVISOR STARTING ===")
            
            supervisor = CommunicationSupervisor()
            
            try:
                # Extract query
                user_query = state.get("user_query", "")
                if not user_query:
                    logger.warning("No user query provided")
                    return {
                        "query_response": "No query provided",
                        "workflow_status": "completed",
                        "communication_supervisor_task_status": "task_complete",
                        "confidence_score": 0.0,
                        "reasoning": ["No query text provided for processing"],
                        "messages": [HumanMessage(content="No query provided")]
                    }
                
                logger.info(f"Processing query: {user_query}")
                
                # Step 1: Analyze query
                analysis = await supervisor.analyze_query(user_query)
                logger.info(f"Query classified as: {analysis.query_type}")
                
                # Step 2: Search knowledge base
                search_results = await supervisor.search_knowledge_base(analysis)
                results_count = search_results.get("summary", {}).get("final_unique_count", 0)
                logger.info(f"Found {results_count} search results")
                
                # Step 3: Generate compliance response
                compliance_response = await supervisor.generate_compliance_response(
                    user_query, search_results, analysis
                )
                
                # Step 4: Format final response
                final_response = compliance_response.primary_answer
                
                # Add structured sections
                if compliance_response.key_requirements:
                    final_response += f"\n\n**Key Requirements:**"
                    for req in compliance_response.key_requirements[:5]:
                        final_response += f"\n• {req}"
                
                if compliance_response.practical_steps:
                    final_response += f"\n\n**Implementation Steps:**"
                    for step in compliance_response.practical_steps[:5]:
                        final_response += f"\n• {step}"
                
                if compliance_response.applicable_thresholds:
                    final_response += f"\n\n**Applicable Thresholds:**"
                    for threshold, value in compliance_response.applicable_thresholds.items():
                        final_response += f"\n• {threshold}: {value}"
                
                # Add search summaries
                if compliance_response.elasticsearch_summary:
                    final_response += f"\n\n**📚 Knowledge Base Results:** {compliance_response.elasticsearch_summary}"
                
                if compliance_response.graph_relationships_summary:
                    final_response += f"\n\n**🔗 Related Topics:** {compliance_response.graph_relationships_summary}"
                
                # Add results summary
                final_response += f"\n\n**🔍 Search Results Summary:**"
                final_response += f"\n• Total Results: {results_count}"
                final_response += f"\n• Elasticsearch Matches: {len(search_results.get('elasticsearch_results', []))}"
                final_response += f"\n• Graph Relationships: {len(search_results.get('graph_results', []))}"
                
                # Prepare search references for UI
                references = []
                for result in search_results.get("elasticsearch_results", []):
                    references.append({
                        "type": "elasticsearch_direct",
                        "source": "KYC Knowledge Base",
                        "title": result.get("title", ""),
                        "document_type": result.get("document_type", ""),
                        "relevance_score": result.get("score", 0.0)
                    })
                
                for relation in search_results.get("graph_results", []):
                    references.append({
                        "type": "graph_relationship", 
                        "relationship_type": relation.get("relationship_type", "RELATED_TO"),
                        "strength": relation.get("relationship_strength", 0.0),
                        "connected_elements": relation.get("connected_topics", [])
                    })
                
                logger.info("✅ Communication supervisor completed successfully")
                
                return {
                    "query_response": final_response,
                    "query_type": analysis.query_type,
                    "search_results": search_results,  # Full search results for UI
                    "search_references": references,
                    "workflow_status": "completed",
                    "communication_supervisor_task_status": "task_complete",
                    "confidence_score": compliance_response.confidence_score,
                    "reasoning": [
                        f"Query analyzed as: {analysis.query_type}",
                        f"Search completed: {results_count} results found",
                        f"Response generated with {compliance_response.confidence_score:.2f} confidence"
                    ],
                    "messages": [HumanMessage(content="COMMUNICATION_SUPERVISOR TASK COMPLETE")]
                }
                
            except Exception as e:
                logger.error(f"❌ Communication supervisor failed: {e}")
                return {
                    "query_response": f"Error processing query: {str(e)}. Please try again or contact support.",
                    "workflow_status": "failed",
                    "communication_supervisor_task_status": "failed",
                    "confidence_score": 0.0,
                    "reasoning": [f"Communication supervisor error: {e}"],
                    "messages": [HumanMessage(content=f"Communication supervisor failed: {e}")]
                }
        
        # Build workflow
        workflow = StateGraph(CommunicationState)
        workflow.add_node("communication_supervisor", communication_supervisor_node)
        workflow.set_entry_point("communication_supervisor")
        workflow.add_edge("communication_supervisor", END)
        
        return workflow

# ==================== TESTING ====================

async def test_communication_supervisor():
    """Test the communication supervisor"""
    logger.info("🧪 Testing Communication Supervisor")
    
    # Test query
    test_query = "customer due diligence"
    
    supervisor = CommunicationSupervisor()
    
    try:
        # Test query analysis
        analysis = await supervisor.analyze_query(test_query)
        print(f"✅ Query Analysis: {analysis.query_type} - {analysis.reasoning}")
        
        # Test search
        await supervisor.initialize_search()
        search_results = await supervisor.search_knowledge_base(analysis)
        results_count = search_results.get("summary", {}).get("final_unique_count", 0)
        print(f"✅ Search Results: {results_count} found")
        
        # Test response generation
        response = await supervisor.generate_compliance_response(test_query, search_results, analysis)
        print(f"✅ Response Generated: {response.confidence_score:.2f} confidence")
        print(f"Response: {response.primary_answer[:200]}...")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_communication_supervisor())