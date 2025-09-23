#!/usr/bin/env python3
"""
PDF Form Extractor Adapter
Adapted from jack-hunt-backend for saas-agents customer form extraction
Uses existing intelligence service with LangChain structured output
"""

import os
import json
import base64
import io
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

# Try to import PDF dependencies, fallback gracefully
try:
    import fitz  # PyMuPDF
    from PIL import Image
    PDF_DEPENDENCIES_AVAILABLE = True
except ImportError:
    PDF_DEPENDENCIES_AVAILABLE = False

logger = logging.getLogger(__name__)


class BasicCustomerExtraction(BaseModel):
    """Unified customer information extraction from PDF forms - handles both individual and corporate customers"""

    # Individual customer fields
    first_name: str = Field(
        description="Individual's first name from the form, empty string if not found or if this is a corporate form"
    )
    last_name: str = Field(
        description="Individual's last name from the form, empty string if not found or if this is a corporate form"
    )

    # Corporate customer fields
    company_name: str = Field(
        description="Company or business name from the form, empty string if not found or if this is an individual form"
    )
    contact_person: str = Field(
        description="Primary contact person full name (for corporate) or full name (for individual), empty string if not found"
    )

    # Common fields for both types
    email: str = Field(
        description="Email address from the form, empty string if not found"
    )
    phone: str = Field(
        description="Phone number (business, personal, or primary), empty string if not found"
    )
    address: str = Field(
        description="Full mailing or business address (street, city, state, zip), empty string if not found"
    )

    # Additional context
    customer_type_hint: str = Field(
        description="Based on the document content, is this likely 'individual', 'corporate', or 'unknown' - make your best guess"
    )


class CustomerFormFieldMapper:
    """Maps extracted PDF data to customer registration form fields"""

    @staticmethod
    def map_to_customer_form(extraction: BasicCustomerExtraction, customer_type: str = None) -> Dict[str, Any]:
        """
        Map PDF extraction results to customer registration form fields

        Args:
            extraction: BasicCustomerExtraction result from PDF
            customer_type: 'individual' or 'corporate' form type (if None, uses customer_type_hint from extraction)

        Returns:
            Dictionary of customer form fields
        """
        mapped_data = {}

        # Use AI-detected customer type if not explicitly provided
        if customer_type is None:
            customer_type = extraction.customer_type_hint.lower() if extraction.customer_type_hint else "corporate"
            if customer_type not in ["individual", "corporate"]:
                customer_type = "corporate"  # Default fallback

        # Map based on customer type
        if customer_type == "corporate":
            # Corporate customer mapping
            if extraction.company_name:
                mapped_data["company_name"] = extraction.company_name

            # If no company name but we have individual names, this might be a sole proprietorship
            elif extraction.first_name and extraction.last_name:
                mapped_data["company_name"] = f"{extraction.first_name} {extraction.last_name}"
            elif extraction.contact_person:
                mapped_data["company_name"] = extraction.contact_person

        else:
            # Individual customer mapping
            if extraction.first_name:
                mapped_data["first_name"] = extraction.first_name
            if extraction.last_name:
                mapped_data["last_name"] = extraction.last_name

            # If no individual names but we have contact_person, try to parse it
            if not extraction.first_name and not extraction.last_name and extraction.contact_person:
                name_parts = extraction.contact_person.strip().split()
                if len(name_parts) >= 2:
                    mapped_data["first_name"] = name_parts[0]
                    mapped_data["last_name"] = " ".join(name_parts[1:])
                elif len(name_parts) == 1:
                    mapped_data["first_name"] = name_parts[0]

        # Common mappings for both types
        if extraction.email:
            mapped_data["email"] = extraction.email

        if extraction.phone:
            mapped_data["phone"] = extraction.phone

        # Parse address into components if possible
        if extraction.address:
            address_lines = extraction.address.split('\n')
            if len(address_lines) >= 1:
                mapped_data["address_line1"] = address_lines[0].strip()

            # Try to extract city, state, zip from last line
            if len(address_lines) >= 2:
                last_line = address_lines[-1].strip()
                # Simple pattern for "City, ST ZIP"
                parts = last_line.split(',')
                if len(parts) >= 2:
                    mapped_data["city"] = parts[0].strip()
                    state_zip = parts[1].strip().split()
                    if len(state_zip) >= 1:
                        mapped_data["country"] = "GBR"  # Default for now
                        if len(state_zip) >= 2:
                            mapped_data["postal_code"] = state_zip[-1]

        # Store detected customer type for reference
        mapped_data["detected_customer_type"] = customer_type

        logger.info(f"📋 Mapped {len(mapped_data)} fields from PDF extraction (detected type: {customer_type})")
        return mapped_data


