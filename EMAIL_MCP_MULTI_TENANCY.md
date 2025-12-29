# Email MCP Server - Multi-Tenancy & Data Isolation

## Overview

The Email MCP Server must ensure strict data isolation between users. Each user should only access their own emails, even though all data is stored in shared databases.

## Architecture

### Multi-Tenant Data Model

```mermaid
graph TB
    subgraph "Users"
        User1[User: alice@firm.com]
        User2[User: bob@firm.com]
        User3[User: carol@firm.com]
    end
    
    subgraph "Email Sources"
        Gmail1[Alice's Gmail]
        Gmail2[Bob's Gmail]
        Exchange3[Carol's Exchange]
    end
    
    subgraph "Ingestion with User Context"
        Worker1[Worker: Ingest Alice's Emails<br/>Tag: user_id=alice]
        Worker2[Worker: Ingest Bob's Emails<br/>Tag: user_id=bob]
        Worker3[Worker: Ingest Carol's Emails<br/>Tag: user_id=carol]
    end
    
    subgraph "Storage - Shared Infrastructure"
        PG[(PostgreSQL<br/>All users' metadata<br/>+ user_id column)]
        Vec[(ChromaDB<br/>All users' vectors<br/>+ user_id metadata)]
    end
    
    subgraph "Query with User Context"
        Q1[Query from Alice<br/>Filter: user_id=alice]
        Q2[Query from Bob<br/>Filter: user_id=bob]
        Q3[Query from Carol<br/>Filter: user_id=carol]
    end
    
    User1 --> Gmail1
    User2 --> Gmail2
    User3 --> Exchange3
    
    Gmail1 --> Worker1
    Gmail2 --> Worker2
    Exchange3 --> Worker3
    
    Worker1 --> PG
    Worker2 --> PG
    Worker3 --> PG
    
    Worker1 --> Vec
    Worker2 --> Vec
    Worker3 --> Vec
    
    User1 --> Q1
    User2 --> Q2
    User3 --> Q3
    
    Q1 --> PG
    Q2 --> PG
    Q3 --> PG
    
    Q1 --> Vec
    Q2 --> Vec
    Q3 --> Vec
    
    style Worker1 fill:#e1f5ff
    style Worker2 fill:#ffe1e1
    style Worker3 fill:#e1ffe1
    style Q1 fill:#e1f5ff
    style Q2 fill:#ffe1e1
    style Q3 fill:#e1ffe1
```

## Authentication & Authorization

### Request Flow with User Context

```mermaid
sequenceDiagram
    autonumber
    
    participant Client as LLM Client
    participant Auth as Auth Service
    participant MCP as MCP Server
    participant PG as PostgreSQL
    participant Vec as ChromaDB
    
    Client->>Auth: Request with API key/JWT
    Auth->>Auth: Validate credentials
    Auth->>Auth: Extract user_id
    Auth-->>Client: Auth token + user_id
    
    Client->>MCP: Tool call + auth token
    MCP->>Auth: Validate token
    Auth-->>MCP: user_id + permissions
    
    Note over MCP: All queries MUST include user_id filter
    
    MCP->>PG: SELECT ... WHERE user_id = 'alice'
    PG-->>MCP: Alice's emails only
    
    MCP->>Vec: Query with filter: user_id = 'alice'
    Vec-->>MCP: Alice's vectors only
    
    MCP-->>Client: Results (Alice's data only)
```

### Authentication Methods

```mermaid
graph LR
    subgraph "Auth Options"
        API[API Keys]
        JWT[JWT Tokens]
        OAuth[OAuth2]
        SAML[SAML/SSO]
    end
    
    subgraph "User Identity"
        Extract[Extract user_id<br/>from credentials]
    end
    
    subgraph "Request Context"
        Context[Request Context<br/>{user_id, permissions}]
    end
    
    API --> Extract
    JWT --> Extract
    OAuth --> Extract
    SAML --> Extract
    
    Extract --> Context
    
    Context --> |Passed to all queries| Queries[Database Queries]
    
    style Extract fill:#fff4e1
    style Context fill:#e1f5ff
```

