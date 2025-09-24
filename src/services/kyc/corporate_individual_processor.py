"""
Corporate Individual Processor
============================

Handles individual KYC verification for directors, shareholders, and UBOs within corporate structures.
Parses corporate structure data and runs individual KYC checks for each person.
"""

import logging
import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class PersonRole(str, Enum):
    """Roles that individuals can have within a corporate structure - matches company_contacts.contact_type"""
    DIRECTOR = "director"
    SHAREHOLDER = "shareholder"
    UBO = "ubo"
    OPERATIONAL_CONTACT = "operational_contact"  # Updated to match new schema


@dataclass
class CorporateIndividual:
    """Represents an individual person within a corporate structure"""
    name: str
    role: PersonRole
    position: Optional[str] = None
    nationality: Optional[str] = None
    ownership_percentage: Optional[float] = None
    additional_info: Optional[str] = None

    # KYC Results
    identity_verified: bool = False
    pep_screened: bool = False
    pep_status: bool = False
    sanctions_screened: bool = False
    sanctions_match: bool = False
    adverse_media_screened: bool = False
    adverse_media_found: bool = False
    kyc_status: str = "pending"  # pending, approved, rejected, requires_edd
    verification_notes: str = ""

    # Individual EDD Status
    edd_required: bool = False
    edd_completed: bool = False
    edd_status: str = "not_required"  # not_required, required, in_progress, completed
    risk_level: str = "LOW"  # LOW, MEDIUM, HIGH
    individual_risk_factors: List[str] = None

    def __post_init__(self):
        if self.individual_risk_factors is None:
            self.individual_risk_factors = []