class PDFFormExtractor:
    """
    PDF Form Extractor adapted for saas-agents
    Uses LangChain structured output for reliable field extraction
    """

    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")

        # Initialize LangChain Anthropic client
        self.llm = ChatAnthropic(
            anthropic_api_key=self.api_key,
            model="claude-sonnet-4-20250514",
            max_tokens=4000,
            temperature=0,
        )

        # Create structured output LLM
        self.structured_llm = self.llm.with_structured_output(BasicCustomerExtraction)

        self.field_mapper = CustomerFormFieldMapper()

    def _check_pdf_dependencies(self):
        """Check if PDF processing dependencies are available"""
        if not PDF_DEPENDENCIES_AVAILABLE:
            raise ImportError(
                "PDF processing dependencies not available. "
                "Please install: pip install PyMuPDF pillow"
            )

    async def extract_from_pdf_path(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract customer data from PDF file path

        Args:
            pdf_path: Path to PDF file

        Returns:
            Dictionary with extracted data and form field mappings
        """
        self._check_pdf_dependencies()

        logger.info(f"📄 Extracting customer data from PDF: {pdf_path}")

        try:
            # Process the PDF into base64 images for Claude Vision
            doc = fitz.open(pdf_path)

            logger.info(f"📄 PDF Properties: {len(doc)} pages")

            # Process each page into base64 images
            image_content = []
            for i, page in enumerate(doc):
                logger.debug(f"Processing page {i + 1}")

                # Calculate zoom for good resolution
                target_size = 1092
                zoom = target_size / min(page.rect.width, page.rect.height)
                mat = fitz.Matrix(zoom, zoom)

                # Render with RGB
                pix = page.get_pixmap(matrix=mat)

                # Convert to PIL Image
                img_data = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

                # Save to base64
                img_buffer = io.BytesIO()
                img_data.save(img_buffer, format="PNG", optimize=False)
                img_buffer.seek(0)
                base64_image = base64.b64encode(img_buffer.getvalue()).decode("utf-8")

                # Add image to content
                image_content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{base64_image}"},
                })

            # Close the PDF
            doc.close()

            # Create system prompt for customer form extraction
            system_prompt = """You are analyzing a customer application form or business document.
Extract customer information that can be used for both individual and corporate customer registration.

IMPORTANT INSTRUCTIONS:
1. INDIVIDUAL CUSTOMERS: Look for first name, last name, personal email, personal phone, home address
2. CORPORATE CUSTOMERS: Look for company name, contact person, business email, business phone, business address
3. CUSTOMER TYPE DETECTION: Based on the document content, determine if this is likely an 'individual', 'corporate', or 'unknown' customer type
4. Return empty strings for any fields you cannot find or are unsure about
5. For addresses, combine all address components into a single readable string
6. Focus on extracting clear, accurate information only
7. Do not make up or guess information that is not clearly visible in the document

FIELD MAPPING STRATEGY:
- If it's clearly a business form: populate company_name and contact_person, leave first_name/last_name empty
- If it's clearly an individual form: populate first_name and last_name, leave company_name empty
- If unclear: populate the fields you can identify and let customer_type_hint indicate your best guess
- contact_person can be the same as first_name + last_name for individual forms

Extract the information carefully and return structured data."""

            # Use structured output with LangChain
            result = await self.structured_llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=image_content),
            ])

            logger.info("✅ Successfully extracted data with Claude structured output")
            logger.info(f"📊 Extracted: type_hint={result.customer_type_hint}, "
                       f"company={bool(result.company_name)}, individual={bool(result.first_name)}, "
                       f"contact={bool(result.contact_person)}, email={bool(result.email)}, "
                       f"phone={bool(result.phone)}, address={bool(result.address)}")

            return {
                "success": True,
                "extraction": result.model_dump(),
                "raw_extraction": result
            }

        except Exception as e:
            logger.error(f"❌ Error extracting PDF data: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "extraction": None
            }

    async def extract_from_pdf_bytes(self, pdf_bytes: bytes, filename: str = "uploaded.pdf") -> Dict[str, Any]:
        """
        Extract customer data from PDF bytes (for file uploads)

        Args:
            pdf_bytes: PDF file content as bytes
            filename: Original filename for logging

        Returns:
            Dictionary with extracted data and form field mappings
        """
        import tempfile

        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_file.write(pdf_bytes)
            temp_path = temp_file.name

        try:
            logger.info(f"📄 Processing uploaded PDF: {filename}")
            result = await self.extract_from_pdf_path(temp_path)
            return result
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_path)
            except Exception as e:
                logger.warning(f"⚠️ Could not delete temp file {temp_path}: {e}")

    def map_to_customer_form(
        self,
        extraction_result: Dict[str, Any],
        customer_type: str = "corporate"
    ) -> Dict[str, Any]:
        """
        Map extraction results to customer registration form fields

        Args:
            extraction_result: Result from extract_from_pdf_* methods
            customer_type: 'individual' or 'corporate'

        Returns:
            Dictionary of customer form fields ready for frontend
        """
        if not extraction_result.get("success") or not extraction_result.get("extraction"):
            return {}

        extraction = BasicCustomerExtraction(**extraction_result["extraction"])
        mapped_fields = self.field_mapper.map_to_customer_form(extraction, customer_type)

        logger.info(f"📋 Field mapping complete: {len(mapped_fields)} fields mapped")
        return mapped_fields

    async def extract_and_map(
        self,
        pdf_path_or_bytes,
        customer_type: str = "corporate",
        filename: str = None
    ) -> Dict[str, Any]:
        """
        Complete workflow: extract from PDF and map to customer form fields

        Args:
            pdf_path_or_bytes: PDF file path or bytes content
            customer_type: 'individual' or 'corporate'
            filename: Original filename if using bytes

        Returns:
            Dictionary with extraction results and mapped form fields
        """
        # Extract data
        if isinstance(pdf_path_or_bytes, bytes):
            extraction_result = await self.extract_from_pdf_bytes(
                pdf_path_or_bytes,
                filename or "uploaded.pdf"
            )
        else:
            extraction_result = await self.extract_from_pdf_path(pdf_path_or_bytes)

        # Map to form fields
        if extraction_result.get("success"):
            mapped_fields = self.map_to_customer_form(extraction_result, customer_type)
            extraction_result["mapped_fields"] = mapped_fields
            extraction_result["mapping_success"] = len(mapped_fields) > 0
        else:
            extraction_result["mapped_fields"] = {}
            extraction_result["mapping_success"] = False

        return extraction_result


# Convenience functions for easy integration
async def extract_customer_data_from_pdf(
    pdf_path_or_bytes,
    customer_type: str = "corporate",
    filename: str = None
) -> Dict[str, Any]:
    """
    Convenience function to extract and map customer data from PDF

    Args:
        pdf_path_or_bytes: PDF file path or bytes content
        customer_type: 'individual' or 'corporate'
        filename: Original filename if using bytes

    Returns:
        Dictionary with extraction and mapping results
    """
    extractor = PDFFormExtractor()
    return await extractor.extract_and_map(pdf_path_or_bytes, customer_type, filename)


def check_pdf_support() -> Dict[str, bool]:
    """
    Check if PDF processing is supported in current environment

    Returns:
        Dictionary with support status
    """
    return {
        "pdf_dependencies_available": PDF_DEPENDENCIES_AVAILABLE,
        "anthropic_key_available": bool(os.getenv("ANTHROPIC_API_KEY")),
        "supported": PDF_DEPENDENCIES_AVAILABLE and bool(os.getenv("ANTHROPIC_API_KEY"))
    }


# Example usage
if __name__ == "__main__":
    async def test_extraction():
        """Test the PDF extraction functionality"""
        support_status = check_pdf_support()
        print("📋 PDF Support Status:", support_status)

        if not support_status["supported"]:
            print("❌ PDF extraction not supported in current environment")
            return

        # Test with a sample PDF
        extractor = PDFFormExtractor()

        # Example path - replace with actual PDF
        pdf_path = "sample_form.pdf"
        if os.path.exists(pdf_path):
            result = await extractor.extract_and_map(pdf_path, "corporate")
            print("📄 Extraction Result:", json.dumps(result, indent=2))
        else:
            print("ℹ️ No test PDF found at sample_form.pdf")

    # Run test
    asyncio.run(test_extraction())