## Data Schema Updates

### PostgreSQL Schema with user_id

```sql
-- Users table
CREATE TABLE users (
    user_id VARCHAR(255) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    display_name VARCHAR(255),
    auth_provider VARCHAR(50),  -- 'gmail', 'exchange', 'imap'
    created_at TIMESTAMP DEFAULT NOW(),
    last_sync TIMESTAMP,
    
    INDEX idx_email(email)
);

-- Email sources per user
CREATE TABLE email_sources (
    source_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) REFERENCES users(user_id),
    source_type VARCHAR(50),  -- 'gmail_api', 'imap', 'exchange'
    credentials_encrypted TEXT,
    folders JSONB,
    sync_enabled BOOLEAN DEFAULT TRUE,
    last_sync TIMESTAMP,
    
    INDEX idx_user(user_id)
);

-- Emails table - CRITICAL: user_id for isolation
CREATE TABLE emails (
    email_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- CRITICAL
    thread_id VARCHAR(255),
    message_id VARCHAR(255),
    
    -- Metadata
    from_email VARCHAR(255),
    from_name VARCHAR(255),
    subject TEXT,
    date TIMESTAMP,
    received_date TIMESTAMP,
    
    -- Content
    text_plain TEXT,
    text_html TEXT,
    cleaned_text TEXT,
    word_count INTEGER,
    
    -- Flags
    is_read BOOLEAN DEFAULT FALSE,
    is_starred BOOLEAN DEFAULT FALSE,
    has_attachments BOOLEAN DEFAULT FALSE,
    
    -- Processing
    indexed_at TIMESTAMP,
    embedding_id VARCHAR(255),
    
    -- Indexes - CRITICAL: Composite index on user_id
    UNIQUE(user_id, message_id),
    INDEX idx_user_date(user_id, date),
    INDEX idx_user_thread(user_id, thread_id),
    INDEX idx_user_from(user_id, from_email)
);

-- Entity mentions - includes user_id
CREATE TABLE entity_mentions (
    mention_id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),
    email_id VARCHAR(255) REFERENCES emails(email_id),
    entity_type VARCHAR(50),
    entity_value VARCHAR(255),
    context TEXT,
    confidence FLOAT,
    
    INDEX idx_user_entity(user_id, entity_type, entity_value),
    INDEX idx_email(email_id)
);

-- Portfolios - owned by user
CREATE TABLE portfolios (
    portfolio_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),
    name VARCHAR(255),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    
    INDEX idx_user(user_id)
);

-- Row Level Security (PostgreSQL)
ALTER TABLE emails ENABLE ROW LEVEL SECURITY;

CREATE POLICY user_isolation_policy ON emails
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::VARCHAR);

-- Similar policies for other tables
ALTER TABLE entity_mentions ENABLE ROW LEVEL SECURITY;
CREATE POLICY user_isolation_policy ON entity_mentions
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::VARCHAR);

ALTER TABLE portfolios ENABLE ROW LEVEL SECURITY;
CREATE POLICY user_isolation_policy ON portfolios
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::VARCHAR);
```

### ChromaDB Schema with user_id

```python
# Collection structure - single collection with user_id filtering
collection_config = {
    "name": "emails_multi_tenant",
    "metadata": {
        "description": "Multi-tenant email embeddings",
        "embedding_model": "nomic-embed-text",
        "dimension": 768
    }
}

# Document with user_id in metadata
document = {
    "id": "alice_msg_abc123",  # Prefix with user_id for uniqueness
    "embedding": [0.123, 0.456, ...],
    "metadata": {
        "user_id": "alice@firm.com",  # CRITICAL: Always include
        "email_id": "msg_abc123",
        "subject": "TSLA Q4 Earnings",
        "from_email": "analyst@research.com",
        "date": "2024-12-27",
        "tickers": ["TSLA"],
        "category": "earnings",
        "sentiment": 0.75
    },
    "document": "Subject: TSLA Q4 Earnings\n\nEmail body..."
}

# Query with user_id filter - ALWAYS REQUIRED
query_result = collection.query(
    query_embeddings=[[0.123, 0.456, ...]],
    n_results=10,
    where={
        "user_id": "alice@firm.com"  # CRITICAL: Always filter by user
    }
)
```

