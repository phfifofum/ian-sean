#!/usr/bin/env python3
"""
Search and Agent Test - Test all search methods and LangGraph news broadcast agent
Requires data to be already populated by test_acquisition_only.py
"""
import asyncio
import sys
import logging
import json
from pathlib import Path
from typing import List, Dict, Any, TypedDict
from datetime import datetime
from dotenv import load_dotenv
import os
import sqlite3

# Load environment variables
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# LangGraph imports
from langgraph.graph import StateGraph, END
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_anthropic import ChatAnthropic

# Local service imports
from services.base import LocalContentStorage
from services.intelligence import LocalIntelligenceService
from services.graph_rag import EnhancedGraphRAGService

class BroadcastState(TypedDict):
    """State for the broadcast agent workflow"""
    query: str
    search_results: List[Dict[str, Any]]
    classified_articles: Dict[str, List[Dict[str, Any]]]
    broadcast_sections: Dict[str, str]
    final_report: str
    processing_log: List[str]

class SearchAndAgentTester:
    """Combined search testing and LangGraph news broadcast agent"""
    
    def __init__(self):
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            api_key=os.getenv('ANTHROPIC_API_KEY'),
            temperature=0.1
        )
        self.storage = LocalContentStorage()
        self.intelligence = LocalIntelligenceService(os.getenv('ANTHROPIC_API_KEY'))
        self.graph_rag = EnhancedGraphRAGService()
    
    async def check_data_availability(self):
        """Check if we have data to work with"""
        print("📊 CHECKING DATA AVAILABILITY")
        print("=" * 50)
        
        # Check SQLite
        try:
            articles = await self.storage.list_articles({'limit': 100})
            print(f"✅ SQLite: {len(articles)} articles available")
            sqlite_count = len(articles)
        except Exception as e:
            print(f"❌ SQLite unavailable: {e}")
            sqlite_count = 0
        
        # Check Neo4j
        try:
            await self.graph_rag.connect()
            article_count = await self.graph_rag.get_article_count()
            print(f"✅ Neo4j: {article_count} articles in graph database")
            await self.graph_rag.close()
            neo4j_count = article_count
        except Exception as e:
            print(f"❌ Neo4j unavailable: {e}")
            neo4j_count = 0
        
        # Check JSON files
        articles_dir = Path("../data/articles")
        if articles_dir.exists():
            json_files = list(articles_dir.glob("*.json"))
            print(f"✅ File System: {len(json_files)} JSON files")
            json_count = len(json_files)
        else:
            print("❌ Articles directory not found")
            json_count = 0
        
        total_data = max(sqlite_count, neo4j_count, json_count)
        print(f"\n📈 Data Status: {total_data} articles available for search")
        
        if total_data == 0:
            print("⚠️ WARNING: No data found! Run 'python tests/test_acquisition_only.py' first")
            return False
        
        print("✅ Data ready for search and agent testing")
        print("=" * 50)
        return True
    
    async def test_all_search_methods(self, query: str = "gold"):
        """Test all 5 search methods with detailed results"""
        print(f"\n🔍 COMPREHENSIVE SEARCH TEST: '{query}'")
        print("=" * 70)
        
        search_results = {}
        
        # 1. Raw Database Search
        print("\n1️⃣ RAW DATABASE SEARCH")
        print("-" * 30)
        try:
            articles_db = "../data/articles.db"
            if Path(articles_db).exists():
                conn = sqlite3.connect(articles_db)
                cursor = conn.execute("SELECT COUNT(*) FROM articles")
                total_articles = cursor.fetchone()[0]
                print(f"📈 Total articles in database: {total_articles}")
                
                search_term = f"%{query}%"
                cursor = conn.execute("""
                    SELECT title, source, url, content_summary
                    FROM articles 
                    WHERE title LIKE ? OR content_summary LIKE ?
                    ORDER BY created_at DESC
                    LIMIT 5
                """, (search_term, search_term))
                
                results = cursor.fetchall()
                print(f"✅ Raw SQL found {len(results)} matching articles")
                
                for i, (title, source, url, summary) in enumerate(results, 1):
                    print(f"   {i}. {title[:60]}...")
                    print(f"      Source: {source}")
                
                conn.close()
                search_results['raw_db'] = len(results)
            else:
                print("❌ Articles database not found")
                search_results['raw_db'] = 0
                
        except Exception as e:
            print(f"❌ Raw database search failed: {e}")
            search_results['raw_db'] = 0
        
        # 2. SQLite FTS Search
        print("\n2️⃣ SQLITE FTS SEARCH")
        print("-" * 30)
        try:
            results = await self.storage.search_articles({'q': query, 'limit': 10})
            print(f"✅ SQLite FTS found {len(results)} articles")
            
            for i, article in enumerate(results[:3], 1):
                title = article.get('title', 'No title')
                source = article.get('source', 'Unknown')
                print(f"   {i}. {title[:60]}...")
                print(f"      Source: {source}")
            
            search_results['sqlite_fts'] = len(results)
            
        except Exception as e:
            print(f"❌ SQLite FTS search failed: {e}")
            search_results['sqlite_fts'] = 0
        
        # 3. Graph RAG Search
        print("\n3️⃣ GRAPH RAG SEARCH")
        print("-" * 30)
        try:
            await self.graph_rag.connect()
            hybrid_results = await self.graph_rag.hybrid_search(query)
            
            total_graph_results = 0
            for search_type, results in hybrid_results.items():
                if results:
                    print(f"   📋 {search_type.upper()}: {len(results)} articles found")
                    total_graph_results += len(results)
                    for i, article in enumerate(results[:2], 1):
                        title = article.get('title', 'No title')
                        source = article.get('source', 'Unknown')
                        print(f"      {i}. {title[:50]}...")
            
            print(f"✅ Graph RAG total: {total_graph_results} results across all methods")
            search_results['graph_rag'] = total_graph_results
            
            await self.graph_rag.close()
            
        except Exception as e:
            print(f"❌ Graph RAG search failed: {e}")
            search_results['graph_rag'] = 0
        
        # 4. LLM Query Interpretation
        print("\n4️⃣ LLM QUERY INTERPRETATION")
        print("-" * 30)
        try:
            interpretation = await self.intelligence.interpret_query(query)
            
            print(f"✅ Claude Sonnet 4 Analysis:")
            if interpretation.get('search_intent'):
                print(f"   🎯 Intent: {interpretation['search_intent']}")
            if interpretation.get('key_terms'):
                key_terms = interpretation['key_terms'][:5]
                print(f"   🔑 Key Terms: {', '.join(key_terms)}")
            if interpretation.get('categories'):
                categories = interpretation['categories'][:3]
                print(f"   📂 Categories: {', '.join(categories)}")
            
            search_results['llm_interpret'] = 1
            
        except Exception as e:
            print(f"❌ LLM query interpretation failed: {e}")
            search_results['llm_interpret'] = 0
        
        # 5. File System Search
        print("\n5️⃣ FILE SYSTEM SEARCH")
        print("-" * 30)
        try:
            articles_dir = Path("../data/articles")
            if articles_dir.exists():
                json_files = list(articles_dir.glob("*.json"))
                print(f"📄 Searching {len(json_files)} JSON files")
                
                matching_files = []
                for json_file in json_files[:20]:
                    try:
                        with open(json_file, 'r') as f:
                            content = f.read()
                            if query.lower() in content.lower():
                                matching_files.append(json_file)
                    except Exception:
                        continue
                
                print(f"✅ Found {len(matching_files)} files containing '{query}'")
                
                import json
                for i, file_path in enumerate(matching_files[:3], 1):
                    try:
                        with open(file_path, 'r') as f:
                            article_data = json.load(f)
                        print(f"   {i}. {article_data.get('title', 'No title')[:60]}...")
                        print(f"      Source: {article_data.get('source', 'Unknown')}")
                    except Exception:
                        continue
                
                search_results['file_system'] = len(matching_files)
            else:
                print("❌ Articles directory not found")
                search_results['file_system'] = 0
                
        except Exception as e:
            print(f"❌ File system search failed: {e}")
            search_results['file_system'] = 0
        
        # Search Results Summary
        print(f"\n📊 SEARCH RESULTS SUMMARY")
        print("=" * 70)
        working_count = sum(1 for count in search_results.values() if count > 0)
        total_methods = len(search_results)
        
        for method, count in search_results.items():
            method_name = method.replace('_', ' ').title()
            status = "✅" if count > 0 else "❌"
            print(f"   {status} {method_name}: {count} results")
        
        print(f"\n🎯 Search System Status: {working_count}/{total_methods} methods operational")
        
        if working_count == total_methods:
            print("✅ All search systems operational!")
        elif working_count >= 3:
            print("⚠️ Core search functionality available")
        else:
            print("❌ Multiple search systems need attention")
        
        return search_results
    
    async def run_news_broadcast_agent(self, query: str = "trump"):
        """Run the LangGraph news broadcast agent"""
        print(f"\n🎬 NEWS BROADCAST AGENT: '{query}'")
        print("=" * 70)
        
        # Simple workflow implementation without full LangGraph complexity
        processing_log = [f"🚀 Starting broadcast generation for: {query}"]
        
        # Step 1: Search for articles
        print("🔍 Searching for articles...")
        search_results = []
        
        try:
            # Get articles from SQLite
            sqlite_results = await self.storage.search_articles({'q': query, 'limit': 8})
            search_results.extend(sqlite_results)
            processing_log.append(f"📊 Found {len(sqlite_results)} articles from SQLite")
            
            # Get articles from Graph RAG if available
            try:
                await self.graph_rag.connect()
                hybrid_results = await self.graph_rag.hybrid_search(query)
                
                for search_type, results in hybrid_results.items():
                    if results:
                        search_results.extend(results)
                        processing_log.append(f"🕸️ Found {len(results)} articles from Graph RAG ({search_type})")
                
                await self.graph_rag.close()
            except Exception as e:
                processing_log.append(f"⚠️ Graph RAG unavailable: {e}")
            
            # Deduplicate by URL
            seen_urls = set()
            unique_results = []
            for article in search_results:
                url = article.get('url', '')
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    unique_results.append(article)
            
            search_results = unique_results[:10]  # Limit to 10 most relevant
            processing_log.append(f"✅ Total unique articles: {len(search_results)}")
            
        except Exception as e:
            processing_log.append(f"❌ Search error: {e}")
            search_results = []
        
        if not search_results:
            print("⚠️ No articles found - cannot generate broadcast")
            return {"success": False, "error": "No articles found", "processing_log": processing_log}
        
        # Step 2: Classify stories by importance
        print("📝 Classifying stories by importance...")
        try:
            article_summaries = []
            for i, article in enumerate(search_results):
                summary = {
                    "index": i,
                    "title": article.get('title', 'No title'),
                    "source": article.get('source', 'Unknown'),
                    "content_preview": (article.get('content', '') or article.get('summary', ''))[:200]
                }
                article_summaries.append(summary)
            
            classification_prompt = f"""
You are a professional news director classifying stories about "{query}" for a broadcast report.

Here are {len(article_summaries)} articles to classify:

{json.dumps(article_summaries, indent=2)}

Classify each article into one of three categories:
- BREAKING: Urgent, recent developments that should lead the broadcast
- MAJOR: Important stories that deserve significant coverage
- MINOR: Relevant but less critical stories for brief mention

Respond with ONLY a JSON object in this format:
{{
  "breaking": [list of article indices],
  "major": [list of article indices], 
  "minor": [list of article indices]
}}

Focus on recency, impact, and relevance to "{query}".
"""
            
            messages = [
                SystemMessage(content="You are a professional news director. Classify news stories by importance for broadcast."),
                HumanMessage(content=classification_prompt)
            ]
            response = await self.llm.ainvoke(messages)
            
            classification_text = response.content.strip()
            if classification_text.startswith('```json'):
                classification_text = classification_text.replace('```json', '').replace('```', '').strip()
            
            classification = json.loads(classification_text)
            
            # Build classified articles
            classified = {"breaking": [], "major": [], "minor": []}
            for category in ["breaking", "major", "minor"]:
                indices = classification.get(category, [])
                for idx in indices:
                    if 0 <= idx < len(search_results):
                        classified[category].append(search_results[idx])
            
            processing_log.append(f"📊 Classification: {len(classified['breaking'])} breaking, {len(classified['major'])} major, {len(classified['minor'])} minor stories")
            
        except Exception as e:
            processing_log.append(f"❌ Classification error: {e}")
            # Default classification - put all in major
            classified = {
                "breaking": [],
                "major": search_results[:5],
                "minor": search_results[5:]
            }
        
        # Step 3: Generate broadcast script
        print("📺 Generating broadcast script...")
        
        # Determine lead story
        lead_article = None
        if classified["breaking"]:
            lead_article = classified["breaking"][0]
        elif classified["major"]:
            lead_article = classified["major"][0]
        
        if lead_article:
            try:
                lead_prompt = f"""
Write a compelling lead story for a news broadcast about "{query}".

ARTICLE DETAILS:
- Title: {lead_article.get('title', '')}
- Source: {lead_article.get('source', 'Unknown')}
- Content: {(lead_article.get('content', '') or lead_article.get('summary', ''))[:800]}

BROADCAST STYLE:
- Professional news anchor tone
- 150-200 words maximum
- Lead with most important information
- Include relevant context
- Use present tense for recent events

Write the broadcast script:
"""
                
                messages = [
                    SystemMessage(content="You are a professional news anchor. Write compelling broadcast scripts."),
                    HumanMessage(content=lead_prompt)
                ]
                response = await self.llm.ainvoke(messages)
                
                lead_story = response.content.strip()
                processing_log.append(f"✅ Lead story written: {len(lead_story)} characters")
                
            except Exception as e:
                lead_story = f"We're following developments regarding {query}. Stay tuned for updates."
                processing_log.append(f"❌ Lead story error: {e}")
        else:
            lead_story = f"No significant developments to report regarding {query} at this time."
        
        # Generate comprehensive Claude report similar to test_final_6urls.py
        try:
            print("📊 Generating comprehensive Claude analysis report...")
            
            # Prepare detailed article data for Claude
            detailed_articles = []
            for i, article in enumerate(search_results, 1):
                detailed_articles.append({
                    'order': i,
                    'title': article.get('title', 'Unknown'),
                    'source_domain': article.get('source', 'Unknown'),
                    'url': article.get('url', ''),
                    'content_summary': (article.get('content', '') or article.get('summary', ''))[:500],
                    'key_entities': article.get('entities', []),
                    'main_topics': article.get('topics', []),
                    'sentiment': article.get('sentiment', 0),
                    'published_date': article.get('published_date', article.get('created_at', 'Unknown'))
                })
            
            # Create comprehensive report using Claude
            report_prompt = f"""
Create a comprehensive news broadcast analysis report for "{query.upper()}" from {len(detailed_articles)} articles:

DETAILED ARTICLE DATA (in order of relevance):
{json.dumps(detailed_articles, indent=2)}

STORY CLASSIFICATION:
- Breaking Stories: {len(classified['breaking'])}
- Major Stories: {len(classified['major'])}
- Minor Stories: {len(classified['minor'])}

Generate a structured broadcast-style report with clickable sources:

## 1. EXECUTIVE SUMMARY
Brief overview of key developments regarding {query}

## 2. LEAD STORY ANALYSIS
Detailed analysis of the most important development with full context

## 3. ARTICLE-BY-ARTICLE BREAKDOWN (maintain order)
For each article, include:
- **[Source Title](URL)** format for clickable links
- Key insights and developments
- Relevance to {query}
- Impact assessment

## 4. CROSS-STORY INSIGHTS
- Common themes across all sources
- Timeline of developments
- Geographic and political implications

## 5. MARKET AND POLITICAL IMPLICATIONS
- Economic impact analysis
- Policy implications
- Future outlook

IMPORTANT: 
- Use EXACT URLs from the article data for all clickable links
- Use professional broadcast news tone
- Focus on factual analysis and context
- Make every source title clickable using [Title](URL) format
"""

            messages = [
                SystemMessage(content="You are a professional news analyst creating comprehensive broadcast reports."),
                HumanMessage(content=report_prompt)
            ]
            response = await self.llm.ainvoke(messages)
            
            claude_analysis = response.content.strip()
            processing_log.append(f"✅ Comprehensive Claude analysis generated: {len(claude_analysis)} characters")
            
        except Exception as e:
            claude_analysis = f"Error generating comprehensive analysis: {e}"
            processing_log.append(f"❌ Claude analysis error: {e}")
        
        # Build final comprehensive report
        timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        report_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        total_articles = len(classified["breaking"]) + len(classified["major"]) + len(classified["minor"])
        
        broadcast_report = f"""# Comprehensive News Broadcast Analysis Report - {query.upper()}
*Generated: {timestamp}*

**Query**: {query}  
**Articles Analyzed**: {total_articles} from multiple sources  
**Story Classification**: {len(classified['breaking'])} breaking, {len(classified['major'])} major, {len(classified['minor'])} minor  

**Article Processing Summary**:
"""
        
        # Add article summary
        for article in detailed_articles:
            source_summary = f"{article['order']}. **{article['source_domain']}**: {article['title'][:60]}..."
            if article.get('published_date') and article['published_date'] != 'Unknown':
                source_summary += f" ({article['published_date']})"
            broadcast_report += f"\n{source_summary}"
        
        broadcast_report += f"""

---

{claude_analysis}

---

## REFERENCES

"""
        
        # Add clickable references
        for i, article in enumerate(detailed_articles, 1):
            article_url = article.get('url', '')
            if article_url:
                broadcast_report += f"{i}. [{article['title']}]({article_url}) - {article['source_domain']}\n"
            else:
                broadcast_report += f"{i}. {article['title']} - {article['source_domain']} (No URL available)\n"
        
        broadcast_report += f"""
*Report generated using comprehensive news analysis including multi-source search, AI-powered story classification, and professional broadcast formatting.*
        """.strip()
        
        # Save the report to file
        report_filename = f"broadcast_analysis_{query}_{report_timestamp}.md"
        try:
            with open(report_filename, 'w') as f:
                f.write(broadcast_report)
            processing_log.append(f"📄 Report saved to: {report_filename}")
            print(f"📊 Comprehensive broadcast report saved: {report_filename}")
        except Exception as e:
            processing_log.append(f"❌ Could not save report file: {e}")
            print(f"⚠️ Could not save report file: {e}")
        
        processing_log.append("🎉 Broadcast report completed!")
        
        return {
            "success": True,
            "query": query,
            "report": broadcast_report,
            "processing_log": processing_log,
            "statistics": {
                "total_articles": len(search_results),
                "breaking_stories": len(classified["breaking"]),
                "major_stories": len(classified["major"]),
                "minor_stories": len(classified["minor"])
            }
        }

