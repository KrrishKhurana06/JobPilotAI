# JobPilot AI — Live Job Discovery Implementation

## Overview
Implementing Remotive connector for live job discovery from https://remotive.com/api.

## Implementation Plan

### Phase 1: Inspected Existing Architecture ✓
- `BaseConnector` - abstract base class with fetch_jobs(), is_healthy(), normalize_job()
- `ConnectorRegistry` - registry for connector management
- `AdzunaConnector` - reference implementation
- `JobDiscoveryService` - orchestrates discovery, persistence, deduplication
- `JobListing` model - 17 existing fields + 13 discovery extensions
- `/api/v1/jobs` GET/POST - search/discover endpoints
- React Jobs page - placeholder awaiting API integration

### Phase 2-6: Implementation

Creating files:
- `backend/app/services/connectors/remotive_connector.py` - Remotive API client
- `backend/tests/test_remotive_connector.py` - unit tests with mocked responses