### Alternative: Separate Collections Per User

```python
# Option 2: One collection per user (better isolation, higher overhead)
def get_user_collection(user_id: str):
    """Get or create collection for specific user"""
    collection_name = f"emails_{sanitize_user_id(user_id)}"
    
    return chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={
            "user_id": user_id,
            "embedding_model": "nomic-embed-text"
        }
    )

# Pros:
# - Complete isolation at collection level
# - Easier to delete all user data (GDPR compliance)
# - No risk of filter bypass

# Cons:
# - Higher overhead (metadata for each collection)
# - More complex management
# - Potential scaling issues with many users
```

## Ingestion Process with User Context

### Email Fetcher with User Isolation

```go
package email

import (
    "context"
    "fmt"
)

type EmailFetcher struct {
    sourceStore *storage.EmailSourceStore
}

// FetchUserEmails fetches emails for a specific user
func (f *EmailFetcher) FetchUserEmails(ctx context.Context, userID string) ([]*Email, error) {
    // Get user's email sources
    sources, err := f.sourceStore.GetUserSources(userID)
    if err != nil {
        return nil, fmt.Errorf("failed to get sources for user %s: %w", userID, err)
    }
    
    var allEmails []*Email
    
    for _, source := range sources {
        var emails []*Email
        
        switch source.Type {
        case "gmail_api":
            emails, err = f.fetchGmail(ctx, source)
        case "imap":
            emails, err = f.fetchIMAP(ctx, source)
        case "exchange":
            emails, err = f.fetchExchange(ctx, source)
        }
        
        if err != nil {
            log.Errorf("Failed to fetch from source %s: %v", source.ID, err)
            continue
        }
        
        // TAG EVERY EMAIL WITH USER_ID - CRITICAL
        for _, email := range emails {
            email.UserID = userID  // CRITICAL: Set user context
            email.SourceID = source.ID
        }
        
        allEmails = append(allEmails, emails...)
    }
    
    return allEmails, nil
}

// ProcessAndIndex processes emails with user context
func (f *EmailFetcher) ProcessAndIndex(ctx context.Context, emails []*Email) error {
    for _, email := range emails {
        // Verify user_id is set - CRITICAL SECURITY CHECK
        if email.UserID == "" {
            return fmt.Errorf("SECURITY: email missing user_id: %s", email.ID)
        }
        
        // Process email
        processed := f.preprocessor.Process(email)
        
        // Store in metadata DB with user_id
        if err := f.metadataDB.Store(ctx, processed); err != nil {
            return err
        }
        
        // Generate embedding
        embedding := f.embedder.Generate(processed.CleanedText)
        
        // Store in vector DB with user_id in metadata
        if err := f.vectorDB.Add(ctx, &VectorDocument{
            ID:        fmt.Sprintf("%s_%s", email.UserID, email.ID),  // Prefix with user_id
            Embedding: embedding,
            Metadata: map[string]interface{}{
                "user_id":  email.UserID,  // CRITICAL: Always include
                "email_id": email.ID,
                "subject":  email.Subject,
                "date":     email.Date,
                // ... other metadata
            },
            Document: processed.CleanedText,
        }); err != nil {
            return err
        }
    }
    
    return nil
}
```

### Background Worker with User Context

