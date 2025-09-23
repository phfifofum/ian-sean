#!/usr/bin/env python3
"""
Convert KYC Markdown SOPs to JSON for Database Loading

This script converts markdown files from the kyc-docs directory into JSON format
suitable for loading into Elasticsearch and Neo4j databases.

Usage:
    python scripts/convert_kyc_md_to_json.py
    python scripts/convert_kyc_md_to_json.py --input-dir kyc-docs --output-file kyc_knowledge_base.json

The script will:
1. Read all .md files from the kyc-docs directory
2. Extract title, content, and metadata from each file
3. Convert to JSON format with proper structure for ES/Neo4j
4. Generate document types and categories
5. Create a single JSON file ready for loading
"""

import json
import os
import re
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import argparse

class KYCMarkdownConverter:
    def __init__(self, input_dir: str = "kyc-docs", output_file: str = "kyc_knowledge_base.json"):
        self.input_dir = Path(input_dir)
        self.output_file = Path(output_file)
        self.documents = []

        # Document type mapping based on filename patterns
        self.doc_type_mapping = {
            "01-uk-money-laundering-regulations": {"type": "regulation", "category": "legal_framework"},
            "02-company-aml-policy": {"type": "policy", "category": "internal_policy"},
            "03-onboarding-individuals": {"type": "procedure", "category": "customer_onboarding"},
            "04-onboarding-companies": {"type": "procedure", "category": "customer_onboarding"},
            "05-onboarding-trusts": {"type": "procedure", "category": "customer_onboarding"},
            "06-offshore-jurisdictions": {"type": "guidance", "category": "risk_assessment"},
            "07-risk-flags-identification": {"type": "guidance", "category": "risk_assessment"},
            "08-risk-matrix-scoring": {"type": "guidance", "category": "risk_assessment"},
            "09-investigation-and-sar-procedures": {"type": "procedure", "category": "investigation"}
        }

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

    def process_markdown_file(self, file_path: Path) -> Dict[str, Any]:
        """Convert a single markdown file to JSON document structure"""
        print(f"Processing: {file_path.name}")

        # Read file content
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return None

        # Extract filename without extension for categorization
        filename_stem = file_path.stem

        # Get document type and category
        doc_info = self.doc_type_mapping.get(filename_stem, {
            "type": "guidance",
            "category": "general"
        })

        # Extract title
        title = self.extract_title_from_content(content)

        # Extract sections
        sections = self.extract_sections(content)

        # Extract key terms
        key_terms = self.extract_key_terms(content)

        # Generate UUID
        doc_id = f"{int(time.time())}-{str(uuid.uuid4())}"

        # Create document structure
        document = {
            "id": doc_id,
            "title": title,
            "content": content,
            "document_type": doc_info["type"],
            "category": doc_info["category"],
            "filename": file_path.name,
            "sections": sections,
            "key_terms": key_terms,
            "word_count": len(content.split()),
            "source": "kyc_sop",
            "version": "1.0",
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "language": "en",
            "tags": [
                doc_info["type"],
                doc_info["category"],
                "kyc",
                "aml",
                "compliance"
            ],
            "metadata": {
                "file_path": str(file_path),
                "processing_date": datetime.utcnow().isoformat(),
                "section_count": len(sections),
                "character_count": len(content)
            }
        }

        return document

    def convert_all_files(self):
        """Convert all markdown files in the input directory"""
        if not self.input_dir.exists():
            print(f"Error: Input directory '{self.input_dir}' does not exist")
            return False

        print(f"🔄 Converting KYC SOPs from {self.input_dir} to JSON format...")

        # Find all markdown files
        md_files = list(self.input_dir.glob("*.md"))

        if not md_files:
            print(f"No markdown files found in {self.input_dir}")
            return False

        print(f"Found {len(md_files)} markdown files to process")

        # Process each file
        for md_file in sorted(md_files):
            document = self.process_markdown_file(md_file)
            if document:
                self.documents.append(document)
                print(f"  ✅ Converted: {document['title']}")
            else:
                print(f"  ❌ Failed: {md_file.name}")

        # Save to JSON file
        if self.documents:
            try:
                with open(self.output_file, 'w', encoding='utf-8') as f:
                    json.dump(self.documents, f, indent=2, ensure_ascii=False)

                print(f"\n📁 Successfully converted {len(self.documents)} documents to {self.output_file}")
                print(f"📊 Total word count: {sum(doc['word_count'] for doc in self.documents):,}")

                # Show document type breakdown
                type_counts = {}
                for doc in self.documents:
                    doc_type = doc['document_type']
                    type_counts[doc_type] = type_counts.get(doc_type, 0) + 1

                print("\n📋 Document Types:")
                for doc_type, count in type_counts.items():
                    print(f"  - {doc_type}: {count} documents")

                return True

            except Exception as e:
                print(f"Error saving JSON file: {e}")
                return False
        else:
            print("No documents were successfully processed")
            return False

    def preview_conversion(self, limit: int = 1):
        """Preview the conversion of first few files"""
        md_files = list(self.input_dir.glob("*.md"))[:limit]

        for md_file in md_files:
            print(f"\n{'='*60}")
            print(f"PREVIEW: {md_file.name}")
            print('='*60)

            document = self.process_markdown_file(md_file)
            if document:
                print(f"Title: {document['title']}")
                print(f"Type: {document['document_type']}")
                print(f"Category: {document['category']}")
                print(f"Word Count: {document['word_count']}")
                print(f"Sections: {len(document['sections'])}")
                print(f"Key Terms: {', '.join(document['key_terms'][:5])}...")
                print(f"First section: {document['sections'][0]['title'] if document['sections'] else 'None'}")

def main():
    parser = argparse.ArgumentParser(description='Convert KYC Markdown SOPs to JSON')
    parser.add_argument('--input-dir', default='kyc-docs',
                       help='Input directory containing markdown files (default: kyc-docs)')
    parser.add_argument('--output-file', default='kyc_knowledge_base.json',
                       help='Output JSON file (default: kyc_knowledge_base.json)')
    parser.add_argument('--preview', action='store_true',
                       help='Preview conversion without creating output file')

    args = parser.parse_args()

    converter = KYCMarkdownConverter(args.input_dir, args.output_file)

    if args.preview:
        print("🔍 Preview mode - showing conversion structure...")
        converter.preview_conversion(limit=2)
    else:
        success = converter.convert_all_files()
        if success:
            print(f"\n🎉 Conversion complete! Now you can load the data with:")
            print(f"python scripts/load_data_with_uuid.py --index kyc_knowledge_base --file {args.output_file} --neo4j --neo4j-label KYC_Document")
        else:
            print("\n❌ Conversion failed")
            return 1

    return 0

if __name__ == "__main__":
    exit(main())