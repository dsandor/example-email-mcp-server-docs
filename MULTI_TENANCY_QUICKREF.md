# Multi-Tenancy Quick Reference

## Critical Rules

### Rule 1: ALWAYS Tag with user_id During Ingestion
```go
func ingestEmail(email *Email, sourceConfig *EmailSource) {
    // CRITICAL: Set user_id from source configuration
    email.UserID = sourceConfig.UserID
    
    // VERIFY before proceeding
    if email.UserID == "" {
        panic("SECURITY: email missing user_id")
    }
    
    // Store in database
    db.Store(email)
}
```

### Rule 2: ALWAYS Filter by user_id During Queries
```go
func searchEmails(ctx context.Context, query string) ([]*Email, error) {
    // CRITICAL: Extract user_id from auth context
    userID := getUserIDFromContext(ctx)
    
    // CRITICAL: Include in all database queries
    results := db.Query(`
        SELECT * FROM emails 
        WHERE user_id = $1 
        AND subject LIKE $2
    `, userID, query)
    
    // CRITICAL: Include in vector search filters
    vectorResults := vectorDB.Search(embedding, map[string]interface{}{
        "user_id": userID,  // MUST be present
    })
    
    return results, nil
}
```

### Rule 3: NEVER Trust Client-Provided user_id
```go
// ❌ WRONG - Client can lie about user_id
func handleRequest(req Request) {
    userID := req.UserID  // DON'T DO THIS
}

// ✅ CORRECT - Extract from validated auth token
func handleRequest(ctx context.Context, req Request) {
    token := getAuthToken(ctx)
    userID := validateTokenAndExtractUserID(token)  // DO THIS
}
```

### Rule 4: Verify user_id in Results (Defense in Depth)
```go
func getEmail(ctx context.Context, emailID string) (*Email, error) {
    userID := getUserIDFromContext(ctx)
    
    // Query with user_id
    email := db.Query("SELECT * FROM emails WHERE user_id = $1 AND email_id = $2", 
        userID, emailID)
    
    // VERIFY result matches (defense in depth)
    if email.UserID != userID {
        log.Error("SECURITY: user_id mismatch!")
        return nil, errors.New("unauthorized")
    }
    
    return email, nil
}
```

## Database Checklist

### PostgreSQL
- [x] Add `user_id` column to ALL tables
- [x] Add `NOT NULL` constraint on user_id
- [x] Create composite indexes: `(user_id, other_column)`
- [x] Enable Row Level Security (RLS)
- [x] Create RLS policies using `app.current_user_id`
- [x] Set session variable before queries: `SET LOCAL app.current_user_id = ?`

### ChromaDB
- [x] Include `user_id` in document metadata
- [x] Prefix document IDs with user_id: `{user_id}_{email_id}`
- [x] ALWAYS include `user_id` in `where` filter
- [x] Verify `user_id` in returned results

## Code Patterns

### Authentication Middleware
```go
func authMiddleware(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        // Extract token
        token := r.Header.Get("Authorization")
        
        // Validate and extract user_id
        userID, err := validateToken(token)
        if err != nil {
            http.Error(w, "Unauthorized", 401)
            return
        }
        
        // Add to context
        ctx := context.WithValue(r.Context(), "user_id", userID)
        
        // Continue with user context
        next.ServeHTTP(w, r.WithContext(ctx))
    })
}
```

### User Context Helper
```go
func getUserID(ctx context.Context) (string, error) {
    userID, ok := ctx.Value("user_id").(string)
    if !ok || userID == "" {
        return "", errors.New("missing user_id in context")
    }
    return userID, nil
}
```

### PostgreSQL Query Pattern
```go
func (db *PostgresDB) GetEmailsByDate(ctx context.Context, date time.Time) ([]*Email, error) {
    userID, err := getUserID(ctx)
    if err != nil {
        return nil, err
    }
    
    // Set RLS context
    _, err = db.Exec("SET LOCAL app.current_user_id = $1", userID)
    if err != nil {
        return nil, err
    }
    
    // Query with user_id filter
    rows, err := db.Query(`
        SELECT email_id, user_id, subject, date 
        FROM emails 
        WHERE user_id = $1 AND date = $2
    `, userID, date)
    
    // ... process rows
}
```

### ChromaDB Query Pattern
```go
func (db *ChromaDB) Search(ctx context.Context, embedding []float64, limit int) ([]*Email, error) {
    userID, err := getUserID(ctx)
    if err != nil {
        return nil, err
    }
    
    // Query with user_id filter
    results := db.collection.Query(
        queryEmbeddings: [][]float64{embedding},
        nResults: limit,
        where: map[string]interface{}{
            "user_id": userID,  // CRITICAL
        },
    )
    
    // Verify results
    for _, result := range results {
        if result.Metadata["user_id"] != userID {
            log.Error("SECURITY: Wrong user_id in result")
            continue
        }
        // ... process result
    }
}
```

### Email Ingestion Pattern
```go
func (w *Worker) syncUserEmails(ctx context.Context, userID string) error {
    // Fetch emails for this user
    source := getUserEmailSource(userID)
    emails := fetchFromSource(source)
    
    for _, email := range emails {
        // TAG with user_id
        email.UserID = userID
        
        // Verify
        if email.UserID != userID {
            return errors.New("user_id mismatch")
        }
        
        // Process
        processed := preprocess(email)
        
        // Store in PostgreSQL
        db.Insert(`
            INSERT INTO emails (email_id, user_id, subject, ...)
            VALUES ($1, $2, $3, ...)
        `, email.ID, email.UserID, email.Subject)
        
        // Store in ChromaDB
        embedding := generateEmbedding(processed.Text)
        vectorDB.Add(&Document{
            ID: userID + "_" + email.ID,
            Embedding: embedding,
            Metadata: map[string]interface{}{
                "user_id": userID,  // CRITICAL
                "email_id": email.ID,
            },
        })
    }
}
```

