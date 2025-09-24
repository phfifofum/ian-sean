"""
Company Contacts Service
=======================

Manages company_contacts table operations during KYC processing for corporate customers.
Handles creation, verification updates, and risk assessment of company contacts.
"""

import logging
import uuid
import re
from typing import Dict, List, Any, Optional
from datetime import datetime

from services.kyc.kyc_database_service import KYCDatabaseService

logger = logging.getLogger(__name__)


class CompanyContactsService:
    """Service for managing company contacts during KYC processing"""

    def __init__(self, kyc_db_service: KYCDatabaseService):
        self.kyc_db = kyc_db_service

    async def process_corporate_kyc_contacts(
        self,
        customer_id: str,
        customer_data: Dict[str, Any],
        verification_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process KYC for all contacts in a corporate customer structure.
        Creates company_contacts records and performs individual verification.
        """
        logger.info(f"Processing corporate KYC contacts for customer {customer_id}")

        if customer_data.get('customer_type') != 'corporate':
            logger.error(f"Cannot process corporate contacts for {customer_data.get('customer_type')} customer")
            return {"error": "Not a corporate customer"}

        # Extract individuals from various corporate structure fields
        extracted_contacts = await self._extract_contacts_from_customer_data(customer_data)
        logger.info(f"🔍 Extracted {len(extracted_contacts)} contacts from customer data:")
        for i, contact in enumerate(extracted_contacts):
            logger.info(f"   Contact {i+1}: {contact.get('first_name', '')} {contact.get('last_name', '')} ({contact.get('contact_type', 'unknown')})")

        # Create company_contacts records
        created_contacts = []
        for contact_info in extracted_contacts:
            contact_id = await self.kyc_db.create_company_contact(customer_id, contact_info)
            if contact_id:
                created_contacts.append({
                    "contact_id": contact_id,
                    "contact_info": contact_info
                })

        # Perform individual KYC verification for each contact
        verification_results_by_contact = {}
        for contact_record in created_contacts:
            contact_id = contact_record["contact_id"]
            contact_info = contact_record["contact_info"]

            # Simulate individual KYC verification
            individual_verification = await self._verify_individual_contact(contact_info)

            # Update company_contacts table with verification results
            verification_success = await self.kyc_db.update_company_contact_verification(
                contact_id,
                individual_verification
            )

            if verification_success:
                verification_results_by_contact[contact_id] = {
                    "name": f"{contact_info['first_name']} {contact_info['last_name']}",
                    "contact_type": contact_info['contact_type'],
                    "verification_results": individual_verification
                }

        logger.info(f"Created {len(created_contacts)} company contacts, verified {len(verification_results_by_contact)}")

        return {
            "contacts_created": len(created_contacts),
            "contacts_verified": len(verification_results_by_contact),
            "verification_results": verification_results_by_contact,
            "corporate_risk_assessment": await self._assess_corporate_risk(verification_results_by_contact)
        }

    async def _extract_contacts_from_customer_data(self, customer_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract individual contacts from corporate customer data"""
        contacts = []

        # DEBUG: Log what customer data fields we're working with
        logger.info(f"🔧 EXTRACTION DEBUG: Available customer data keys: {list(customer_data.keys())}")
        logger.info(f"🔧 EXTRACTION DEBUG: primary_contact_name = '{customer_data.get('primary_contact_name')}'")
        logger.info(f"🔧 EXTRACTION DEBUG: directors_list = '{customer_data.get('directors_list')}'")
        logger.info(f"🔧 EXTRACTION DEBUG: shareholders_list = '{customer_data.get('shareholders_list')}'")

        # Extract primary contact
        if customer_data.get('primary_contact_name'):
            names = self._parse_name(customer_data['primary_contact_name'])
            contacts.append({
                'contact_type': 'operational_contact',
                'first_name': names['first_name'],
                'last_name': names['last_name'],
                'specific_role_title': customer_data.get('primary_contact_position', 'Primary Contact'),
                'nationality': customer_data.get('primary_contact_nationality'),
                'email': customer_data.get('primary_contact_email'),
                'phone': customer_data.get('primary_contact_phone')
            })

        # Extract directors from directors_list TEXT field (if still present)
        if customer_data.get('directors_list'):
            director_contacts = self._parse_directors_list(customer_data['directors_list'])
            contacts.extend(director_contacts)

        # Extract shareholders from shareholders_list TEXT field (if still present)
        if customer_data.get('shareholders_list'):
            shareholder_contacts = self._parse_shareholders_list(customer_data['shareholders_list'])
            contacts.extend(shareholder_contacts)

        # Extract from individual_verification_results if present (from existing processing)
        if customer_data.get('individual_verification_results'):
            structured_contacts = self._extract_from_verification_results(
                customer_data['individual_verification_results']
            )
            contacts.extend(structured_contacts)

        return contacts

    def _parse_name(self, full_name: str) -> Dict[str, str]:
        """Parse a full name into first and last name components"""
        if not full_name:
            return {'first_name': 'Unknown', 'last_name': 'Name'}

        parts = full_name.strip().split()
        if len(parts) == 1:
            return {'first_name': parts[0], 'last_name': ''}
        elif len(parts) >= 2:
            return {'first_name': parts[0], 'last_name': ' '.join(parts[1:])}
        else:
            return {'first_name': full_name, 'last_name': ''}

    def _parse_directors_list(self, directors_text: str) -> List[Dict[str, Any]]:
        """Parse the TEXT directors_list field into individual contact records"""
        directors = []

        if not directors_text:
            return directors

        # Simple parsing - split by common separators and extract names
        lines = directors_text.replace(';', '\n').replace(',', '\n').split('\n')

        for line in lines:
            line = line.strip()
            if line and len(line) > 2:
                # Extract name and potential role/nationality
                match = re.match(r'^([^,(]+)(?:,\s*([^,]+))?(?:,\s*([^,]+))?', line)
                if match:
                    name = match.group(1).strip()
                    role = match.group(2).strip() if match.group(2) else 'Director'
                    nationality = match.group(3).strip() if match.group(3) else None

                    names = self._parse_name(name)
                    directors.append({
                        'contact_type': 'director',
                        'first_name': names['first_name'],
                        'last_name': names['last_name'],
                        'specific_role_title': role,
                        'nationality': nationality
                    })

        return directors

    def _parse_shareholders_list(self, shareholders_text: str) -> List[Dict[str, Any]]:
        """Parse the TEXT shareholders_list field into individual contact records"""
        shareholders = []

        if not shareholders_text:
            return shareholders

        lines = shareholders_text.replace(';', '\n').replace(',', '\n').split('\n')

        for line in lines:
            line = line.strip()
            if line and len(line) > 2:
                logger.info(f"🔧 PARSING DEBUG: Processing line: '{line}'")
                # Try pattern: "Name - Percentage% - Nationality"
                dash_pattern = r'^([^-]+?)\s*-\s*([^-]+?%)\s*-\s*(.+)$'
                match = re.match(dash_pattern, line)
                if match:
                    name = match.group(1).strip()
                    percentage_str = match.group(2).strip().replace('%', '')
                    nationality = match.group(3).strip()

                    logger.info(f"🔧 PARSING SUCCESS: name='{name}', percentage='{percentage_str}', nationality='{nationality}'")

                    try:
                        ownership_percentage = float(percentage_str)
                    except ValueError:
                        ownership_percentage = None

                    names = self._parse_name(name)

                    shareholders.append({
                        'contact_type': 'shareholder',
                        'first_name': names['first_name'],
                        'last_name': names['last_name'],
                        'ownership_percentage': ownership_percentage,
                        'nationality': nationality
                    })
                    logger.info(f"🔧 PARSED SHAREHOLDER: {shareholders[-1]}")
                else:
                    # Fallback: Extract percentage and try to parse remaining
                    percentage_match = re.search(r'(\d+(?:\.\d+)?)%', line)
                    ownership_percentage = float(percentage_match.group(1)) if percentage_match else None

                    # Remove percentage from name
                    name_part = re.sub(r'\s*\(\d+(?:\.\d+)?%\s*\)', '', line)
                    name_part = re.sub(r'\s*\d+(?:\.\d+)?%', '', name_part).strip()

                    if name_part:
                        names = self._parse_name(name_part)

                        shareholders.append({
                            'contact_type': 'shareholder',
                            'first_name': names['first_name'],
                            'last_name': names['last_name'],
                            'ownership_percentage': ownership_percentage
                        })

        return shareholders

    def _extract_from_verification_results(self, verification_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract contacts from existing individual_verification_results structure"""
        contacts = []

        for category, individuals in verification_results.items():
            if not isinstance(individuals, list):
                continue

            # Map category to contact_type
            contact_type_mapping = {
                'directors': 'director',
                'shareholders': 'shareholder',
                'beneficial_owners': 'ubo',
                'operational_contacts': 'operational_contact'
            }

            contact_type = contact_type_mapping.get(category, 'operational_contact')

            for person in individuals:
                if isinstance(person, dict) and person.get('name'):
                    names = self._parse_name(person['name'])
                    contacts.append({
                        'contact_type': contact_type,
                        'first_name': names['first_name'],
                        'last_name': names['last_name'],
                        'specific_role_title': person.get('position') or person.get('role'),
                        'nationality': person.get('nationality'),
                        'ownership_percentage': person.get('ownership_percentage'),
                        'is_pep': person.get('pep_status', False),
                        'identity_verified': person.get('identity_verified', False)
                    })

        return contacts

    async def _verify_individual_contact(self, contact_info: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate individual KYC verification for a company contact"""

        # Simulate verification results based on contact type and available information
        contact_type = contact_info.get('contact_type')
        name = f"{contact_info.get('first_name', '')} {contact_info.get('last_name', '')}"

        # Simulate different verification outcomes
        verification_results = {
            'identity_verified': True,  # Assume successful identity verification
            'address_verified': True,   # Assume address verified
            'sanctions_check_status': 'cleared',
            'watchlist_check_status': 'cleared',
            'adverse_media_check_status': 'cleared',
            'verification_status': 'approved',
            'individual_risk_level': 'low'
        }

        # Simulate higher risk for certain roles
        if contact_type == 'ubo':
            # UBOs require enhanced screening
            verification_results['individual_risk_level'] = 'medium'
            if contact_info.get('ownership_percentage', 0) >= 50:
                verification_results['individual_risk_level'] = 'high'

        # Simulate PEP detection (rare case)
        if 'minister' in name.lower() or 'president' in name.lower():
            verification_results['is_pep'] = True
            verification_results['individual_risk_level'] = 'high'
        else:
            verification_results['is_pep'] = contact_info.get('is_pep', False)

        # Determine if EDD is required
        verification_results['edd_required'] = verification_results['individual_risk_level'] == 'high'

        logger.info(f"Verified individual contact: {name} ({contact_type}) - Risk: {verification_results['individual_risk_level']}")

        return verification_results

    async def _assess_corporate_risk(self, verification_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess overall corporate risk based on individual contact verifications"""

        total_contacts = len(verification_results)
        high_risk_contacts = 0
        pep_contacts = 0
        edd_required_contacts = 0

        for contact_id, contact_data in verification_results.items():
            verification = contact_data['verification_results']

            if verification.get('individual_risk_level') == 'high':
                high_risk_contacts += 1

            if verification.get('is_pep'):
                pep_contacts += 1

            if verification.get('edd_required'):
                edd_required_contacts += 1

        # Determine overall corporate risk
        corporate_risk_level = 'low'
        if high_risk_contacts > 0 or pep_contacts > 0:
            corporate_risk_level = 'high'
        elif edd_required_contacts > 0:
            corporate_risk_level = 'medium'

        risk_factors = []
        if high_risk_contacts > 0:
            risk_factors.append(f"{high_risk_contacts} high-risk individuals identified")
        if pep_contacts > 0:
            risk_factors.append(f"{pep_contacts} PEP(s) identified in corporate structure")
        if edd_required_contacts > 0:
            risk_factors.append(f"{edd_required_contacts} individual(s) require enhanced due diligence")

        return {
            'corporate_risk_level': corporate_risk_level,
            'total_individuals_processed': total_contacts,
            'high_risk_individuals': high_risk_contacts,
            'pep_individuals': pep_contacts,
            'edd_required_individuals': edd_required_contacts,
            'risk_factors': risk_factors,
            'recommendation': 'edd_required' if corporate_risk_level == 'high' else 'approve_with_monitoring' if corporate_risk_level == 'medium' else 'standard_approval'
        }

    async def get_corporate_contacts_summary(self, customer_id: str) -> Dict[str, Any]:
        """Get a summary of all company contacts for a corporate customer"""

        contacts = await self.kyc_db.get_company_contacts(customer_id)

        summary = {
            'total_contacts': len(contacts),
            'by_type': {},
            'verification_status': {},
            'risk_summary': {
                'high_risk': 0,
                'medium_risk': 0,
                'low_risk': 0,
                'peps_identified': 0,
                'edd_required': 0
            }
        }

        for contact in contacts:
            contact_type = contact['contact_type']
            verification_status = contact.get('verification_status', 'pending')
            risk_level = contact.get('individual_risk_level', 'unknown')

            # Count by type
            summary['by_type'][contact_type] = summary['by_type'].get(contact_type, 0) + 1

            # Count by verification status
            summary['verification_status'][verification_status] = summary['verification_status'].get(verification_status, 0) + 1

            # Count by risk level
            if risk_level in ['high', 'medium', 'low']:
                summary['risk_summary'][f'{risk_level}_risk'] += 1

            # Count special cases
            if contact.get('is_pep'):
                summary['risk_summary']['peps_identified'] += 1

            if contact.get('edd_required'):
                summary['risk_summary']['edd_required'] += 1

        return summary