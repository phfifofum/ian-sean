"""
Unit test for update_company_contact_verification method
Tests UUID handling and database update functionality
"""

import pytest
import asyncio
import uuid
from unittest.mock import AsyncMock, MagicMock
from contextlib import asynccontextmanager
from src.services.kyc.kyc_database_service import KYCDatabaseService


class TestUpdateCompanyContactVerification:
    """Test the update_company_contact_verification method"""

    @pytest.fixture
    def mock_db_service(self):
        """Create a mock KYC database service"""
        service = KYCDatabaseService(
            postgres_dsn="postgresql://test:test@localhost:5432/test",
            elasticsearch_url="http://localhost:9200",
            neo4j_uri="bolt://localhost:7687",
            neo4j_user="neo4j",
            neo4j_password="test"
        )

        # Create proper async context manager mock
        @asynccontextmanager
        async def mock_connection():
            mock_conn = AsyncMock()
            yield mock_conn

        service.get_postgres_connection = mock_connection
        return service

    @pytest.fixture
    def sample_verification_results(self):
        """Sample verification results data"""
        return {
            'identity_verified': True,
            'address_verified': True,
            'sanctions_check_status': 'cleared',
            'watchlist_check_status': 'cleared',
            'adverse_media_check_status': 'cleared',
            'verification_status': 'approved',
            'individual_risk_level': 'low',
            'is_pep': False,
            'edd_required': False
        }

    @pytest.mark.asyncio
    async def test_update_with_string_uuid(self, mock_db_service, sample_verification_results):
        """Test updating with contact_id as string UUID"""

        # Setup mock connection and cursor
        mock_conn = AsyncMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = {'count': 1}
        mock_db_service.get_postgres_connection.return_value.__aenter__.return_value = mock_conn

        # Test with string UUID
        contact_id_str = "123e4567-e89b-12d3-a456-426614174000"

        result = await mock_db_service.update_company_contact_verification(
            contact_id_str,
            sample_verification_results
        )

        # Verify the result
        assert result is True

        # Verify execute was called with proper UUID conversion
        mock_cursor.execute.assert_called_once()
        call_args = mock_cursor.execute.call_args[0]

        # Check that the UUID was properly converted
        assert uuid.UUID(contact_id_str) in call_args[1]  # Should be in the parameters list

    @pytest.mark.asyncio
    async def test_update_with_uuid_object(self, mock_db_service, sample_verification_results):
        """Test updating with contact_id as UUID object"""

        # Setup mock connection and cursor
        mock_conn = AsyncMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = {'count': 1}
        mock_db_service.get_postgres_connection.return_value.__aenter__.return_value = mock_conn

        # Test with UUID object
        contact_id_uuid = uuid.UUID("123e4567-e89b-12d3-a456-426614174000")

        result = await mock_db_service.update_company_contact_verification(
            contact_id_uuid,
            sample_verification_results
        )

        # Verify the result
        assert result is True

        # Verify execute was called with UUID object
        mock_cursor.execute.assert_called_once()
        call_args = mock_cursor.execute.call_args[0]

        # Check that the UUID object was passed correctly
        assert contact_id_uuid in call_args[1]  # Should be in the parameters list

    @pytest.mark.asyncio
    async def test_update_nonexistent_contact(self, mock_db_service, sample_verification_results):
        """Test updating a non-existent contact"""

        # Setup mock connection and cursor - return 0 rows affected
        mock_conn = AsyncMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = {'count': 0}  # No rows updated
        mock_db_service.get_postgres_connection.return_value.__aenter__.return_value = mock_conn

        contact_id = "123e4567-e89b-12d3-a456-426614174000"

        result = await mock_db_service.update_company_contact_verification(
            contact_id,
            sample_verification_results
        )

        # Should return False for non-existent contact
        assert result is False

    @pytest.mark.asyncio
    async def test_sql_query_structure(self, mock_db_service, sample_verification_results):
        """Test that the SQL query is properly structured"""

        # Setup mock connection and cursor
        mock_conn = AsyncMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = {'count': 1}
        mock_db_service.get_postgres_connection.return_value.__aenter__.return_value = mock_conn

        contact_id = "123e4567-e89b-12d3-a456-426614174000"

        await mock_db_service.update_company_contact_verification(
            contact_id,
            sample_verification_results
        )

        # Verify execute was called
        mock_cursor.execute.assert_called_once()
        call_args = mock_cursor.execute.call_args[0]

        # Check SQL structure
        sql_query = call_args[0]
        assert "UPDATE company_contacts SET" in sql_query
        assert "WHERE id = " in sql_query
        assert "identity_verified = " in sql_query
        assert "verification_status = " in sql_query
        assert "individual_risk_level = " in sql_query

    @pytest.mark.asyncio
    async def test_all_verification_fields_updated(self, mock_db_service):
        """Test that all verification result fields are properly updated"""

        # Setup mock connection and cursor
        mock_conn = AsyncMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_cursor.fetchone.return_value = {'count': 1}
        mock_db_service.get_postgres_connection.return_value.__aenter__.return_value = mock_conn

        # Comprehensive verification results
        verification_results = {
            'identity_verified': True,
            'address_verified': False,
            'sanctions_check_status': 'flagged',
            'watchlist_check_status': 'cleared',
            'adverse_media_check_status': 'review_required',
            'verification_status': 'requires_review',
            'individual_risk_level': 'high',
            'is_pep': True,
            'edd_required': True
        }

        contact_id = "123e4567-e89b-12d3-a456-426614174000"

        result = await mock_db_service.update_company_contact_verification(
            contact_id,
            verification_results
        )

        assert result is True

        # Verify all fields are in the SQL query
        mock_cursor.execute.assert_called_once()
        call_args = mock_cursor.execute.call_args[0]
        sql_query = call_args[0]

        # Check that all verification fields are present
        expected_fields = [
            'identity_verified', 'address_verified', 'sanctions_check_status',
            'watchlist_check_status', 'adverse_media_check_status',
            'verification_status', 'individual_risk_level', 'is_pep', 'edd_required'
        ]

        for field in expected_fields:
            assert field in sql_query

    @pytest.mark.asyncio
    async def test_database_error_handling(self, mock_db_service, sample_verification_results):
        """Test that database errors are properly handled"""

        # Setup mock to raise an exception
        mock_conn = AsyncMock()
        mock_db_service.get_postgres_connection.return_value.__aenter__.return_value = mock_conn
        mock_conn.cursor.side_effect = Exception("Database connection failed")

        contact_id = "123e4567-e89b-12d3-a456-426614174000"

        # Should raise the exception (no fallback behavior)
        with pytest.raises(Exception, match="Database connection failed"):
            await mock_db_service.update_company_contact_verification(
                contact_id,
                sample_verification_results
            )


if __name__ == "__main__":
    # Run the tests
    pytest.main([__file__, "-v"])