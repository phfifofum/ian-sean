#!/usr/bin/env python3
"""
Universal Data Loading Script with UUID Generation

This script loads JSON data into Elasticsearch indices with proper UUID generation.
Can handle any index and data format.

Usage:
    python scripts/load_data_with_uuid.py --index bullion_articles --file data.json
    python scripts/load_data_with_uuid.py --index kyc_knowledge_base --file kyc_docs.json --neo4j
    python scripts/load_data_with_uuid.py --index kyc_knowledge_base --dir data/kyc/ --neo4j

Arguments:
    --index: Target Elasticsearch index name (required)
    --file: Single JSON file to load (either --file or --dir required)
    --dir: Directory containing JSON files to load (either --file or --dir required)
    --neo4j: Also load into Neo4j graph database (optional)
    --neo4j-label: Neo4j node label (default: derived from document_type)
    --es-host: Elasticsearch host (default: localhost)
    --es-port: Elasticsearch port (default: 9200)
"""

import argparse
import asyncio
import json
import os
import uuid
import time
import sys
import re
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
import requests
from neo4j import GraphDatabase
from dotenv import load_dotenv

# Load environment
load_dotenv()

class UniversalDataLoader:
    def __init__(self, es_host="localhost", es_port=9200):
        self.es_base_url = f"http://{es_host}:{es_port}"
        self.neo4j_uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
        self.neo4j_user = os.getenv('NEO4J_USER', 'neo4j')
        self.neo4j_password = os.getenv('NEO4J_PASSWORD', 'devpassword')

        
    def generate_uuid_with_timestamp(self) -> str:
        """Generate UUID with timestamp pattern used across the system"""
        return f"{int(time.time())}-{str(uuid.uuid4())}"
    
    def ensure_document_has_uuid(self, doc: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure document has proper UUID, generate if missing"""
        if not doc.get('id'):
            doc['id'] = self.generate_uuid_with_timestamp()
            print(f"   🆔 Generated UUID: {doc['id']}")
        return doc

    def extract_title_from_content(self, content: str) -> str:
        """Extract title from markdown content (first # header)"""
        lines = content.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('# '):
                return line[2:].strip()
        return "Untitled Document"

    def extract_sections(self, content: str) -> List[Dict[str, Any]]:
        """Extract main sections from markdown content"""
        sections = []
        current_section = None
        current_content = []

        lines = content.split('\n')

        for line in lines:
            line_stripped = line.strip()

            # Check for main headers (## level)
            if line_stripped.startswith('## ') and not line_stripped.startswith('###'):
                # Save previous section if exists
                if current_section:
                    sections.append({
                        "title": current_section,
                        "content": '\n'.join(current_content).strip()
                    })

                # Start new section
                current_section = line_stripped[3:].strip()
                current_content = []
            else:
                # Add content to current section
                if current_section:  # Only add if we're in a section
                    current_content.append(line)

        # Don't forget the last section
        if current_section and current_content:
            sections.append({
                "title": current_section,
                "content": '\n'.join(current_content).strip()
            })

        return sections

    def extract_key_terms(self, content: str) -> List[str]:
        """Extract key terms and concepts from the document"""
        key_terms = set()

        # Look for bold terms (**term**)
        bold_terms = re.findall(r'\*\*(.*?)\*\*', content)
        key_terms.update([term.strip() for term in bold_terms if len(term.strip()) > 2])

        # Look for important regulatory terms
        regulatory_terms = [
            'Enhanced Due Diligence', 'EDD', 'KYC', 'AML', 'SAR', 'PEP', 'MLR',
            'Money Laundering Regulations', 'Customer Due Diligence', 'CDD',
            'Beneficial Ownership', 'UBO', 'Source of Funds', 'Source of Wealth',
            'Risk Assessment', 'FATF', 'FCA', 'NCA', 'Sanctions'
        ]

        content_upper = content.upper()
        for term in regulatory_terms:
            if term.upper() in content_upper:
                key_terms.add(term)

        return list(key_terms)[:20]  # Limit to top 20 terms

    def convert_markdown_to_json(self, file_path: Path) -> Dict[str, Any]:
        """Convert a single markdown file to JSON document structure"""
        print(f"📝 Converting markdown: {file_path.name}")

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            print(f"❌ Error reading {file_path}: {e}")
            return None

        # Extract title
        title = self.extract_title_from_content(content)

        # Generate UUID
        doc_id = self.generate_uuid_with_timestamp()

        # Create document structure with only ES fields
        document = {
            "id": doc_id,
            "title": title,
            "content": content,
            "document_type": "markdown",
            "source": "markdown",
            "timestamp": datetime.utcnow().isoformat(),
            "created_at": datetime.utcnow().isoformat()
        }

        print(f"   ✅ Converted: {title}")
        return document

    def detect_and_load_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Detect file type and load appropriately"""
        file_path = Path(file_path)

        if not file_path.exists():
            print(f"❌ File not found: {file_path}")
            return []

        # Check file extension
        if file_path.suffix.lower() == '.json':
            print(f"📄 Detected JSON file: {file_path.name}")
            return self.load_json_file(str(file_path))
        elif file_path.suffix.lower() in ['.md', '.markdown']:
            print(f"📝 Detected Markdown file: {file_path.name}")
            document = self.convert_markdown_to_json(file_path)
            return [document] if document else []
        else:
            print(f"❌ Unsupported file type: {file_path.suffix}")
            return []

    def detect_and_load_directory(self, dir_path: str) -> List[Dict[str, Any]]:
        """Detect file types in directory and load appropriately"""
        documents = []
        dir_path = Path(dir_path)

        if not dir_path.exists():
            print(f"❌ Directory not found: {dir_path}")
            return []

        # Find all supported files
        json_files = list(dir_path.glob("*.json"))
        md_files = list(dir_path.glob("*.md")) + list(dir_path.glob("*.markdown"))

        total_files = len(json_files) + len(md_files)
        print(f"📂 Found {total_files} files in {dir_path}: {len(json_files)} JSON, {len(md_files)} Markdown")

        # Process JSON files
        for json_file in json_files:
            print(f"   📄 Loading JSON: {json_file.name}")
            docs = self.load_json_file(str(json_file))
            documents.extend(docs)

        # Process Markdown files
        for md_file in md_files:
            document = self.convert_markdown_to_json(md_file)
            if document:
                documents.append(document)

        return documents
    
    def create_index_if_not_exists(self, index_name: str) -> bool:
        """Create Elasticsearch index if it doesn't exist"""
        try:
            # Check if index exists
            response = requests.head(f"{self.es_base_url}/{index_name}")
            if response.status_code == 200:
                print(f"   ✅ Index '{index_name}' already exists")
                return True
                
            # Create index with dynamic mapping
            mapping = {
                "mappings": {
                    "properties": {
                        "id": {"type": "keyword"},
                        "title": {"type": "text", "analyzer": "english"},
                        "content": {"type": "text", "analyzer": "english"},
                        "document_type": {"type": "keyword"},
                        "source": {"type": "keyword"},
                        "timestamp": {"type": "date"},
                        "created_at": {"type": "date"}
                    }
                },
                "settings": {
                    "analysis": {
                        "analyzer": {
                            "english": {
                                "type": "english"
                            }
                        }
                    }
                }
            }
            
            response = requests.put(f"{self.es_base_url}/{index_name}", 
                                  json=mapping,
                                  headers={"Content-Type": "application/json"})
            
            if response.status_code in [200, 201]:
                print(f"   ✅ Created index '{index_name}'")
                return True
            else:
                print(f"   ❌ Failed to create index '{index_name}': {response.text}")
                return False
                
        except Exception as e:
            print(f"   ❌ Error checking/creating index '{index_name}': {e}")
            return False
    
    def check_existing_documents(self, index_name: str, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Check which documents already exist in Elasticsearch by title"""
        print(f"🔍 Checking for existing documents in '{index_name}'...")
        
        existing_titles = set()
        new_documents = []
        
        try:
            # Get all existing titles from Elasticsearch
            response = requests.get(f"{self.es_base_url}/{index_name}/_search", 
                                  json={
                                      "size": 10000,
                                      "_source": ["title"],
                                      "query": {"match_all": {}}
                                  })
            
            if response.status_code == 200:
                hits = response.json().get('hits', {}).get('hits', [])
                existing_titles = {hit['_source']['title'] for hit in hits if hit.get('_source', {}).get('title')}
                print(f"   📊 Found {len(existing_titles)} existing documents")
            else:
                print(f"   ⚠️ Could not check existing documents: {response.status_code}")
                
        except Exception as e:
            print(f"   ⚠️ Error checking existing documents: {e}")
            
        # Filter out documents that already exist
        for doc in documents:
            title = doc.get('title', '')
            if title and title in existing_titles:
                print(f"   ⏭️ Skipping existing: {title[:50]}...")
            else:
                new_documents.append(doc)
                
        print(f"   🆕 {len(new_documents)} new documents to load")
        return new_documents

    def load_to_elasticsearch(self, index_name: str, documents: List[Dict[str, Any]]) -> int:
        """Load documents to Elasticsearch (skipping duplicates)"""
        print(f"📥 Loading {len(documents)} documents to Elasticsearch index '{index_name}'...")
        
        if not self.create_index_if_not_exists(index_name):
            return 0
        
        # Check for existing documents
        documents = self.check_existing_documents(index_name, documents)
        
        if not documents:
            print("   ℹ️ No new documents to load")
            return 0
            
        loaded_count = 0
        
        for doc in documents:
            try:
                # Ensure document has UUID
                doc = self.ensure_document_has_uuid(doc)
                
                # Add metadata
                doc['created_at'] = time.strftime('%Y-%m-%dT%H:%M:%SZ')
                if not doc.get('timestamp'):
                    doc['timestamp'] = doc['created_at']
                
                # Load to ES
                response = requests.post(f"{self.es_base_url}/{index_name}/_doc/{doc['id']}", 
                                       json=doc,
                                       headers={"Content-Type": "application/json"})
                
                if response.status_code in [200, 201]:
                    title = doc.get('title', doc.get('id', 'untitled'))[:50]
                    print(f"   ✅ Loaded: {title}...")
                    loaded_count += 1
                else:
                    print(f"   ❌ Failed to load document {doc.get('id', 'unknown')}: {response.text}")
                    
            except Exception as e:
                print(f"   ❌ Error loading document: {e}")
        
        print(f"📊 Successfully loaded {loaded_count}/{len(documents)} documents to '{index_name}'")
        return loaded_count
    
    def load_to_neo4j(self, documents: List[Dict[str, Any]], default_label: str = "Document") -> int:
        """Load documents to Neo4j (legacy method - creates document nodes)"""
        print(f"📥 Loading {len(documents)} documents to Neo4j (legacy mode)...")
        
        driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
        loaded_count = 0
        
        try:
            with driver.session() as session:
                for doc in documents:
                    try:
                        # Determine node label
                        doc_type = doc.get('document_type', '').replace('_', ' ').title().replace(' ', '')
                        node_label = doc_type if doc_type else default_label
                        
                        # Ensure document has UUID
                        doc = self.ensure_document_has_uuid(doc)
                        
                        # Create Neo4j node
                        query = f"""
                        MERGE (d:{node_label} {{id: $id}})
                        SET d += $properties
                        SET d.node_type = $node_type
                        SET d.created_at = datetime()
                        """
                        
                        # Prepare properties (exclude 'id' from properties)
                        properties = {k: v for k, v in doc.items() if k != 'id'}
                        
                        session.run(query, 
                                   id=doc['id'], 
                                   properties=properties,
                                   node_type=node_label.lower())
                        
                        title = doc.get('title', doc.get('id', 'untitled'))[:50]
                        print(f"   ✅ Created {node_label} node: {title}...")
                        loaded_count += 1
                        
                    except Exception as e:
                        print(f"   ❌ Error creating Neo4j node for document {doc.get('id', 'unknown')}: {e}")
                        
        finally:
            driver.close()
        
        print(f"📊 Successfully loaded {loaded_count}/{len(documents)} documents to Neo4j")
        return loaded_count
    
    def check_existing_neo4j_articles(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Check which documents already exist in Neo4j by title"""
        print(f"🔍 Checking for existing articles in Neo4j...")
        
        driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
        existing_titles = set()
        new_documents = []
        
        try:
            with driver.session() as session:
                # Get all existing article titles from Neo4j
                result = session.run("MATCH (a:Article) RETURN a.title as title")
                existing_titles = {record["title"] for record in result if record["title"]}
                print(f"   📊 Found {len(existing_titles)} existing articles in Neo4j")
                
        except Exception as e:
            print(f"   ⚠️ Error checking existing Neo4j articles: {e}")
        finally:
            driver.close()
            
        # Filter out documents that already exist
        for doc in documents:
            title = doc.get('title', '')
            if title and title in existing_titles:
                print(f"   ⏭️ Skipping existing Neo4j article: {title[:50]}...")
            else:
                new_documents.append(doc)
                
        print(f"   🆕 {len(new_documents)} new articles to process for Neo4j")
        return new_documents

    async def load_to_neo4j_with_llm_extraction(self, documents: List[Dict[str, Any]], domain: str = "kyc", document_type: str = None) -> int:
        """Load documents to Neo4j with LLM-powered entity extraction and graph creation (skipping duplicates)"""
        print(f"🧠 Loading {len(documents)} documents to Neo4j with LLM-powered Graph RAG ({domain} domain)...")
        
        # Import here to avoid dependency issues if not using LLM mode
        try:
            sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))
            from utils.graph_entity_extraction import GraphEntityExtractor
            from utils.neo4j_graph_builder import Neo4jGraphBuilder
        except ImportError as e:
            print(f"❌ Could not import LLM extraction modules: {e}")
            print("   Install required dependencies: pip install langchain-anthropic")
            return 0
        
        # Check for existing documents in Neo4j
        documents = self.check_existing_neo4j_articles(documents)
        
        if not documents:
            print("   ℹ️ No new documents to process for Neo4j")
            return 0
        
        extractor = GraphEntityExtractor()
        graph_builder = Neo4jGraphBuilder()
        
        loaded_count = 0
        
        try:
            for doc in documents:
                try:
                    # Ensure document has UUID
                    doc = self.ensure_document_has_uuid(doc)
                    
                    title = doc.get('title', 'Untitled')
                    content = doc.get('content', '')
                    
                    if not content:
                        print(f"   ⚠️ Skipping document with no content: {title[:50]}...")
                        continue
                    
                    print(f"   🧠 Processing with LLM: {title[:50]}...")
                    
                    # Determine Neo4j label based on document type
                    if document_type:
                        neo4j_label = f"{document_type.upper()}_Document"
                    elif domain.lower() == "kyc":
                        neo4j_label = "KYC_Document"
                    elif domain.lower() == "news":
                        neo4j_label = "NEWS_Article"
                    else:
                        neo4j_label = "OPS_Document"

                    print(f"   🏷️  Using Neo4j label: {neo4j_label}")

                    # Extract entities using LLM based on domain
                    if domain.lower() == "kyc":
                        entities = await extractor.extract_kyc_entities(content, title)
                        await graph_builder.create_kyc_knowledge_graph(doc, entities, neo4j_label)
                    elif domain.lower() == "news":
                        entities = await extractor.extract_news_entities(content, title)
                        await graph_builder.create_news_knowledge_graph(doc, entities, neo4j_label)
                    else:
                        print(f"   ❌ Unknown domain '{domain}' - use 'kyc' or 'news'")
                        continue
                    
                    print(f"   ✅ Created knowledge graph: {title[:50]}...")
                    loaded_count += 1
                    
                    # Small delay to avoid overwhelming the LLM API
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    print(f"   ❌ Error creating knowledge graph for {doc.get('id', 'unknown')}: {e}")
                    import traceback
                    traceback.print_exc()
                    
        finally:
            graph_builder.close()
        
        print(f"📊 Successfully created {loaded_count}/{len(documents)} knowledge graphs in Neo4j")
        return loaded_count
    
    def load_json_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Load documents from JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Handle different JSON structures
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                if 'documents' in data:
                    return data['documents']
                elif 'data' in data:
                    return data['data']
                else:
                    return [data]  # Single document
            else:
                print(f"❌ Unsupported JSON structure in {file_path}")
                return []
                
        except Exception as e:
            print(f"❌ Error loading JSON file {file_path}: {e}")
            return []
    
    def load_json_directory(self, dir_path: str) -> List[Dict[str, Any]]:
        """Load all JSON files from directory"""
        documents = []
        dir_path = Path(dir_path)
        
        if not dir_path.exists():
            print(f"❌ Directory not found: {dir_path}")
            return []
        
        json_files = list(dir_path.glob("*.json"))
        print(f"📂 Found {len(json_files)} JSON files in {dir_path}")
        
        for json_file in json_files:
            print(f"   📄 Loading {json_file.name}...")
            docs = self.load_json_file(str(json_file))
            documents.extend(docs)
        
        return documents

async def main():
    parser = argparse.ArgumentParser(description="Universal Data Loading Script with UUID Generation")
    parser.add_argument("--index", required=True, help="Target Elasticsearch index name")
    parser.add_argument("--file", help="JSON file to load")
    parser.add_argument("--dir", help="Directory containing JSON files")
    parser.add_argument("--neo4j", action="store_true", help="Also load into Neo4j (legacy mode)")
    parser.add_argument("--neo4j-llm", choices=["kyc", "news"], help="Load into Neo4j with LLM-powered Graph RAG (specify domain: kyc or news)")
    parser.add_argument("--neo4j-label", help="Neo4j node label (default: derived from document_type)")
    parser.add_argument("--doc-type", choices=["kyc", "news", "ops"], help="Document type for proper labeling (kyc, news, ops)")
    parser.add_argument("--es-host", default="localhost", help="Elasticsearch host")
    parser.add_argument("--es-port", type=int, default=9200, help="Elasticsearch port")
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.file and not args.dir:
        print("❌ Either --file or --dir must be specified")
        sys.exit(1)
    
    if args.file and args.dir:
        print("❌ Cannot specify both --file and --dir")
        sys.exit(1)
    
    if args.neo4j and args.neo4j_llm:
        print("❌ Cannot specify both --neo4j and --neo4j-llm")
        sys.exit(1)
    
    # Initialize loader
    loader = UniversalDataLoader(args.es_host, args.es_port)
    
    print(f"🚀 Universal Data Loader")
    print(f"📍 Target index: {args.index}")
    print(f"🔗 Elasticsearch: {args.es_host}:{args.es_port}")
    if args.neo4j:
        print(f"🕸️  Neo4j: {loader.neo4j_uri} (legacy mode)")
    elif args.neo4j_llm:
        print(f"🧠 Neo4j: {loader.neo4j_uri} (LLM-powered Graph RAG - {args.neo4j_llm} domain)")
    print("=" * 50)
    
    # Load documents with automatic file type detection
    documents = []
    if args.file:
        print(f"📄 Loading file: {args.file}")
        documents = loader.detect_and_load_file(args.file)
    else:
        print(f"📂 Loading directory: {args.dir}")
        documents = loader.detect_and_load_directory(args.dir)
    
    if not documents:
        print("❌ No documents loaded")
        sys.exit(1)
    
    print(f"📊 Total documents to process: {len(documents)}")
    print("=" * 50)
    
    # Load to Elasticsearch
    es_count = loader.load_to_elasticsearch(args.index, documents)
    
    # Load to Neo4j if requested
    neo4j_count = 0
    if args.neo4j:
        # Legacy mode - creates document nodes
        default_label = args.neo4j_label or "Document"
        neo4j_count = loader.load_to_neo4j(documents, default_label)
    elif args.neo4j_llm:
        # LLM-powered Graph RAG mode
        neo4j_count = await loader.load_to_neo4j_with_llm_extraction(documents, args.neo4j_llm, args.doc_type)
    
    print("=" * 50)
    print(f"✅ Data loading complete!")
    print(f"📊 Elasticsearch ({args.index}): {es_count} documents")
    if args.neo4j:
        print(f"🕸️  Neo4j (legacy): {neo4j_count} nodes")
    elif args.neo4j_llm:
        print(f"🧠 Neo4j (Graph RAG): {neo4j_count} knowledge graphs")

if __name__ == "__main__":
    asyncio.run(main())