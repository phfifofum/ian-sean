"""
LLM-Powered Graph Entity Extraction for Knowledge Graph Creation
Uses Claude Sonnet 4 to infer entities, concepts, and relationships from documents
"""

import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '.'))
from llm_models import get_claude_4_sonnet

logger = logging.getLogger(__name__)

# Open-ended entity extraction schemas - LLM infers everything
class KYCEntityExtraction(BaseModel):
    """Open-ended KYC entity extraction - LLM discovers all relevant concepts"""
    
    regulatory_concepts: List[str] = Field(
        description="Regulatory concepts the LLM identifies (e.g., 'PEP', 'Enhanced_Due_Diligence', 'Sanctions_Screening')"
    )
    
    compliance_procedures: List[str] = Field(
        description="Compliance procedures the LLM finds (e.g., 'Senior_Management_Approval', 'Source_Of_Wealth_Verification')"
    )
    
    risk_factors: List[str] = Field(
        description="Risk factors the LLM identifies (e.g., 'High_Risk_Jurisdiction', 'Complex_Ownership_Structure')"
    )
    
    documentation_requirements: List[str] = Field(
        description="Documentation requirements the LLM finds (e.g., 'Identity_Verification', 'Financial_Statements')"
    )
    
    regulatory_authorities: List[str] = Field(
        description="Regulatory bodies/authorities mentioned (e.g., 'FCA', 'FINMA', 'FATF')"
    )
    
    thresholds_and_limits: List[Dict[str, str]] = Field(
        description="Monetary thresholds or limits with their context (e.g., [{'threshold': '€15,000', 'context': 'Enhanced_Due_Diligence_Trigger'}])"
    )
    
    relationships: List[Dict[str, str]] = Field(
        description="Relationships between concepts the LLM infers (e.g., [{'from': 'PEP', 'relationship': 'REQUIRES', 'to': 'Enhanced_Due_Diligence'}])"
    )
    
    key_definitions: List[Dict[str, str]] = Field(
        description="Important definitions or explanations (e.g., [{'term': 'Beneficial_Owner', 'definition': 'Individual owning >25% shares'}])"
    )


class NewsEntityExtraction(BaseModel):
    """Open-ended news entity extraction - LLM discovers all relevant concepts"""
    
    market_concepts: List[str] = Field(
        description="Market-related concepts (e.g., 'Gold_Price_Volatility', 'Interest_Rate_Policy', 'Inflation_Expectations')"
    )
    
    financial_instruments: List[str] = Field(
        description="Financial instruments mentioned (e.g., 'Gold_ETF', 'Precious_Metals_Futures', 'Treasury_Bonds')"
    )
    
    economic_indicators: List[str] = Field(
        description="Economic indicators referenced (e.g., 'CPI', 'GDP_Growth', 'Unemployment_Rate')"
    )
    
    institutions_and_organizations: List[str] = Field(
        description="Institutions and organizations (e.g., 'Federal_Reserve', 'Bank_Of_England', 'IMF')"
    )
    
    people_and_officials: List[str] = Field(
        description="People and officials mentioned (e.g., 'Jerome_Powell', 'Christine_Lagarde')"
    )
    
    geographical_regions: List[str] = Field(
        description="Countries, regions, or markets (e.g., 'United_States', 'European_Union', 'Asian_Markets')"
    )
    
    market_events: List[str] = Field(
        description="Significant market events or developments (e.g., 'Fed_Rate_Decision', 'Brexit_Impact', 'Trade_War')"
    )
    
    relationships: List[Dict[str, str]] = Field(
        description="Relationships between concepts (e.g., [{'from': 'Interest_Rates', 'relationship': 'INVERSELY_AFFECTS', 'to': 'Gold_Prices'}])"
    )
    
    sentiment_drivers: List[Dict[str, str]] = Field(
        description="Factors driving market sentiment (e.g., [{'factor': 'Inflation_Concerns', 'impact': 'Bullish_Gold'}])"
    )


class GraphEntityExtractor:
    """LLM-powered entity extractor for creating knowledge graphs"""
    
    def __init__(self):
        self.llm = get_claude_4_sonnet(temperature=0.1)  # Low temperature for consistent extraction
    
    async def extract_kyc_entities(self, content: str, title: str = "") -> KYCEntityExtraction:
        """Extract KYC entities and relationships from document content"""
        
        parser = PydanticOutputParser(pydantic_object=KYCEntityExtraction)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert KYC/AML compliance analyst. Analyze the provided document and extract all relevant compliance concepts, procedures, requirements, and relationships.