```go
package worker

import (
    "context"
    "time"
)

type EmailSyncWorker struct {
    fetcher      *email.EmailFetcher
    userStore    *storage.UserStore
    syncInterval time.Duration
}

// Run syncs emails for all users
func (w *EmailSyncWorker) Run(ctx context.Context) {
    ticker := time.NewTicker(w.syncInterval)
    defer ticker.Stop()
    
    for {
        select {
        case <-ticker.C:
            w.syncAllUsers(ctx)
        case <-ctx.Done():
            return
        }
    }
}

func (w *EmailSyncWorker) syncAllUsers(ctx context.Context) {
    // Get all active users
    users, err := w.userStore.GetActiveUsers(ctx)
    if err != nil {
        log.Errorf("Failed to get active users: %v", err)
        return
    }
    
    // Sync each user's emails in parallel (with limits)
    semaphore := make(chan struct{}, 10)  // Max 10 concurrent syncs
    
    for _, user := range users {
        semaphore <- struct{}{}
        
        go func(u *User) {
            defer func() { <-semaphore }()
            
            // Create user-scoped context
            userCtx := context.WithValue(ctx, "user_id", u.UserID)
            
            if err := w.syncUserEmails(userCtx, u.UserID); err != nil {
                log.Errorf("Failed to sync emails for user %s: %v", u.UserID, err)
            }
        }(user)
    }
}

func (w *EmailSyncWorker) syncUserEmails(ctx context.Context, userID string) error {
    log.Infof("Syncing emails for user: %s", userID)
    
    // Fetch emails for this user only
    emails, err := w.fetcher.FetchUserEmails(ctx, userID)
    if err != nil {
        return err
    }
    
    // Process and index with user context
    if err := w.fetcher.ProcessAndIndex(ctx, emails); err != nil {
        return err
    }
    
    // Update last sync time for user
    if err := w.userStore.UpdateLastSync(ctx, userID, time.Now()); err != nil {
        return err
    }
    
    log.Infof("Synced %d emails for user %s", len(emails), userID)
    return nil
}
```

## Query-Time Filtering

### MCP Server with User Context

```go
package server

import (
    "context"
    "encoding/json"
    "fmt"
)

// Middleware to extract and validate user context
func (s *EmailMCPServer) authMiddleware(next http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        // Extract auth token
        token := r.Header.Get("Authorization")
        if token == "" {
            http.Error(w, "Missing authorization", http.StatusUnauthorized)
            return
        }
        
        // Validate token and extract user_id
        userID, err := s.authService.ValidateToken(token)
        if err != nil {
            http.Error(w, "Invalid token", http.StatusUnauthorized)
            return
        }
        
        // Add user_id to context
        ctx := context.WithValue(r.Context(), "user_id", userID)
        
        // Call next handler with user context
        next.ServeHTTP(w, r.WithContext(ctx))
    }
}

// Extract user_id from context - ALWAYS use this
func getUserID(ctx context.Context) (string, error) {
    userID, ok := ctx.Value("user_id").(string)
    if !ok || userID == "" {
        return "", fmt.Errorf("SECURITY: missing user_id in context")
    }
    return userID, nil
}

// Search emails with user isolation
func (s *EmailMCPServer) handleSearchEmails(ctx context.Context, args json.RawMessage) (interface{}, error) {
    // CRITICAL: Extract user_id from context
    userID, err := getUserID(ctx)
    if err != nil {
        return nil, err
    }
    
    var req SearchEmailsRequest
    if err := json.Unmarshal(args, &req); err != nil {
        return nil, err
    }
    
    // Generate embedding
    embedding, err := s.preprocessor.GenerateEmbedding(ctx, req.Query)
    if err != nil {
        return nil, err
    }
    
    // Vector search with user_id filter - CRITICAL
    vectorResults, err := s.vectorDB.Search(ctx, &storage.SearchRequest{
        Embedding: embedding,
        Limit:     req.Limit,
        Filter: map[string]interface{}{
            "user_id": userID,  // CRITICAL: Always filter by user
            // ... other filters
        },
    })
    if err != nil {
        return nil, err
    }
    
    // Get metadata - ALSO filtered by user_id
    results := make([]EmailResult, 0, len(vectorResults))
    for _, vr := range vectorResults {
        // Metadata DB query MUST include user_id
        email, err := s.metadataDB.GetEmail(ctx, userID, vr.EmailID)
        if err != nil {
            continue
        }
        
        // Verify email belongs to user (defense in depth)
        if email.UserID != userID {
            log.Errorf("SECURITY: Email %s does not belong to user %s", email.ID, userID)
            continue
        }
        
        results = append(results, EmailResult{
            EmailID:        email.ID,
            Subject:        email.Subject,
            From:           email.From.Email,
            Date:           email.Date,
            RelevanceScore: vr.Score,
        })
    }
    
    return SearchResult{
        Results:    results,
        TotalFound: len(results),
    }, nil
}
```

