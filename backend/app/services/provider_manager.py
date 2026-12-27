"""Provider Management Service - manages job discovery providers"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from ..database import Base
from ..models.models import JobSource
from ..models.job_alert_models import ProviderSyncLog
from ..services.connectors import ConnectorRegistry
from ..schemas.job_alert_schemas import ProviderSyncLogRead


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProviderManager:
    """
    Manages job discovery providers.
    
    Handles:
    - Provider status and health checks
    - Configuration management
    - Sync scheduling
    - Rate limiting
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_provider_config(self, provider_name: str, user_profile_id: Optional[str] = None) -> Optional[JobSource]:
        """Get provider configuration"""
        query = self.db.query(JobSource).filter(JobSource.name == provider_name)
        if user_profile_id:
            query = query.filter(JobSource.user_profile_id == user_profile_id)
        return query.first()
    
    def get_all_providers(self, user_profile_id: Optional[str] = None, enabled_only: bool = True) -> List[JobSource]:
        """Get all available providers"""
        query = self.db.query(JobSource)
        if user_profile_id:
            query = query.filter(JobSource.user_profile_id == user_profile_id)
        if enabled_only:
            query = query.filter(JobSource.is_enabled == True)
        return query.order_by(JobSource.name).all()
    
    def list_available_connectors(self) -> List[str]:
        """List all available connector names from registry"""
        return ConnectorRegistry.list_connectors()
    
    def check_provider_health(self, provider_name: str) -> Dict[str, Any]:
        """Check if a provider is healthy"""
        connector = ConnectorRegistry.get_connector(provider_name)
        if not connector:
            return {
                "healthy": False,
                "error": f"Connector '{provider_name}' not found",
                "last_checked": utc_now().isoformat()
            }
        
        try:
            import asyncio
            try:
                asyncio.get_running_loop()
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    is_healthy = executor.submit(asyncio.run, connector.is_healthy()).result(timeout=30)
            except RuntimeError:
                is_healthy = asyncio.run(connector.is_healthy())
            
            return {
                "healthy": is_healthy,
                "error": None if is_healthy else "Health check failed",
                "last_checked": utc_now().isoformat()
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "last_checked": utc_now().isoformat()
            }
    
    def start_sync(
        self,
        provider_name: str,
        user_profile_id: Optional[str] = None,
        sync_type: str = "manual",
        query: Optional[Dict] = None
    ) -> ProviderSyncLog:
        """Start a synchronization with a provider"""
        # Create sync log entry
        sync_log = ProviderSyncLog(
            id=generate_uuid(),
            provider_name=provider_name,
            user_profile_id=user_profile_id,
            sync_type=sync_type,
            started_at=utc_now(),
            status="in_progress",
            jobs_fetched=0,
            jobs_added=0,
            jobs_skipped=0,
            errors_count=0,
            errors=[]
        )
        
        self.db.add(sync_log)
        self.db.commit()
        
        return sync_log
    
    def update_sync_result(
        self,
        sync_log_id: str,
        jobs_fetched: int,
        jobs_added: int,
        jobs_updated: int = 0,
        jobs_skipped: int = 0,
        errors: Optional[List[str]] = None
    ) -> ProviderSyncLog:
        """Update sync log with results"""
        sync_log = self.db.query(ProviderSyncLog).filter(ProviderSyncLog.id == sync_log_id).first()
        if not sync_log:
            raise ValueError(f"Sync log {sync_log_id} not found")
        
        sync_log.jobs_fetched = jobs_fetched
        sync_log.jobs_added = jobs_added
        sync_log.jobs_updated = jobs_updated
        sync_log.jobs_skipped = jobs_skipped
        sync_log.completed_at = utc_now()
        sync_log.duration_seconds = int((sync_log.completed_at - sync_log.started_at).total_seconds())
        
        if errors:
            sync_log.errors_count = len(errors)
            sync_log.errors = errors
        
        sync_log.status = "completed" if jobs_fetched > 0 or jobs_added > 0 else "failed"
        
        self.db.commit()
        self.db.refresh(sync_log)
        return sync_log
    
    def get_provider_stats(self, provider_name: str) -> Dict[str, Any]:
        """Get statistics for a provider"""
        provider = self.db.query(JobSource).filter(JobSource.name == provider_name).first()
        if not provider:
            return {"error": "Provider not found"}
        
        # Get recent sync logs
        recent_syncs = self.db.query(ProviderSyncLog).filter(
            ProviderSyncLog.provider_name == provider_name
        ).order_by(ProviderSyncLog.started_at.desc()).limit(10).all()
        
        total_jobs = sum(s.jobs_added for s in recent_syncs)
        total_errors = sum(s.errors_count for s in recent_syncs)
        last_sync = recent_syncs[0] if recent_syncs else None
        
        return {
            "provider": provider_name,
            "is_enabled": provider.is_enabled,
            "last_scraped_at": provider.last_scraped_at.isoformat() if provider.last_scraped_at else None,
            "total_jobs_ingested": total_jobs,
            "total_errors": total_errors,
            "last_sync_status": last_sync.status if last_sync else None,
            "last_sync_at": last_sync.started_at if last_sync else None,
            "total_syncs": len(recent_syncs),
        }


def get_provider_manager(db: Session) -> ProviderManager:
    """Dependency function to get ProviderManager instance"""
    return ProviderManager(db)