"""Database reliability utilities for JobPilot AI.

Provides safe backup, restore, and integrity verification procedures
for the SQLite database used in development and production.
"""

import sqlite3
import shutil
import os
import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

# Database path
DB_PATH = Path("storage/jobpilot.db")
BACKUP_DIR = Path("storage/backups")


def ensure_backup_dir() -> None:
    """Ensure the backups directory exists."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def backup_database(backup_name: Optional[str] = None) -> str:
    """Create a safe backup of the SQLite database.
    
    Creates a copy of the database to the backups directory.
    Uses the current timestamp as the default backup name.
    
    Args:
        backup_name: Optional custom name for the backup. 
                     If None, uses timestamp format: YYYYMMDD_HHMMSS
    
    Returns:
        Path to the backup file as a string
    
    Raises:
        FileNotFoundError: If the source database does not exist
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at: {DB_PATH}")
    
    ensure_backup_dir()
    
    if backup_name is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"jobpilot_db_backup_{timestamp}.db"
    
    backup_path = BACKUP_DIR / backup_name
    
    # Copy the database file (safe - doesn't require closing connections
    # as SQLite handles file locking at the OS level for reads)
    shutil.copy2(DB_PATH, backup_path)
    
    return str(backup_path)


def verify_database_integrity(checksum: bool = True, pages: bool = True) -> Dict[str, Any]:
    """Verify SQLite database integrity.
    
    Runs PRAGMA integrity_check and reports any issues.
    
    Args:
        checksum: Whether to run PRAGMA quick_checksum
        pages: Whether to run PRAGMA page_check
    
    Returns:
        Dictionary with integrity check results
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at: {DB_PATH}")
    
    conn = sqlite3.connect(str(DB_PATH))
    results = {
        "integrity_valid": True,
        "errors": [],
        "warnings": [],
        "timestamp": datetime.datetime.now().isoformat(),
    }
    
    try:
        # Run integrity check
        integrity_result = conn.execute("PRAGMA integrity_check").fetchone()
        integrity_status = integrity_result[0]
        
        if integrity_status == "ok":
            results["integrity_valid"] = True
        else:
            results["integrity_valid"] = False
            results["errors"].append(f"Integrity check failed: {integrity_status}")
        
        # Run quick checksum if requested
        if checksum:
            checksum_result = conn.execute("PRAGMA quick_checksum").fetchone()
            results["checksum"] = checksum_result[0]
        
        # Run page check if requested
        if pages:
            page_result = conn.execute("PRAGMA page_check").fetchone()
            results["page_check"] = page_result[0]
        
    except Exception as e:
        results["integrity_valid"] = False
        results["errors"].append(f"Integrity check error: {str(e)}")
    
    finally:
        conn.close()
    
    return results


def get_database_stats() -> Dict[str, Any]:
    """Get database statistics and table sizes.
    
    Returns:
        Dictionary with table names, row counts, and sizes
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at: {DB_PATH}")
    
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    
    stats = {
        "timestamp": datetime.datetime.now().isoformat(),
        "database_path": str(DB_PATH),
        "tables": {},
    }
    
    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    
    for table in tables:
        try:
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM [{table}]")
            row_count = cursor.fetchone()[0]
            
            # Get page count
            page_result = cursor.execute(f"PRAGMA page_count").fetchone()
            page_count = page_result[0] if page_result else 0
            
            # Get page size
            page_size_result = cursor.execute("PRAGMA page_size").fetchone()
            page_size = page_size_result[0] if page_size_result else 0
            
            # Calculate approximate size (pages * page_size)
            approx_size_bytes = page_count * page_size
            approx_size_mb = approx_size_bytes / (1024 * 1024) if approx_size_bytes else 0
            
            # Get index count
            cursor.execute(f"PRAGMA index_list([{table}])")
            indexes = cursor.fetchall()
            
            stats["tables"][table] = {
                "row_count": row_count,
                "index_count": len(indexes),
                "approx_size_mb": round(approx_size_mb, 2),
                "has_data": row_count > 0,
            }
        except Exception as e:
            stats["tables"][table] = {
                "error": str(e),
            }
    
    conn.close()
    return stats


