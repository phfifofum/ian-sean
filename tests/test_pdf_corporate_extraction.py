#!/usr/bin/env python3
"""
Test PDF extraction for Corporate KYC form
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
async def test_corporate_pdf_extraction():
    """Test extraction of Corporate KYC form"""

    pdf_path = "Information Request - Companies - Bullion Agents.pdf"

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

    # Verify this is detected as corporate
    assert result["customer_type_hint"] == "corporate", f"Expected 'corporate', got '{result['customer_type_hint']}'"

    # Verify Corporate fields are extracted
    assert result["company_name"] != "", f"Company name should not be empty, got '{result['company_name']}'"
    assert result["company_name"] == "Bullion Agents", f"Expected 'Bullion Agents', got '{result['company_name']}'"
    assert result["incorporation_date"] == "28 Jun 2024", f"Expected '28 Jun 2024', got '{result['incorporation_date']}'"
    assert result["jurisdiction_of_incorporation"] == "GBR", f"Expected 'GBR', got '{result['jurisdiction_of_incorporation']}'"
    assert result["nature_of_business"] == "Software and Consultancy", f"Expected 'Software and Consultancy', got '{result['nature_of_business']}'"

    # Verify new corporate structure fields
    print(f"📋 Entity Type: {result.get('entity_type', 'NOT_FOUND')}")
    print(f"📋 Primary Contact: {result.get('primary_contact_name', 'NOT_FOUND')}")
    print(f"📋 Primary Contact Position: {result.get('primary_contact_position', 'NOT_FOUND')}")
    print(f"📋 Primary Contact Nationality: {result.get('primary_contact_nationality', 'NOT_FOUND')}")
    print(f"📋 Directors List: {result.get('directors_list', 'NOT_FOUND')}")
    print(f"📋 Shareholders List: {result.get('shareholders_list', 'NOT_FOUND')}")
    print(f"📋 Has KYC Procedures: {result.get('has_kyc_procedures', 'NOT_FOUND')}")
    print(f"📋 Has AML Procedures: {result.get('has_aml_procedures', 'NOT_FOUND')}")
    print(f"📋 Other Countries: {result.get('other_countries_business_transacted', 'NOT_FOUND')}")

    # Test expected values based on the Bullion Agents PDF
    assert result["entity_type"] == "Limited Company", f"Expected 'Limited Company', got '{result['entity_type']}'"
    assert result["primary_contact_name"] == "Ian", f"Expected 'Ian', got '{result['primary_contact_name']}'"
    assert result["primary_contact_position"] == "CEO", f"Expected 'CEO', got '{result['primary_contact_position']}'"
    assert result["primary_contact_nationality"] == "UK", f"Expected 'UK', got '{result['primary_contact_nationality']}'"
    assert result["other_countries_business_transacted"] == "N/A", f"Expected 'N/A', got '{result['other_countries_business_transacted']}'"

    # Test boolean compliance fields
    assert result["has_kyc_procedures"] == False, f"Expected False for KYC procedures, got '{result['has_kyc_procedures']}'"
    assert result["has_aml_procedures"] == True, f"Expected True for AML procedures, got '{result['has_aml_procedures']}'"

    # Test directors and shareholders lists (should contain structured information)
    assert result["directors_list"] != "", f"Directors list should not be empty, got '{result['directors_list']}'"
    assert result["shareholders_list"] != "", f"Shareholders list should not be empty, got '{result['shareholders_list']}'"
    assert "Ian" in result["directors_list"], f"Directors list should contain 'Ian', got '{result['directors_list']}'"
    assert "Juliana" in result["shareholders_list"], f"Shareholders list should contain 'Juliana', got '{result['shareholders_list']}'"

    # Verify Individual-only fields are empty (since this is a corporate form)
    assert result["first_name"] == "", f"Individual field should be empty, got '{result['first_name']}'"
    assert result["last_name"] == "", f"Individual field should be empty, got '{result['last_name']}'"

    # Verify address fields are populated (shared fields used for business address)
    assert result["address_line1"] == "Fleet House, New Road", f"Expected 'Fleet House, New Road', got '{result['address_line1']}'"
    assert result["city"] == "Lancaster", f"Expected 'Lancaster', got '{result['city']}'"
    assert result["postal_code"] == "LA1 1EZ", f"Expected 'LA1 1EZ', got '{result['postal_code']}'"
    assert result["country"] == "GBR", f"Expected 'GBR', got '{result['country']}'"

    print("✅ Corporate PDF extraction test passed!")
    print(f"📋 Detected company: {result['company_name']}")


@pytest.mark.asyncio
async def test_corporate_field_mapping():
    """Test mapping of extracted Corporate data to UI form fields"""

    pdf_path = "Information Request - Companies - Bullion Agents.pdf"

    if not os.path.exists(pdf_path):
        pytest.skip(f"PDF file not found: {pdf_path}")

    # Extract data
    extractor = PDFFormExtractor()
    result_dict = await extractor.extract_from_pdf_path(pdf_path)
    extraction = result_dict['raw_extraction']  # Use the BasicCustomerExtraction object

    # Map to form fields
    mapped_fields = CustomerFormFieldMapper.map_to_customer_form(extraction, customer_type="corporate")

    print(f"📋 Mapped fields: {mapped_fields}")

    # Verify basic mapping worked
    assert "detected_customer_type" in mapped_fields, "Should have detected customer type"
    assert mapped_fields["detected_customer_type"] == "corporate", f"Expected 'corporate', got '{mapped_fields.get('detected_customer_type')}'"

    # Verify corporate fields are mapped
    assert "company_name" in mapped_fields, "Company name should be mapped"
    assert mapped_fields["company_name"] == "Bullion Agents", f"Expected 'Bullion Agents', got '{mapped_fields.get('company_name')}'"

    # Verify new corporate structure fields are mapped
    assert "nature_of_business" in mapped_fields, "Nature of business should be mapped"
    assert mapped_fields["nature_of_business"] == "Software and Consultancy", f"Expected 'Software and Consultancy', got '{mapped_fields.get('nature_of_business')}'"

    assert "entity_type" in mapped_fields, "Entity type should be mapped"
    assert mapped_fields["entity_type"] == "Limited Company", f"Expected 'Limited Company', got '{mapped_fields.get('entity_type')}'"

    assert "primary_contact_name" in mapped_fields, "Primary contact name should be mapped"
    assert mapped_fields["primary_contact_name"] == "Ian", f"Expected 'Ian', got '{mapped_fields.get('primary_contact_name')}'"

    assert "primary_contact_position" in mapped_fields, "Primary contact position should be mapped"
    assert mapped_fields["primary_contact_position"] == "CEO", f"Expected 'CEO', got '{mapped_fields.get('primary_contact_position')}'"

    assert "directors_list" in mapped_fields, "Directors list should be mapped"
    assert "shareholders_list" in mapped_fields, "Shareholders list should be mapped"

    assert "has_aml_procedures" in mapped_fields, "AML procedures flag should be mapped"
    assert mapped_fields["has_aml_procedures"] == True, f"Expected True for AML procedures, got '{mapped_fields.get('has_aml_procedures')}'"

    # Verify address fields are mapped (shared fields used for business address)
    assert "address_line1" in mapped_fields, "Business address should be mapped"
    assert mapped_fields["address_line1"] == "Fleet House, New Road", f"Expected 'Fleet House, New Road', got '{mapped_fields.get('address_line1')}'"
    assert "city" in mapped_fields, "City should be mapped"
    assert mapped_fields["city"] == "Lancaster", f"Expected 'Lancaster', got '{mapped_fields.get('city')}'"
    assert "postal_code" in mapped_fields, "Postal code should be mapped"
    assert mapped_fields["postal_code"] == "LA1 1EZ", f"Expected 'LA1 1EZ', got '{mapped_fields.get('postal_code')}'"
    assert "country" in mapped_fields, "Country should be mapped"
    assert mapped_fields["country"] == "GBR", f"Expected 'GBR', got '{mapped_fields.get('country')}'"

    # Verify individual fields are not mapped for corporate form (empty fields should not be included)
    assert "first_name" not in mapped_fields, "Individual first_name should not be mapped for corporate"
    assert "last_name" not in mapped_fields, "Individual last_name should not be mapped for corporate"

    print("✅ Corporate field mapping test passed!")


@pytest.mark.asyncio
async def test_corporate_vs_individual_detection():
    """Test that the system correctly distinguishes between corporate and individual forms"""

    corporate_pdf = "Information Request - Companies - Bullion Agents.pdf"
    individual_pdf = "Information Request - Individual - Ian.pdf"

    if not os.path.exists(corporate_pdf):
        pytest.skip(f"Corporate PDF file not found: {corporate_pdf}")
    if not os.path.exists(individual_pdf):
        pytest.skip(f"Individual PDF file not found: {individual_pdf}")

    extractor = PDFFormExtractor()

    # Test corporate form detection
    corporate_result = await extractor.extract_from_pdf_path(corporate_pdf)
    corporate_extraction = corporate_result['extraction']

    # Test individual form detection
    individual_result = await extractor.extract_from_pdf_path(individual_pdf)
    individual_extraction = individual_result['extraction']

    # Verify correct detection
    assert corporate_extraction["customer_type_hint"] == "corporate", f"Corporate form should be detected as 'corporate', got '{corporate_extraction['customer_type_hint']}'"
    assert individual_extraction["customer_type_hint"] == "individual", f"Individual form should be detected as 'individual', got '{individual_extraction['customer_type_hint']}'"

    # Verify field population patterns
    # Corporate should have company info, not individual info
    assert corporate_extraction["company_name"] != "", "Corporate form should have company name"
    assert corporate_extraction["first_name"] == "", "Corporate form should not have first name"
    assert corporate_extraction["last_name"] == "", "Corporate form should not have last name"

    # Individual should have personal info, not company info
    assert individual_extraction["first_name"] != "", "Individual form should have first name"
    assert individual_extraction["last_name"] != "", "Individual form should have last name"
    assert individual_extraction["company_name"] == "", "Individual form should not have company name"

    # Both should have address information (shared fields)
    assert corporate_extraction["address_line1"] != "", "Corporate form should have business address"
    assert individual_extraction["address_line1"] != "", "Individual form should have residential address"

    print("✅ Corporate vs Individual detection test passed!")
    print(f"📋 Corporate detected: {corporate_extraction['company_name']}")
    print(f"📋 Individual detected: {individual_extraction['first_name']} {individual_extraction['last_name']}")


@pytest.mark.asyncio
async def test_complete_corporate_workflow():
    """Test the complete workflow: extract and map corporate data"""

    pdf_path = "Information Request - Companies - Bullion Agents.pdf"

    if not os.path.exists(pdf_path):
        pytest.skip(f"PDF file not found: {pdf_path}")

    # Test complete workflow
    extractor = PDFFormExtractor()
    result = await extractor.extract_and_map(pdf_path, customer_type="corporate")

    # Verify extraction succeeded
    assert result["success"] == True, f"Extraction should succeed, got error: {result.get('error')}"
    assert "extraction" in result, "Should have extraction data"
    assert "mapped_fields" in result, "Should have mapped fields"
    assert "mapping_success" in result, "Should have mapping success status"

    extraction = result["extraction"]
    mapped_fields = result["mapped_fields"]

    # Verify corporate detection
    assert extraction["customer_type_hint"] == "corporate", "Should be detected as corporate"
    assert mapped_fields["detected_customer_type"] == "corporate", "Mapped fields should show corporate type"

    # Verify basic corporate data is present
    assert extraction["company_name"] != "", "Should have company name"

    print("✅ Complete corporate workflow test passed!")
    print(f"📋 Company: {extraction['company_name']}")
    print(f"📋 Mapped {len(mapped_fields)} fields")


if __name__ == "__main__":
    # Run tests directly
    asyncio.run(test_corporate_pdf_extraction())
    asyncio.run(test_corporate_field_mapping())
    asyncio.run(test_corporate_vs_individual_detection())
    asyncio.run(test_complete_corporate_workflow())