### PostgreSQL Queries with User Context

```go
package storage

import (
    "context"
    "database/sql"
)

type PostgresDB struct {
    db *sql.DB
}

// ALWAYS require user_id in queries
func (p *PostgresDB) GetEmail(ctx context.Context, userID, emailID string) (*Email, error) {
    // Set session variable for RLS (Row Level Security)
    if _, err := p.db.ExecContext(ctx, 
        "SET LOCAL app.current_user_id = $1", userID); err != nil {
        return nil, err
    }
    
    query := `
        SELECT email_id, user_id, subject, from_email, date, text_plain
        FROM emails
        WHERE user_id = $1 AND email_id = $2
    `
    
    var email Email
    err := p.db.QueryRowContext(ctx, query, userID, emailID).Scan(
        &email.ID,
        &email.UserID,
        &email.Subject,
        &email.From.Email,
        &email.Date,
        &email.TextPlain,
    )
    
    if err != nil {
        return nil, err
    }
    
    // Verify user_id matches (defense in depth)
    if email.UserID != userID {
        return nil, fmt.Errorf("SECURITY: email user_id mismatch")
    }
    
    return &email, nil
}

// Get emails by date range - ALWAYS filtered by user
func (p *PostgresDB) GetEmailsByDateRange(ctx context.Context, userID string, start, end time.Time) ([]*Email, error) {
    // Set RLS context
    if _, err := p.db.ExecContext(ctx,
        "SET LOCAL app.current_user_id = $1", userID); err != nil {
        return nil, err
    }
    
    query := `
        SELECT email_id, user_id, subject, from_email, date
        FROM emails
        WHERE user_id = $1
          AND date >= $2
          AND date <= $3
        ORDER BY date DESC
    `
    
    rows, err := p.db.QueryContext(ctx, query, userID, start, end)
    if err != nil {
        return nil, err
    }
    defer rows.Close()
    
    var emails []*Email
    for rows.Next() {
        var email Email
        if err := rows.Scan(
            &email.ID,
            &email.UserID,
            &email.Subject,
            &email.From.Email,
            &email.Date,
        ); err != nil {
            return nil, err
        }
        
        // Verify each email belongs to user
        if email.UserID != userID {
            log.Errorf("SECURITY: Got email for different user")
            continue
        }
        
        emails = append(emails, &email)
    }
    
    return emails, nil
}
```

### ChromaDB Queries with User Filter

