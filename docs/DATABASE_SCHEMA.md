# JobPilot AI Database Schema

This document outlines the initial database schema for JobPilot AI.

## Entities Summary

1.  **User Profile**: User information and master settings.
2.  **Job Preferences**: Search criteria and auto-apply thresholds.
3.  **Master Resume**: User's uploaded base resume.
4.  **Job Source**: Platforms where jobs are found.
5.  **Job Listing**: Raw job postings found by job connectors.
6.  **HR Contact**: HR professionals linked to specific job listings.
7.  **Application**: Application lifecycle and status.
8.  **Application Batch**: Grouping of applications for batch operations.
9.  **Generated Resume**: Tailored version of master resume.
10. **Cover Letter**: Tailored cover letter for an application.
11. **Email Message**: Email history linked to applications.
12. **Follow-up**: Scheduling for application follow-ups.
13. **Activity Log**: Audit trail of system events.

## Entity Relationship Diagram (Conceptual)

```mermaid
erDiagram
    UserProfile ||--|{ JobPreferences : has
    UserProfile ||--|{ MasterResume : has
    UserProfile ||--|{ Application : has

    MasterResume ||--|{ GeneratedResume : generates

    JobSource ||--|{ JobListing : provides

    JobListing ||--|{ Application : applied
    JobListing ||--|{ HRContact : contact

    Application ||--|{ ApplicationBatch : batch
    Application ||--|{ GeneratedResume : tailored
    Application ||--|{ CoverLetter : has
    Application ||--|{ EmailMessage : involves
    Application ||--|{ FollowUp : schedules

    EmailMessage ||--|{ HRContact : recipient
```

## Entity Details

### UserProfile
- id (PK)
- full_name, email (unique), location, skills (JSON)

### JobListing
- id (PK), job_source_id (FK), external_id (idx)
- title (idx), company_name (idx), url, status (idx)
- match_score (float)

### Application
- id (PK), user_profile_id (FK), job_listing_id (FK), batch_id (FK)
- status (idx), match_score (float)

## Migrations

The database schema is managed via Alembic.

```bash
# To generate a new migration
alembic revision --autogenerate -m "Add X entity"

# To apply migrations
alembic upgrade head
```