## Testing Checklist

### Unit Tests
```go
func TestUserIsolation(t *testing.T) {
    // Create emails for two users
    alice := "alice@example.com"
    bob := "bob@example.com"
    
    aliceEmail := createEmail(alice, "Alice's email")
    bobEmail := createEmail(bob, "Bob's email")
    
    db.Store(aliceEmail)
    db.Store(bobEmail)
    
    // Alice should only see her email
    aliceCtx := contextWithUser(alice)
    aliceResults := db.Search(aliceCtx, "email")
    
    assert.Len(t, aliceResults, 1)
    assert.Equal(t, aliceEmail.ID, aliceResults[0].ID)
    
    // Bob should only see his email
    bobCtx := contextWithUser(bob)
    bobResults := db.Search(bobCtx, "email")
    
    assert.Len(t, bobResults, 1)
    assert.Equal(t, bobEmail.ID, bobResults[0].ID)
}
```

### Security Tests
```go
func TestCannotAccessOtherUsersData(t *testing.T) {
    alice := "alice@example.com"
    bob := "bob@example.com"
    
    // Alice creates email
    email := createEmail(alice, "Secret")
    db.Store(email)
    
    // Bob tries to access Alice's email by ID
    bobCtx := contextWithUser(bob)
    result, err := db.GetEmail(bobCtx, email.ID)
    
    // Should fail or return nil
    assert.Error(t, err)
    assert.Nil(t, result)
}
```

## Monitoring

### Metrics to Track
```go
type SecurityMetrics struct {
    UserIDMismatches   prometheus.Counter  // Should be 0
    FilterBypass       prometheus.Counter  // Should be 0
    UnauthorizedAccess prometheus.Counter  // Should be 0
    QueriesWithoutUserID prometheus.Counter // Should be 0
}
```

### Audit Logging
```go
type AuditLog struct {
    Timestamp time.Time
    UserID    string
    Action    string    // "search", "get", "update"
    Resource  string    // "emails", "portfolio"
    Query     string    // What they searched for
    ResultCount int     // How many results
    Success   bool
}

func auditLog(ctx context.Context, action, resource string, count int) {
    userID, _ := getUserID(ctx)
    
    log := AuditLog{
        Timestamp: time.Now(),
        UserID: userID,
        Action: action,
        Resource: resource,
        ResultCount: count,
        Success: true,
    }
    
    auditLogger.Log(log)
}
```

## Common Mistakes

### ❌ Forgetting user_id in Filter
```go
// WRONG - No user isolation
results := vectorDB.Search(embedding, map[string]interface{}{
    "category": "earnings",
})
```

```go
// CORRECT - Include user_id
results := vectorDB.Search(embedding, map[string]interface{}{
    "user_id": userID,  // MUST have this
    "category": "earnings",
})
```

### ❌ Using Client-Provided user_id
```go
// WRONG - Trusting client
func handleSearch(req SearchRequest) {
    results := db.Search(req.UserID, req.Query)  // DON'T
}
```

```go
// CORRECT - Extract from auth
func handleSearch(ctx context.Context, req SearchRequest) {
    userID := getUserID(ctx)  // From validated token
    results := db.Search(userID, req.Query)
}
```

### ❌ Not Verifying Results
```go
// WRONG - Assuming query worked
results := db.Query("SELECT * FROM emails WHERE user_id = ?", userID)
return results  // What if RLS failed?
```

```go
// CORRECT - Verify each result
results := db.Query("SELECT * FROM emails WHERE user_id = ?", userID)
for _, r := range results {
    if r.UserID != userID {
        log.Error("SECURITY: user_id mismatch")
        continue
    }
}
return results
```

### ❌ Storing Without user_id
```go
// WRONG - Email without user_id
email := &Email{
    ID: "123",
    Subject: "Test",
}
db.Store(email)  // MISSING user_id
```

```go
// CORRECT - Always include user_id
email := &Email{
    ID: "123",
    UserID: userID,  // MUST have this
    Subject: "Test",
}
db.Store(email)
```

## Emergency Procedures

### If Data Leak Detected
1. **Immediately** disable affected user accounts
2. Audit log all recent queries for those users
3. Check database for user_id mismatches:
   ```sql
   SELECT email_id, user_id FROM emails 
   WHERE user_id NOT IN (SELECT user_id FROM users);
   ```
4. Verify RLS policies are active:
   ```sql
   SELECT schemaname, tablename, policyname 
   FROM pg_policies 
   WHERE tablename = 'emails';
   ```
5. Run isolation tests in production (read-only)
6. Notify affected users
7. Root cause analysis and fix

### If RLS Disabled
```sql
-- Check if RLS is enabled
SELECT relname, relrowsecurity 
FROM pg_class 
WHERE relname = 'emails';

-- Re-enable if needed
ALTER TABLE emails ENABLE ROW LEVEL SECURITY;
```

## Summary

**The Four Commandments of Multi-Tenancy:**

1. **Tag Everything** - Every email MUST have user_id during ingestion
2. **Filter Everything** - Every query MUST filter by user_id
3. **Trust Nothing** - Extract user_id from validated auth, never from client
4. **Verify Everything** - Check user_id in results (defense in depth)

**Remember:** A single missing `WHERE user_id = $1` can expose ALL users' data!