```go
package storage

import (
    "context"
    "fmt"
)

type ChromaDB struct {
    client       *http.Client
    baseURL      string
    collectionID string
}

// ALWAYS include user_id filter
func (db *ChromaDB) Search(ctx context.Context, req *SearchRequest) ([]VectorResult, error) {
    // CRITICAL: Verify user_id is in filter
    if req.Filter == nil {
        req.Filter = make(map[string]interface{})
    }
    
    userID, err := getUserID(ctx)
    if err != nil {
        return nil, err
    }
    
    // CRITICAL: Force user_id filter
    req.Filter["user_id"] = userID
    
    payload := map[string]interface{}{
        "query_embeddings": [][]float64{req.Embedding},
        "n_results":        req.Limit,
        "where":            req.Filter,  // Includes user_id filter
    }
    
    // Execute query
    results, err := db.executeQuery(ctx, payload)
    if err != nil {
        return nil, err
    }
    
    // Verify all results belong to user (defense in depth)
    filtered := make([]VectorResult, 0, len(results))
    for _, r := range results {
        if r.Metadata["user_id"] == userID {
            filtered = append(filtered, r)
        } else {
            log.Errorf("SECURITY: Vector result for wrong user")
        }
    }
    
    return filtered, nil
}

// Add document with user_id
func (db *ChromaDB) Add(ctx context.Context, userID string, email *Email, embedding []float64) error {
    // CRITICAL: Verify user_id matches
    if email.UserID != userID {
        return fmt.Errorf("SECURITY: email user_id mismatch")
    }
    
    payload := map[string]interface{}{
        "ids": []string{fmt.Sprintf("%s_%s", userID, email.ID)},
        "embeddings": [][]float64{embedding},
        "metadatas": []map[string]interface{}{
            {
                "user_id":  userID,  // CRITICAL: Always include
                "email_id": email.ID,
                "subject":  email.Subject,
                "date":     email.Date.Format("2006-01-02"),
                // ... other metadata
            },
        },
        "documents": []string{email.TextPlain},
    }
    
    return db.executeAdd(ctx, payload)
}
```

## Security Checklist

### Ingestion Phase
- [x] Extract user_id from email source configuration
- [x] Tag every email with user_id before storage
- [x] Verify user_id is not empty before indexing
- [x] Prefix vector document IDs with user_id
- [x] Include user_id in all metadata

### Query Phase
- [x] Extract user_id from authentication token
- [x] Add user_id to request context
- [x] ALWAYS include user_id in WHERE clauses
- [x] ALWAYS include user_id in vector search filters
- [x] Verify returned results match user_id
- [x] Never trust client-provided user_id

### Database Layer
- [x] Enable Row Level Security (RLS) on PostgreSQL
- [x] Create composite indexes on (user_id, other_columns)
- [x] Verify user_id in all query results (defense in depth)
- [x] Log any user_id mismatches

### Application Layer
- [x] Use context.Context to pass user_id
- [x] Validate user_id at entry point (middleware)
- [x] Never allow user_id override from request params
- [x] Audit log all data access with user_id

## Collection Strategy Decision

### Single Collection with Filtering (Recommended for most cases)

**Pros:**
- Simpler management
- Lower overhead
- Easier to scale
- Better for < 1000 users

**Cons:**
- Must ALWAYS include user_id filter
- Risk of filter bypass bugs
- Slightly higher query latency

**Use when:**
- < 1000 users
- Similar data volumes per user
- Performance is priority

### Separate Collections Per User

**Pros:**
- Complete isolation
- No filter bypass risk
- Easier GDPR compliance (delete collection)
- Independent scaling per user

**Cons:**
- Higher overhead (collection metadata)
- More complex management
- Potential limits on collection count

**Use when:**
- High security requirements
- Highly variable data volumes
- Need per-user optimization
- GDPR/data deletion is critical

## Testing Data Isolation

### Unit Tests

```go
func TestDataIsolation(t *testing.T) {
    // Setup: Create emails for two users
    alice := "alice@firm.com"
    bob := "bob@firm.com"
    
    aliceEmail := &Email{
        ID: "email_1",
        UserID: alice,
        Subject: "Alice's secret",
    }
    
    bobEmail := &Email{
        ID: "email_2",
        UserID: bob,
        Subject: "Bob's secret",
    }
    
    // Store both emails
    db.StoreEmail(aliceEmail)
    db.StoreEmail(bobEmail)
    
    // Test: Alice should only see her email
    aliceResults, _ := db.SearchEmails(
        contextWithUser(alice),
        "secret",
    )
    
    assert.Equal(t, 1, len(aliceResults))
    assert.Equal(t, "email_1", aliceResults[0].ID)
    assert.NotContains(t, aliceResults, bobEmail)
    
    // Test: Bob should only see his email
    bobResults, _ := db.SearchEmails(
        contextWithUser(bob),
        "secret",
    )
    
    assert.Equal(t, 1, len(bobResults))
    assert.Equal(t, "email_2", bobResults[0].ID)
    assert.NotContains(t, bobResults, aliceEmail)
}
```