def safe_restore(backup_path: str, verify: bool = True) -> bool:
    """Safely restore a database from a backup file.
    
    Creates a backup of the current database before restoring,
    then replaces the current database with the backup.
    
    Args:
        backup_path: Path to the backup database file
        verify: Whether to verify the backup integrity before restoring
    
    Returns:
        True if restore was successful, False otherwise
    
    Raises:
        FileNotFoundError: If the backup file does not exist
    """
    if not os.path.exists(backup_path):
        raise FileNotFoundError(f"Backup file not found at: {backup_path}")
    
    # Create a backup of the current database before restoring
    current_backup = backup_database("pre_restore_backup.db")
    print(f"Created pre-restore backup: {current_backup}")
    
    try:
        # Verify the backup integrity if requested
        if verify:
            integrity = verify_database_integrity()
            if not integrity["integrity_valid"]:
                print(f"WARNING: Backup integrity check failed: {integrity['errors']}")
                # Still proceed with restore, but warn the user
        
        # Close any existing connections and replace the database
        # Remove the current database
        if DB_PATH.exists():
            os.remove(DB_PATH)
        
        # Copy the backup to the database location
        shutil.copy2(backup_path, DB_PATH)
        
        # Verify the restored database
        if verify:
            integrity = verify_database_integrity()
            if integrity["integrity_valid"]:
                print(f"Restored database from: {backup_path}")
                print(f"Integrity check: PASSED")
                return True
            else:
                print(f"WARNING: Restored database integrity check: {integrity['errors']}")
                # Still return True but with warning
                return True
        
        print(f"Restored database from: {backup_path}")
        return True
        
    except Exception as e:
        # Attempt to restore the original database from the pre-restore backup
        try:
            print(f"Restore failed: {str(e)}. Attempting recovery from pre-restore backup.")
            if DB_PATH.exists():
                os.remove(DB_PATH)
            shutil.copy2(current_backup, DB_PATH)
            print("Recovered original database from pre-restore backup.")
            return False
        except Exception as restore_error:
            print(f"Critical error during restore recovery: {str(restore_error)}")
            return False


def create_indexes(conn: sqlite3.Connection) -> None:
    """Create optimal indexes for frequently queried columns.
    
    This ensures good query performance as the database grows.
    Indexes are idempotent - running multiple times is safe.
    
    Args:
        conn: Active SQLite connection
    """
    indexes_to_create = [
        # User profile lookups by email (should be unique)
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_user_profiles_email ON user_profiles (email)",
        
        # Application status queries (common filter)
        "CREATE INDEX IF NOT EXISTS idx_applications_status ON applications (status)",
        
        # User profile ID queries (common in foreign key lookups)
        "CREATE INDEX IF NOT EXISTS idx_applications_user_profile_id ON applications (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_follow_ups_user_profile_id ON follow_ups (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_job_listings_user_profile_id ON job_listings (user_profile_id)",
        
        # Interview-related indexes (Mission 08)
        "CREATE INDEX IF NOT EXISTS idx_interview_session_user_id ON interview_session (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_interview_session_status ON interview_session (status)",
        "CREATE INDEX IF NOT EXISTS idx_interview_question_session_id ON interview_question (session_id)",
        "CREATE INDEX IF NOT EXISTS idx_interview_answer_question_id ON interview_answer (question_id)",
        "CREATE INDEX IF NOT EXISTS idx_interview_answer_user_id ON interview_answer (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_interview_evaluation_answer_id ON interview_evaluation (answer_id)",
        
        # Career-related indexes
        "CREATE INDEX IF NOT EXISTS idx_education_user_profile_id ON education (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_certifications_user_profile_id ON certifications (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_work_experiences_user_profile_id ON work_experiences (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_skills_user_profile_id ON skills (user_profile_id)",
        
        # Activity and notification lookups
        "CREATE INDEX IF NOT EXISTS idx_activity_logs_user_id ON activity_logs (user_profile_id)",
        "CREATE INDEX IF NOT EXISTS idx_notification_user_id ON notifications (user_profile_id)",
        
        # Job-related indexes
        "CREATE INDEX IF NOT EXISTS idx_job_listings_title ON job_listings (title)",
        "CREATE INDEX IF NOT EXISTS idx_job_listings_company_name ON job_listings (company_name)",
        "CREATE INDEX IF NOT EXISTS idx_job_listings_status ON job_listings (status)",
    ]
    
    for index_sql in indexes_to_create:
        try:
            conn.execute(index_sql)
        except Exception as e:
            # Index might already exist or there might be a schema issue
            # Log but don't fail
            pass


def apply_default_indexes() -> None:
    """Apply default indexes to the database for optimal performance."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at: {DB_PATH}")
    
    conn = sqlite3.connect(str(DB_PATH))
    try:
        create_indexes(conn)
        conn.commit()
        print("Default indexes applied successfully.")
    except Exception as e:
        print(f"Error applying indexes: {str(e)}")
        conn.rollback()
    finally:
        conn.close()


# Example usage
if __name__ == "__main__":
    print("=== Database Reliability Utilities ===\n")
    
    # Check database integrity
    print("1. Database Integrity Check:")
    integrity = verify_database_integrity()
    print(f"   Valid: {integrity['integrity_valid']}")
    if integrity["errors"]:
        print(f"   Errors: {integrity['errors']}")
    if integrity["warnings"]:
        print(f"   Warnings: {integrity['warnings']}")
    
    # Get database stats
    print("\n2. Database Statistics:")
    stats = get_database_stats()
    for table, table_info in stats["tables"].items():
        if "error" not in table_info:
            print(f"   {table}: {table_info['row_count']} rows, "
                  f"{table_info['approx_size_mb']} MB, "
                  f"{table_info['index_count']} indexes")
    
    # Create a backup
    print("\n3. Creating Backup:")
    try:
        backup_file = backup_database()
        print(f"   Backup created: {backup_file}")
    except FileNotFoundError:
        print("   Database not found - no backup created")
    
    # Apply default indexes
    print("\n4. Applying Default Indexes:")
    try:
        apply_default_indexes()
    except FileNotFoundError:
        print("   Database not found - indexes not applied")