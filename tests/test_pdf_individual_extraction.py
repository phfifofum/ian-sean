#!/usr/bin/env python3
"""
Test PDF extraction for Individual KYC form
"""

import pytest
import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.pdf_form_extractor import PDFFormExtractor, CustomerFormFieldMapper

@pytest.mark.asyncio
async def test_individual_pdf_extraction():
    """Test extraction of Individual KYC form"""

    pdf_path = "Information Request - Individual - Ian.pdf"

    # Check if PDF exists
    if not os.path.exists(pdf_path):
        pytest.skip(f"PDF file not found: {pdf_path}")

    # Initialize extractor
    extractor = PDFFormExtractor()

    # Extract data
    try:
        result_dict = await extractor.extract_from_pdf_path(pdf_path)
        print(f"📋 Full result: {result_dict}")

        if 'extraction' in result_dict:
            result = result_dict['extraction']
        else:
            result = result_dict.get('structured_output')

        print(f"📋 Extraction result type: {type(result)}")
        print(f"📋 Extraction result: {result}")

        if result is None:
            pytest.fail("Extraction returned None")

    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        import traceback
        traceback.print_exc()
        pytest.fail(f"PDF extraction failed: {e}")

    # Verify Individual fields are extracted with new schema
    assert result["first_name"] == "Sam", f"Expected 'Sam', got '{result['first_name']}'"
    assert result["last_name"] == "Taylor", f"Expected 'Taylor', got '{result['last_name']}'"
    assert result["address_line1"] == "1 Toad Road", f"Expected '1 Toad Road', got '{result['address_line1']}'"
    assert result["city"] == "London", f"Expected 'London', got '{result['city']}'"
    assert result["postal_code"] == "EC1 1HT", f"Expected 'EC1 1HT', got '{result['postal_code']}'"
    assert result["country"] == "GBR", f"Expected 'GBR', got '{result['country']}'"
    assert result["customer_type_hint"] == "individual", f"Expected 'individual', got '{result['customer_type_hint']}'"

    # Verify Corporate fields are empty for individual form
    assert result["company_name"] == "", f"Corporate field should be empty, got '{result['company_name']}'"
    assert result["incorporation_date"] == "", f"Corporate field should be empty, got '{result['incorporation_date']}'"
    assert result["jurisdiction_of_incorporation"] == "", f"Corporate field should be empty, got '{result['jurisdiction_of_incorporation']}'"

    print("✅ Individual PDF extraction test passed!")


@pytest.mark.asyncio
async def test_individual_field_mapping():
    """Test mapping of extracted Individual data to UI form fields"""

    pdf_path = "Information Request - Individual - Ian.pdf"

    if not os.path.exists(pdf_path):
        pytest.skip(f"PDF file not found: {pdf_path}")

    # Extract data
    extractor = PDFFormExtractor()
    result_dict = await extractor.extract_from_pdf_path(pdf_path)
    extraction = result_dict['raw_extraction']  # Use the BasicCustomerExtraction object

    # Map to form fields
    mapped_fields = CustomerFormFieldMapper.map_to_customer_form(extraction, customer_type="individual")

    # Verify mapped fields
    assert mapped_fields["first_name"] == "Sam", f"Expected 'Sam', got '{mapped_fields.get('first_name')}'"
    assert mapped_fields["last_name"] == "Taylor", f"Expected 'Taylor', got '{mapped_fields.get('last_name')}'"
    assert mapped_fields["address_line1"] == "1 Toad Road", f"Expected '1 Toad Road', got '{mapped_fields.get('address_line1')}'"
    assert mapped_fields["city"] == "London", f"Expected 'London', got '{mapped_fields.get('city')}'"
    assert mapped_fields["postal_code"] == "EC1 1HT", f"Expected 'EC1 1HT', got '{mapped_fields.get('postal_code')}'"
    assert mapped_fields["country"] == "GBR", f"Expected 'GBR', got '{mapped_fields.get('country')}'"
    assert mapped_fields["detected_customer_type"] == "individual", f"Expected 'individual', got '{mapped_fields.get('detected_customer_type')}'"

    # Verify corporate fields are not mapped
    assert "company_name" not in mapped_fields, "Corporate fields should not be mapped for individual"
    assert "incorporation_date" not in mapped_fields, "Corporate fields should not be mapped for individual"

    print("✅ Individual field mapping test passed!")
    print(f"📋 Mapped fields: {mapped_fields}")


if __name__ == "__main__":
    # Run tests directly
    asyncio.run(test_individual_pdf_extraction())
    asyncio.run(test_individual_field_mapping())