class CorporateIndividualProcessor:
    """Processes individual KYC checks for people within corporate structures"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def parse_directors_list(self, directors_text: str) -> List[CorporateIndividual]:
        """
        Parse directors list text into individual CorporateIndividual objects

        Expected formats:
        - "Ian - CEO - UK"
        - "John Smith - Director - USA\nJane Doe - Secretary - Canada"
        - "Ian (CEO, UK nationality)"
        """
        if not directors_text or directors_text.strip() == "":
            return []

        individuals = []
        lines = directors_text.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            person = self._parse_director_line(line)
            if person:
                individuals.append(person)

        self.logger.info(f"Parsed {len(individuals)} directors from text")
        return individuals

    def parse_shareholders_list(self, shareholders_text: str) -> List[CorporateIndividual]:
        """
        Parse shareholders list text into individual CorporateIndividual objects

        Expected formats:
        - "Juliana (50%, UAE)\nIan (50%, UK)"
        - "John Smith - 25% - USA\nCompany Ltd - 75% - UK"
        - "Juliana - 50% - UAE"
        """
        if not shareholders_text or shareholders_text.strip() == "":
            return []

        individuals = []
        lines = shareholders_text.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            person = self._parse_shareholder_line(line)
            if person:
                individuals.append(person)

        self.logger.info(f"Parsed {len(individuals)} shareholders from text")
        return individuals

    def _parse_director_line(self, line: str) -> Optional[CorporateIndividual]:
        """Parse a single director line into a CorporateIndividual object"""

        # Format: "Ian - CEO - UK" or "Ian (CEO, UK nationality)"
        line = line.strip()

        # Try pattern: "Name - Position - Nationality"
        dash_pattern = r'^([^-]+?)\s*-\s*([^-]+?)\s*-\s*(.+)$'
        match = re.match(dash_pattern, line)
        if match:
            name = match.group(1).strip()
            position = match.group(2).strip()
            nationality = match.group(3).strip()

            return CorporateIndividual(
                name=name,
                role=PersonRole.DIRECTOR,
                position=position,
                nationality=nationality
            )

        # Try pattern: "Name (Position, Nationality)"
        paren_pattern = r'^([^(]+?)\s*\(([^,]+),\s*(.+?)\)$'
        match = re.match(paren_pattern, line)
        if match:
            name = match.group(1).strip()
            position = match.group(2).strip()
            nationality = match.group(3).strip().replace(' nationality', '')

            return CorporateIndividual(
                name=name,
                role=PersonRole.DIRECTOR,
                position=position,
                nationality=nationality
            )

        # Fallback: just name
        if line:
            return CorporateIndividual(
                name=line,
                role=PersonRole.DIRECTOR
            )

        return None

    def _parse_shareholder_line(self, line: str) -> Optional[CorporateIndividual]:
        """Parse a single shareholder line into a CorporateIndividual object"""

        line = line.strip()

        # Format: "Juliana (50%, UAE)" or "Juliana - 50% - UAE"

        # Try pattern: "Name (Percentage%, Nationality)"
        paren_pattern = r'^([^(]+?)\s*\(([^,]+?%),\s*(.+?)\)$'
        match = re.match(paren_pattern, line)
        if match:
            name = match.group(1).strip()
            percentage_str = match.group(2).strip().replace('%', '')
            nationality = match.group(3).strip()

            try:
                ownership_percentage = float(percentage_str)
            except ValueError:
                ownership_percentage = None

            return CorporateIndividual(
                name=name,
                role=PersonRole.SHAREHOLDER,
                nationality=nationality,
                ownership_percentage=ownership_percentage
            )

        # Try pattern: "Name - Percentage% - Nationality"
        dash_pattern = r'^([^-]+?)\s*-\s*([^-]+?%)\s*-\s*(.+)$'
        match = re.match(dash_pattern, line)
        if match:
            name = match.group(1).strip()
            percentage_str = match.group(2).strip().replace('%', '')
            nationality = match.group(3).strip()

            try:
                ownership_percentage = float(percentage_str)
            except ValueError:
                ownership_percentage = None

            return CorporateIndividual(
                name=name,
                role=PersonRole.SHAREHOLDER,
                nationality=nationality,
                ownership_percentage=ownership_percentage
            )

        # Fallback: just name
        if line:
            return CorporateIndividual(
                name=line,
                role=PersonRole.SHAREHOLDER
            )

        return None

    async def verify_individual(self, person: CorporateIndividual) -> CorporateIndividual:
        """
        Run individual KYC verification for a person within corporate structure

        This includes:
        - Identity verification
        - PEP screening
        - Sanctions screening
        - Adverse media screening
        - Individual risk assessment
        - EDD requirement determination
        """
        self.logger.info(f"🔍 Starting individual verification for {person.name} ({person.role})")

        verification_notes = []

        # Identity Verification (simulated)
        person.identity_verified = True
        verification_notes.append(f"Identity verified for {person.name}")

        # PEP Screening (simulated - basic logic)
        person.pep_screened = True
        # Simple PEP check - flag common political titles
        pep_indicators = ['minister', 'president', 'governor', 'ambassador', 'senator', 'mp', 'councillor']
        person.pep_status = any(indicator in person.position.lower() if person.position else False for indicator in pep_indicators)

        if person.pep_status:
            verification_notes.append(f"⚠️ PEP status identified for {person.name}")
            person.individual_risk_factors.append("Politically Exposed Person (PEP)")
        else:
            verification_notes.append(f"✅ No PEP status for {person.name}")

        # Sanctions Screening (simulated)
        person.sanctions_screened = True
        # Simulate sanctions check - would integrate with actual sanctions API
        person.sanctions_match = False  # Default to no match for demo
        verification_notes.append(f"✅ No sanctions matches for {person.name}")

        # Adverse Media Screening (simulated)
        person.adverse_media_screened = True
        person.adverse_media_found = False  # Default to no adverse media for demo
        verification_notes.append(f"✅ No adverse media found for {person.name}")

        # High-Risk Nationality Check (simulated)
        high_risk_countries = ['AF', 'IR', 'KP', 'SY']  # Sample high-risk countries
        if person.nationality and any(person.nationality.upper().startswith(country) for country in high_risk_countries):
            person.individual_risk_factors.append(f"High-risk nationality: {person.nationality}")
            verification_notes.append(f"⚠️ High-risk nationality identified for {person.name}")

        # Individual Risk Assessment
        person.risk_level, person.edd_required = self._assess_individual_risk(person)

        # Set EDD Status
        if person.edd_required:
            person.edd_status = "required"
            person.kyc_status = "requires_edd"
            verification_notes.append(f"⚠️ Enhanced Due Diligence required for {person.name}")
        elif person.pep_status or person.sanctions_match or person.adverse_media_found:
            person.kyc_status = "requires_review"
            verification_notes.append(f"⚠️ {person.name} requires manual review")
        else:
            person.kyc_status = "approved"
            person.edd_status = "not_required"
            verification_notes.append(f"✅ {person.name} KYC approved")

        person.verification_notes = " | ".join(verification_notes)

        self.logger.info(f"✅ Individual verification complete for {person.name}: {person.kyc_status} (Risk: {person.risk_level}, EDD: {person.edd_required})")
        return person

    def _assess_individual_risk(self, person: CorporateIndividual) -> tuple[str, bool]:
        """
        Assess individual risk level and determine if EDD is required

        Returns: (risk_level, edd_required)
        """
        risk_factors_count = len(person.individual_risk_factors)

        # Risk assessment logic
        if person.pep_status or person.sanctions_match:
            return "HIGH", True
        elif risk_factors_count >= 2 or person.adverse_media_found:
            return "MEDIUM", False  # Medium risk doesn't automatically trigger EDD
        elif risk_factors_count >= 1:
            return "MEDIUM", False
        else:
            return "LOW", False

    async def process_corporate_individuals(self, customer_data: Dict[str, Any]) -> Dict[str, List[CorporateIndividual]]:
        """
        Process all individuals within a corporate structure

        Returns:
            Dictionary with keys: 'directors', 'shareholders', 'primary_contact'
        """
        results = {
            'directors': [],
            'shareholders': [],
            'primary_contact': []
        }

        # Process Directors
        if customer_data.get('directors_list'):
            directors = self.parse_directors_list(customer_data['directors_list'])
            for director in directors:
                verified_director = await self.verify_individual(director)
                results['directors'].append(verified_director)

        # Process Shareholders
        if customer_data.get('shareholders_list'):
            shareholders = self.parse_shareholders_list(customer_data['shareholders_list'])
            for shareholder in shareholders:
                verified_shareholder = await self.verify_individual(shareholder)
                results['shareholders'].append(verified_shareholder)

        # Process Primary Contact (if different from directors)
        if customer_data.get('primary_contact_name'):
            primary_contact = CorporateIndividual(
                name=customer_data.get('primary_contact_name'),
                role=PersonRole.PRIMARY_CONTACT,
                position=customer_data.get('primary_contact_position'),
                nationality=customer_data.get('primary_contact_nationality')
            )

            # Check if primary contact is already in directors list
            is_already_director = any(
                director.name.lower() == primary_contact.name.lower()
                for director in results['directors']
            )

            if not is_already_director:
                verified_contact = await self.verify_individual(primary_contact)
                results['primary_contact'].append(verified_contact)
            else:
                self.logger.info(f"Primary contact {primary_contact.name} already processed as director")

        total_individuals = sum(len(individuals) for individuals in results.values())
        self.logger.info(f"📊 Processed {total_individuals} individuals across corporate structure")

        return results

    def generate_individual_verification_summary(self, individuals_results: Dict[str, List[CorporateIndividual]]) -> Dict[str, Any]:
        """Generate summary of individual verification results for UI display"""

        summary = {
            'total_individuals_processed': 0,
            'directors_count': len(individuals_results.get('directors', [])),
            'shareholders_count': len(individuals_results.get('shareholders', [])),
            'primary_contacts_count': len(individuals_results.get('primary_contact', [])),
            'approved_count': 0,
            'requires_review_count': 0,
            'pep_identified_count': 0,
            'sanctions_matches_count': 0,
            'individual_results': individuals_results
        }

        # Count totals across all categories
        for category, individuals in individuals_results.items():
            for person in individuals:
                summary['total_individuals_processed'] += 1

                if person.kyc_status == 'approved':
                    summary['approved_count'] += 1
                elif person.kyc_status == 'requires_review':
                    summary['requires_review_count'] += 1

                if person.pep_status:
                    summary['pep_identified_count'] += 1

                if person.sanctions_match:
                    summary['sanctions_matches_count'] += 1

        return summary


# Example usage and testing
if __name__ == "__main__":
    import asyncio

    async def test_corporate_processing():
        """Test the corporate individual processing"""

        # Sample data like from Bullion Agents PDF
        sample_customer_data = {
            'company_name': 'Bullion Agents',
            'directors_list': 'Ian - CEO - UK',
            'shareholders_list': 'Juliana (50%, UAE)\nIan (50%, UK)',
            'primary_contact_name': 'Ian',
            'primary_contact_position': 'CEO',
            'primary_contact_nationality': 'UK'
        }

        processor = CorporateIndividualProcessor()

        # Process all individuals
        results = await processor.process_corporate_individuals(sample_customer_data)

        print("=== CORPORATE INDIVIDUAL PROCESSING RESULTS ===")

        for category, individuals in results.items():
            if individuals:
                print(f"\n{category.upper()}:")
                for person in individuals:
                    print(f"  • {person.name}")
                    print(f"    Role: {person.role}")
                    print(f"    Position: {person.position}")
                    print(f"    Nationality: {person.nationality}")
                    if person.ownership_percentage:
                        print(f"    Ownership: {person.ownership_percentage}%")
                    print(f"    KYC Status: {person.kyc_status}")
                    print(f"    PEP Status: {person.pep_status}")
                    print(f"    Notes: {person.verification_notes}")
                    print()

        # Generate summary
        summary = processor.generate_individual_verification_summary(results)
        print("=== SUMMARY ===")
        print(f"Total Individuals Processed: {summary['total_individuals_processed']}")
        print(f"Directors: {summary['directors_count']}")
        print(f"Shareholders: {summary['shareholders_count']}")
        print(f"Approved: {summary['approved_count']}")
        print(f"Requires Review: {summary['requires_review_count']}")
        print(f"PEPs Identified: {summary['pep_identified_count']}")

    # Run test
    asyncio.run(test_corporate_processing())