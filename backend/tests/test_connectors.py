#!/usr/bin/env python3
"""Unit tests for Job Discovery Connectors"""

import sys
import os
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.getcwd())

from backend.app.services.connectors import (
    BaseConnector, ConnectorRegistry, AdzunaConnector
)
from backend.app.schemas.connector_schemas import (
    JobListingNormalized, JobSourceConfigRead
)


class TestConnectorRegistry(unittest.TestCase):
    """Test the connector registry functionality"""
    
    def setUp(self):
        """Clear instances before each test"""
        ConnectorRegistry.clear_instances()
    
    def test_register_connector(self):
        """Test registering a connector"""
        class MockConnector(BaseConnector):
            async def fetch_jobs(self, query=None, limit=100, offset=0):
                return []
            async def is_healthy(self):
                return True
        
        ConnectorRegistry.register('mock', MockConnector)
        self.assertIn('mock', ConnectorRegistry.list_connectors())
    
    def test_get_connector_instance(self):
        """Test getting a connector instance"""
        class MockConnector(BaseConnector):
            async def fetch_jobs(self, query=None, limit=100, offset=0):
                return []
            async def is_healthy(self):
                return True
        
        ConnectorRegistry.register('mock', MockConnector)
        instance = ConnectorRegistry.get_connector('mock')
        self.assertIsInstance(instance, MockConnector)
    
    def test_unregister_connector(self):
        """Test unregistering a connector"""
        class MockConnector(BaseConnector):
            async def fetch_jobs(self, query=None, limit=100, offset=0):
                return []
            async def is_healthy(self):
                return True
        
        ConnectorRegistry.register('test_unreg', MockConnector)
        self.assertIn('test_unreg', ConnectorRegistry.list_connectors())
        
        result = ConnectorRegistry.unregister('test_unreg')
        self.assertTrue(result)
        self.assertNotIn('test_unreg', ConnectorRegistry.list_connectors())


class TestBaseConnector(unittest.TestCase):
    """Test the BaseConnector abstract class"""
    
    def test_base_connector_cannot_be_instantiated(self):
        """BaseConnector is abstract and cannot be instantiated directly"""
        with self.assertRaises(TypeError):
            BaseConnector()
    
    def test_base_connector_with_config(self):
        """Test BaseConnector attributes from config"""
        config = JobSourceConfigRead(
            id='test-id',
            name='Test Source',
            source_type='test',
            base_url='https://example.com',
            is_enabled=True,
            rate_limit=30
        )
        
        class TestConnector(BaseConnector):
            async def fetch_jobs(self, query=None, limit=100, offset=0):
                return []
            async def is_healthy(self):
                return True
        
        connector = TestConnector(config)
        self.assertEqual(connector.name, 'Test Source')
        self.assertEqual(connector.rate_limit, 30)
        self.assertTrue(connector.is_enabled)
    
    def test_calculate_content_hash(self):
        """Test content hash calculation for deduplication"""
        class TestConnector(BaseConnector):
            async def fetch_jobs(self, query=None, limit=100, offset=0):
                return []
            async def is_healthy(self):
                return True
        
        connector = TestConnector()
        
        job = JobListingNormalized(
            source_name='test',
            title='Software Engineer',
            company_name='Test Corp',
            location='Remote',
            description='Job description',
            url='http://test.com/job'
        )
        
        hash1 = connector.calculate_content_hash(job)
        hash2 = connector.calculate_content_hash(job)
        self.assertEqual(hash1, hash2)  # Same content = same hash
        
        # Different job should have different hash
        job2 = job.model_copy(update={'title': 'Different Engineer'})
        hash3 = connector.calculate_content_hash(job2)
        self.assertNotEqual(hash1, hash3)


class TestJobListingNormalized(unittest.TestCase):
    """Test the normalized job listing schema"""
    
    def test_create_normalized_job(self):
        """Test creating a normalized job listing"""
        job = JobListingNormalized(
            source_name='test_source',
            external_id='ext-123',
            title='Software Engineer',
            company_name='Test Corp',
            location='Bangalore, India',
            country='IN',
            is_remote=True,
            description='Full stack developer needed',
            url='https://example.com/job/123'
        )
        
        self.assertEqual(job.title, 'Software Engineer')
        self.assertEqual(job.country, 'IN')
        self.assertTrue(job.is_remote)
    
    def test_to_dict_method(self):
        """Test conversion to dictionary"""
        job = JobListingNormalized(
            source_name='test',
            title='Engineer',
            company_name='Corp',
            description='Desc',
            url='http://test.com'
        )
        
        job_dict = job.to_dict()
        self.assertIsInstance(job_dict, dict)
        self.assertEqual(job_dict['title'], 'Engineer')


class TestAdzunaConnector(unittest.TestCase):
    """Test the Adzuna connector"""
    
    def test_adzuna_connector_init(self):
        """Test AdzunaConnector initialization"""
        connector = AdzunaConnector()
        self.assertEqual(connector.name, 'AdzunaConnector')
        self.assertEqual(connector.DEFAULT_COUNTRY, 'in')
    
    def test_adzuna_connector_with_config(self):
        """Test AdzunaConnector with configuration"""
        config = JobSourceConfigRead(
            id='test-id',
            name='Adzuna India',
            source_type='api',
            base_url='https://api.adzuna.in/v1',
            is_enabled=True,
            api_key='test-key',
            app_id='test-app-id',
            rate_limit=30
        )
        
        connector = AdzunaConnector(config)
        self.assertEqual(connector.app_id, 'test-app-id')
        self.assertEqual(connector.app_key, 'test-key')
        self.assertEqual(connector.country, 'in')  # Extracts 'in' from 'adzuna.in'
    
    def test_adzuna_requires_credentials(self):
        """Test that Adzuna requires API credentials"""
        connector = AdzunaConnector()
        
        async def test_fetch():
            try:
                await connector.fetch_jobs()
                return False  # Should have raised
            except ValueError as e:
                return 'app_id and app_key' in str(e)
        
        import asyncio
        self.assertTrue(asyncio.run(test_fetch()))


if __name__ == '__main__':
    unittest.main(verbosity=2)