Be comprehensive and infer:
- Regulatory concepts (PEP, Enhanced Due Diligence, etc.)
- Compliance procedures and requirements
- Risk factors and classifications
- Documentation requirements
- Regulatory authorities
- Monetary thresholds and limits
- Relationships between concepts
- Key definitions and explanations

Extract entities as they appear in the document - don't limit yourself to predefined lists. Use clear, consistent naming (e.g., 'Enhanced_Due_Diligence' rather than 'EDD').

For relationships, identify logical connections like:
- X REQUIRES Y (PEP REQUIRES Enhanced_Due_Diligence)
- X APPLIES_TO Y (High_Risk_Classification APPLIES_TO Offshore_Entities)  
- X TRIGGERS Y (Large_Cash_Transaction TRIGGERS Suspicious_Activity_Review)

{format_instructions}"""),
            ("human", "Document Title: {title}\n\nDocument Content:\n{content}")
        ])
        
        prompt = prompt.partial(format_instructions=parser.get_format_instructions())
        
        try:
            logger.info(f"🧠 Extracting KYC entities from: {title[:50]}...")
            
            chain = prompt | self.llm | parser
            result = await chain.ainvoke({
                "content": content[:8000],  # Limit content length for LLM
                "title": title
            })
            
            logger.info(f"✅ Extracted {len(result.regulatory_concepts)} regulatory concepts, {len(result.relationships)} relationships")
            return result
            
        except Exception as e:
            logger.error(f"❌ KYC entity extraction failed: {e}")
            # Return empty extraction rather than failing
            return KYCEntityExtraction(
                regulatory_concepts=[],
                compliance_procedures=[],
                risk_factors=[],
                documentation_requirements=[],
                regulatory_authorities=[],
                thresholds_and_limits=[],
                relationships=[],
                key_definitions=[]
            )
    
    async def extract_news_entities(self, content: str, title: str = "") -> NewsEntityExtraction:
        """Extract news entities and relationships from article content"""
        
        parser = PydanticOutputParser(pydantic_object=NewsEntityExtraction)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert financial news analyst. Analyze the provided news article and extract all relevant market concepts, instruments, indicators, and relationships.

Be comprehensive and infer:
- Market concepts and themes
- Financial instruments mentioned
- Economic indicators and metrics
- Institutions and organizations
- People and officials
- Geographical regions and markets
- Significant market events
- Relationships between concepts
- Sentiment-driving factors

Extract entities as they naturally appear - don't limit yourself. Use clear, consistent naming (e.g., 'Federal_Reserve' not 'Fed', 'Gold_Price_Volatility' not just 'volatility').

For relationships, identify market connections like:
- X AFFECTS Y (Interest_Rates AFFECTS Gold_Prices)
- X CORRELATES_WITH Y (Inflation CORRELATES_WITH Precious_Metals_Demand)
- X DRIVES Y (Central_Bank_Policy DRIVES Market_Sentiment)

{format_instructions}"""),
            ("human", "Article Title: {title}\n\nArticle Content:\n{content}")
        ])
        
        prompt = prompt.partial(format_instructions=parser.get_format_instructions())
        
        try:
            logger.info(f"🧠 Extracting news entities from: {title[:50]}...")
            
            chain = prompt | self.llm | parser
            result = await chain.ainvoke({
                "content": content[:8000],  # Limit content length for LLM
                "title": title
            })
            
            logger.info(f"✅ Extracted {len(result.market_concepts)} market concepts, {len(result.relationships)} relationships")
            return result
            
        except Exception as e:
            logger.error(f"❌ News entity extraction failed: {e}")
            # Return empty extraction rather than failing
            return NewsEntityExtraction(
                market_concepts=[],
                financial_instruments=[],
                economic_indicators=[],
                institutions_and_organizations=[],
                people_and_officials=[],
                geographical_regions=[],
                market_events=[],
                relationships=[],
                sentiment_drivers=[]
            )


# Convenience functions for easy import
async def extract_kyc_entities(content: str, title: str = "") -> KYCEntityExtraction:
    """Convenience function for KYC entity extraction"""
    extractor = GraphEntityExtractor()
    return await extractor.extract_kyc_entities(content, title)

async def extract_news_entities(content: str, title: str = "") -> NewsEntityExtraction:
    """Convenience function for news entity extraction"""
    extractor = GraphEntityExtractor()
    return await extractor.extract_news_entities(content, title)