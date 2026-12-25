# ReplyFlow Phase 3 ERD

The external Auth identity is outside the 17 application tables. Every business row also has a direct organization foreign key, omitted for dependent entities below for readability. Composite references bind conversations, decisions and revisions to the owning tenant.

~~~mermaid
erDiagram
    AUTH_USERS ||--o| PROFILES : identifies
    PROFILES ||--o{ ORGANIZATION_MEMBERS : joins
    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERS : employs
    ORGANIZATIONS ||--o{ CUSTOMERS : serves
    ORGANIZATION_MEMBERS o|--o{ EMAIL_THREADS : assigned
    CUSTOMERS ||--o{ EMAIL_THREADS : owns
    EMAIL_THREADS ||--o{ EMAILS : contains
    EMAIL_THREADS ||--o| INQUIRY_CLASSIFICATIONS : classified
    EMAIL_THREADS ||--o| EXTRACTED_REQUIREMENTS : summarized
    EMAIL_THREADS ||--o{ RESPONSE_DRAFTS : revised
    RESPONSE_DRAFTS ||--o| APPROVAL_HISTORY : decided
    ORGANIZATION_MEMBERS ||--o{ APPROVAL_HISTORY : reviews
    EMAIL_THREADS ||--o| FOLLOW_UPS : schedules
    ORGANIZATIONS ||--o{ KNOWLEDGE_DOCUMENTS : maintains
    KNOWLEDGE_DOCUMENTS ||--o{ KNOWLEDGE_DOCUMENT_VERSIONS : versions
    ORGANIZATION_MEMBERS ||--o{ EVALUATION_RUNS : runs
    EVALUATION_RUNS ||--o{ EVALUATION_RESULTS : aggregates
    ORGANIZATION_MEMBERS ||--o{ AUDIT_LOGS : acts
    ORGANIZATIONS ||--o{ INTEGRATION_SETTINGS : configures
~~~

[Schema and constraints](database-schema.md) · [Role matrix](access-control.md)