### Integration Tests

```go
func TestEndToEndIsolation(t *testing.T) {
    // Create two users
    alice := createUser("alice@firm.com")
    bob := createUser("bob@firm.com")
    
    // Sync emails for both users
    syncEmails(alice)
    syncEmails(bob)
    
    // Alice queries
    aliceToken := getAuthToken(alice)
    aliceResp := mcpClient.Call("search_emails", 
        map[string]interface{}{
            "query": "earnings",
        },
        aliceToken,
    )
    
    // Verify all results belong to Alice
    for _, result := range aliceResp.Results {
        email := db.GetEmail(result.EmailID)
        assert.Equal(t, alice.ID, email.UserID)
    }
    
    // Bob queries
    bobToken := getAuthToken(bob)
    bobResp := mcpClient.Call("search_emails",
        map[string]interface{}{
            "query": "earnings",
        },
        bobToken,
    )
    
    // Verify all results belong to Bob
    for _, result := range bobResp.Results {
        email := db.GetEmail(result.EmailID)
        assert.Equal(t, bob.ID, email.UserID)
    }
    
    // Verify no overlap
    aliceIDs := extractIDs(aliceResp.Results)
    bobIDs := extractIDs(bobResp.Results)
    assert.Empty(t, intersection(aliceIDs, bobIDs))
}
```

## Monitoring & Auditing

### Audit Logging

```go
type AuditLog struct {
    Timestamp time.Time
    UserID    string
    Action    string
    Resource  string
    Success   bool
    Details   map[string]interface{}
}

func (s *EmailMCPServer) auditLog(ctx context.Context, action, resource string, success bool) {
    userID, _ := getUserID(ctx)
    
    log := AuditLog{
        Timestamp: time.Now(),
        UserID:    userID,
        Action:    action,
        Resource:  resource,
        Success:   success,
    }
    
    s.auditLogger.Log(log)
}

// Usage
func (s *EmailMCPServer) handleSearchEmails(ctx context.Context, args json.RawMessage) (interface{}, error) {
    defer s.auditLog(ctx, "search_emails", "emails", true)
    
    userID, err := getUserID(ctx)
    if err != nil {
        s.auditLog(ctx, "search_emails", "emails", false)
        return nil, err
    }
    
    // ... perform search
}
```

### Security Metrics

```go
// Monitor for potential security issues
type SecurityMetrics struct {
    UserIDMismatches   prometheus.Counter
    FilterBypassAttempts prometheus.Counter
    UnauthorizedAccess prometheus.Counter
}

func (s *EmailMCPServer) checkUserIDMismatch(expected, actual string) {
    if expected != actual {
        s.metrics.UserIDMismatches.Inc()
        log.Errorf("SECURITY: user_id mismatch - expected: %s, got: %s", expected, actual)
        
        // Alert on repeated mismatches
        if s.metrics.UserIDMismatches.Get() > 10 {
            s.alertService.Send("Multiple user_id mismatches detected!")
        }
    }
}
```

## Summary

**Key Principles:**
1. **Every email MUST have a user_id** - Set during ingestion
2. **Every query MUST filter by user_id** - Enforced at query time
3. **Never trust client input** - Extract user_id from auth token
4. **Defense in depth** - Verify user_id at multiple layers
5. **Audit everything** - Log all data access

**Critical Code Paths:**
- Email ingestion: Tag with user_id
- Authentication: Extract user_id from token
- Database queries: ALWAYS include user_id filter
- Vector search: ALWAYS include user_id in metadata filter
- Result verification: Check user_id matches

**Testing:**
- Unit tests: Verify isolation at DB layer
- Integration tests: End-to-end with multiple users
- Security tests: Attempt to access other users' data
- Load tests: Verify performance with filtering