async def main():
    """Test search methods and run news broadcast agent"""
    print("🔍 SEARCH SYSTEM AND NEWS AGENT TEST")
    print("=" * 70)
    print("Testing all search methods and LangGraph news broadcast agent")
    print("=" * 70)
    
    tester = SearchAndAgentTester()
    
    # Check if we have data to work with
    has_data = await tester.check_data_availability()
    if not has_data:
        print("\n❌ CANNOT PROCEED: No data available")
        print("🔄 Please run: python tests/test_acquisition_only.py")
        return
    
    # Test all search methods
    search_results = await tester.test_all_search_methods("gold")
    
    # Run news broadcast agent
    print(f"\n🎬 RUNNING NEWS BROADCAST AGENT")
    print("=" * 70)
    
    agent_result = await tester.run_news_broadcast_agent("trump")
    
    if agent_result["success"]:
        print("✅ BROADCAST GENERATION SUCCESSFUL!")
        
        print("\n📊 PROCESSING LOG:")
        for log_entry in agent_result["processing_log"]:
            print(f"   {log_entry}")
        
        print(f"\n📈 AGENT STATISTICS:")
        stats = agent_result["statistics"]
        print(f"   • Total Articles: {stats['total_articles']}")
        print(f"   • Breaking Stories: {stats['breaking_stories']}")
        print(f"   • Major Stories: {stats['major_stories']}")
        print(f"   • Brief Items: {stats['minor_stories']}")
        
        print(f"\n🎯 BROADCAST REPORT:")
        print("=" * 70)
        print(agent_result["report"])
        print("=" * 70)
        
    else:
        print("❌ BROADCAST GENERATION FAILED!")
        print(f"Error: {agent_result['error']}")
        for log_entry in agent_result.get("processing_log", []):
            print(f"   {log_entry}")
    
    # Final summary
    working_search_methods = sum(1 for count in search_results.values() if count > 0)
    total_search_methods = len(search_results)
    
    print(f"\n✨ TEST SUMMARY")
    print("=" * 70)
    print(f"🔍 Search Methods: {working_search_methods}/{total_search_methods} operational")
    print(f"🎬 News Agent: {'✅ Working' if agent_result['success'] else '❌ Failed'}")
    print(f"📅 Completed: {datetime.now().strftime('%H:%M:%S')}")

if __name__ == "__main__":
    asyncio.run(main())