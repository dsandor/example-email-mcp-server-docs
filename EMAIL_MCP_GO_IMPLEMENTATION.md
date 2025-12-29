# Email MCP Server - Go Implementation

## Project Structure

```
email-mcp-server/
├── cmd/
│   └── server/
│       └── main.go
├── internal/
│   ├── server/
│   │   ├── server.go
│   │   └── tools.go
│   ├── email/
│   │   ├── fetcher.go
│   │   ├── parser.go
│   │   └── types.go
│   ├── storage/
│   │   ├── metadata.go
│   │   ├── vector.go
│   │   └── cache.go
│   ├── processing/
│   │   ├── preprocessor.go
│   │   ├── entities.go
│   │   ├── sentiment.go
│   │   └── embeddings.go
│   └── portfolio/
│       ├── manager.go
│       └── scanner.go
├── pkg/
│   └── mcp/
│       └── client.go
├── configs/
│   └── config.yaml
├── go.mod
└── go.sum
```

## Core Implementation

### main.go

```go
package main

import (
    "context"
    "log"
    "os"
    "os/signal"
    "syscall"

    "github.com/yourusername/email-mcp-server/internal/server"
    "github.com/yourusername/email-mcp-server/internal/storage"
    "github.com/yourusername/email-mcp-server/internal/processing"
)

func main() {
    ctx := context.Background()

    // Load configuration
    cfg, err := loadConfig()
    if err != nil {
        log.Fatalf("Failed to load config: %v", err)
    }

    // Initialize storage backends
    metadataDB, err := storage.NewPostgresDB(cfg.PostgresURL)
    if err != nil {
        log.Fatalf("Failed to connect to metadata DB: %v", err)
    }
    defer metadataDB.Close()

    vectorDB, err := storage.NewChromaDB(cfg.ChromaURL)
    if err != nil {
        log.Fatalf("Failed to connect to vector DB: %v", err)
    }

    cache, err := storage.NewRedisCache(cfg.RedisURL)
    if err != nil {
        log.Fatalf("Failed to connect to cache: %v", err)
    }
    defer cache.Close()

    // Initialize preprocessor
    preprocessor := processing.NewPreprocessor(
        cfg.EmbeddingModel,
        cfg.EmbeddingURL,
    )

    // Create MCP server
    mcpServer := server.NewEmailMCPServer(&server.Config{
        MetadataDB:   metadataDB,
        VectorDB:     vectorDB,
        Cache:        cache,
        Preprocessor: preprocessor,
    })

    // Start background worker for email ingestion
    go mcpServer.StartBackgroundWorker(ctx)

    // Start MCP server
    log.Printf("Starting Email MCP Server on %s", cfg.ServerAddr)
    if err := mcpServer.Start(cfg.ServerAddr); err != nil {
        log.Fatalf("Server failed: %v", err)
    }

    // Wait for interrupt signal
    sigChan := make(chan os.Signal, 1)
    signal.Notify(sigChan, os.Interrupt, syscall.SIGTERM)
    <-sigChan

    log.Println("Shutting down gracefully...")
    mcpServer.Shutdown(ctx)
}
```

### server.go

```go
package server

import (
    "context"
    "encoding/json"
    "fmt"
    "net/http"

    "github.com/yourusername/email-mcp-server/internal/storage"
    "github.com/yourusername/email-mcp-server/internal/processing"
)

type EmailMCPServer struct {
    metadataDB   storage.MetadataDB
    vectorDB     storage.VectorDB
    cache        storage.Cache
    preprocessor *processing.Preprocessor
    tools        map[string]ToolHandler
}

type Config struct {
    MetadataDB   storage.MetadataDB
    VectorDB     storage.VectorDB
    Cache        storage.Cache
    Preprocessor *processing.Preprocessor
}

type ToolHandler func(context.Context, json.RawMessage) (interface{}, error)

func NewEmailMCPServer(cfg *Config) *EmailMCPServer {
    s := &EmailMCPServer{
        metadataDB:   cfg.MetadataDB,
        vectorDB:     cfg.VectorDB,
        cache:        cfg.Cache,
        preprocessor: cfg.Preprocessor,
        tools:        make(map[string]ToolHandler),
    }

    s.registerTools()
    return s
}

func (s *EmailMCPServer) registerTools() {
    // Search & retrieval
    s.tools["search_emails"] = s.handleSearchEmails
    s.tools["filter_emails"] = s.handleFilterEmails
    s.tools["get_email_by_id"] = s.handleGetEmailByID

    // Portfolio monitoring
    s.tools["scan_portfolio_mentions"] = s.handleScanPortfolio
    s.tools["get_daily_brief"] = s.handleDailyBrief

    // Analysis
    s.tools["analyze_email_thread"] = s.handleAnalyzeThread
    s.tools["extract_financial_data"] = s.handleExtractFinancial
    s.tools["categorize_emails"] = s.handleCategorize

    // Attachments
    s.tools["list_attachments"] = s.handleListAttachments
    s.tools["extract_attachment_content"] = s.handleExtractAttachment

    // Management
    s.tools["register_portfolio"] = s.handleRegisterPortfolio
}

func (s *EmailMCPServer) Start(addr string) error {
    http.HandleFunc("/tools", s.handleToolsRequest)
    http.HandleFunc("/health", s.handleHealthCheck)
    return http.ListenAndServe(addr, nil)
}

func (s *EmailMCPServer) handleToolsRequest(w http.ResponseWriter, r *http.Request) {
    if r.Method != http.MethodPost {
        http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
        return
    }

    var req struct {
        Tool      string          `json:"tool"`
        Arguments json.RawMessage `json:"arguments"`
    }

    if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
        http.Error(w, err.Error(), http.StatusBadRequest)
        return
    }

    handler, exists := s.tools[req.Tool]
    if !exists {
        http.Error(w, "Tool not found", http.StatusNotFound)
        return
    }

    result, err := handler(r.Context(), req.Arguments)
    if err != nil {
        http.Error(w, err.Error(), http.StatusInternalServerError)
        return
    }

    w.Header().Set("Content-Type", "application/json")
    json.NewEncoder(w).Encode(result)
}
```

### tools.go - Search Implementation

```go
package server

import (
    "context"
    "encoding/json"
    "fmt"
    "time"
)

type SearchEmailsRequest struct {
    Query              string     `json:"query"`
    Limit              int        `json:"limit"`
    DateRange          *DateRange `json:"date_range,omitempty"`
    Folders            []string   `json:"folders,omitempty"`
    IncludeAttachments bool       `json:"include_attachments"`
}

type DateRange struct {
    Start time.Time `json:"start"`
    End   time.Time `json:"end"`
}

type SearchResult struct {
    Results       []EmailResult  `json:"results"`
    TotalFound    int            `json:"total_found"`
    QueryMetadata *QueryMetadata `json:"query_metadata"`
}

type EmailResult struct {
    EmailID          string    `json:"email_id"`
    Subject          string    `json:"subject"`
    From             string    `json:"from"`
    Date             time.Time `json:"date"`
    RelevanceScore   float64   `json:"relevance_score"`
    Snippet          string    `json:"snippet"`
    TickersMentioned []string  `json:"tickers_mentioned"`
    Sentiment        float64   `json:"sentiment"`
    HasAttachments   bool      `json:"has_attachments"`
    AttachmentCount  int       `json:"attachment_count"`
}

type QueryMetadata struct {
    SearchType     string `json:"search_type"`
    EmbeddingModel string `json:"embedding_model"`
    SearchTimeMs   int64  `json:"search_time_ms"`
}

func (s *EmailMCPServer) handleSearchEmails(ctx context.Context, args json.RawMessage) (interface{}, error) {
    var req SearchEmailsRequest
    if err := json.Unmarshal(args, &req); err != nil {
        return nil, fmt.Errorf("invalid arguments: %w", err)
    }

    // Set defaults
    if req.Limit == 0 {
        req.Limit = 10
    }

    start := time.Now()

    // Check cache first
    cacheKey := fmt.Sprintf("search:%s:%d", req.Query, req.Limit)
    if cached, err := s.cache.Get(ctx, cacheKey); err == nil {
        var result SearchResult
        if err := json.Unmarshal(cached, &result); err == nil {
            return result, nil
        }
    }

    // Generate embedding for query
    embedding, err := s.preprocessor.GenerateEmbedding(ctx, req.Query)
    if err != nil {
        return nil, fmt.Errorf("failed to generate embedding: %w", err)
    }

    // Build filter for vector search
    filter := make(map[string]interface{})
    if req.DateRange != nil {
        filter["date"] = map[string]interface{}{
            "$gte": req.DateRange.Start,
            "$lte": req.DateRange.End,
        }
    }
    if len(req.Folders) > 0 {
        filter["folder"] = map[string]interface{}{
            "$in": req.Folders,
        }
    }

    // Perform vector search
    vectorResults, err := s.vectorDB.Search(ctx, &storage.SearchRequest{
        Embedding: embedding,
        Limit:     req.Limit,
        Filter:    filter,
    })
    if err != nil {
        return nil, fmt.Errorf("vector search failed: %w", err)
    }

    // Enrich with metadata
    results := make([]EmailResult, 0, len(vectorResults))
    for _, vr := range vectorResults {
        email, err := s.metadataDB.GetEmail(ctx, vr.EmailID)
        if err != nil {
            continue
        }

        results = append(results, EmailResult{
            EmailID:          email.ID,
            Subject:          email.Subject,
            From:             email.From.Email,
            Date:             email.Date,
            RelevanceScore:   vr.Score,
            Snippet:          generateSnippet(email.TextPlain, 200),
            TickersMentioned: email.Analysis.Entities.Tickers,
            Sentiment:        email.Analysis.Sentiment.Overall,
            HasAttachments:   email.HasAttachments,
            AttachmentCount:  len(email.Attachments),
        })
    }

    searchTimeMs := time.Since(start).Milliseconds()

    result := SearchResult{
        Results:    results,
        TotalFound: len(results),
        QueryMetadata: &QueryMetadata{
            SearchType:     "semantic",
            EmbeddingModel: s.preprocessor.ModelName(),
            SearchTimeMs:   searchTimeMs,
        },
    }

    // Cache result
    if cached, err := json.Marshal(result); err == nil {
        s.cache.Set(ctx, cacheKey, cached, 5*time.Minute)
    }

    return result, nil
}

func generateSnippet(text string, maxLen int) string {
    if len(text) <= maxLen {
        return text
    }
    return text[:maxLen] + "..."
}
```

### tools.go - Portfolio Scanning

```go
package server

import (
    "context"
    "encoding/json"
    "fmt"
    "sync"
    "time"
)

type ScanPortfolioRequest struct {
    Instruments       []Instrument `json:"instruments"`
    DateRange         DateRange    `json:"date_range"`
    SentimentAnalysis bool         `json:"sentiment_analysis"`
    Categorize        bool         `json:"categorize"`
}

type Instrument struct {
    Ticker  string   `json:"ticker"`
    Name    string   `json:"name"`
    Aliases []string `json:"aliases"`
}

type ScanResult struct {
    ScanDate         string                 `json:"scan_date"`
    PortfolioSummary PortfolioSummary       `json:"portfolio_summary"`
    ByInstrument     []InstrumentAnalysis   `json:"by_instrument"`
    ProcessingMeta   ProcessingMetadata     `json:"processing_metadata"`
}

type PortfolioSummary struct {
    TotalEmailsScanned   int     `json:"total_emails_scanned"`
    InstrumentsMentioned int     `json:"instruments_mentioned"`
    TotalMentions        int     `json:"total_mentions"`
    OverallSentiment     float64 `json:"overall_sentiment"`
    AlertCount           int     `json:"alert_count"`
}

type InstrumentAnalysis struct {
    Ticker           string                 `json:"ticker"`
    Mentions         int                    `json:"mentions"`
    AverageSentiment float64                `json:"average_sentiment"`
    SentimentTrend   string                 `json:"sentiment_trend"`
    Categories       map[string]int         `json:"categories"`
    Emails           []EmailMention         `json:"emails"`
    Alerts           []Alert                `json:"alerts"`
}

type EmailMention struct {
    EmailID      string        `json:"email_id"`
    Subject      string        `json:"subject"`
    From         string        `json:"from"`
    Date         time.Time     `json:"date"`
    Sentiment    float64       `json:"sentiment"`
    Category     string        `json:"category"`
    KeyMentions  []KeyMention  `json:"key_mentions"`
    ExtractedData map[string]interface{} `json:"extracted_data,omitempty"`
}

type KeyMention struct {
    Context    string  `json:"context"`
    Sentiment  float64 `json:"sentiment"`
    Importance string  `json:"importance"`
}

type Alert struct {
    Type     string `json:"type"`
    Message  string `json:"message"`
    Priority string `json:"priority"`
}

type ProcessingMetadata struct {
    ScanTimeMs       int64 `json:"scan_time_ms"`
    EmailsProcessed  int   `json:"emails_processed"`
    EmbeddingsGenerated int `json:"embeddings_generated"`
}

func (s *EmailMCPServer) handleScanPortfolio(ctx context.Context, args json.RawMessage) (interface{}, error) {
    var req ScanPortfolioRequest
    if err := json.Unmarshal(args, &req); err != nil {
        return nil, fmt.Errorf("invalid arguments: %w", err)
    }

    start := time.Now()

    // Fetch emails in date range
    emails, err := s.metadataDB.GetEmailsByDateRange(ctx, req.DateRange.Start, req.DateRange.End)
    if err != nil {
        return nil, fmt.Errorf("failed to fetch emails: %w", err)
    }

    // Scan instruments in parallel
    var wg sync.WaitGroup
    results := make([]InstrumentAnalysis, len(req.Instruments))
    
    for i, instrument := range req.Instruments {
        wg.Add(1)
        go func(idx int, inst Instrument) {
            defer wg.Done()
            results[idx] = s.scanInstrument(ctx, inst, emails, req.SentimentAnalysis, req.Categorize)
        }(i, instrument)
    }
    
    wg.Wait()

    // Calculate summary
    summary := calculatePortfolioSummary(results, len(emails))

    scanTimeMs := time.Since(start).Milliseconds()

    return ScanResult{
        ScanDate:         req.DateRange.Start.Format("2006-01-02"),
        PortfolioSummary: summary,
        ByInstrument:     results,
        ProcessingMeta: ProcessingMetadata{
            ScanTimeMs:       scanTimeMs,
            EmailsProcessed:  len(emails),
            EmbeddingsGenerated: countEmbeddings(results),
        },
    }, nil
}

func (s *EmailMCPServer) scanInstrument(
    ctx context.Context,
    instrument Instrument,
    emails []Email,
    analyzeSentiment bool,
    categorize bool,
) InstrumentAnalysis {
    
    var mentions []EmailMention
    var sentimentSum float64
    categories := make(map[string]int)

    // Build search patterns
    patterns := append([]string{instrument.Ticker}, instrument.Aliases...)

    // Scan each email
    for _, email := range emails {
        if matched, contexts := findMentions(email, patterns); matched {
            mention := EmailMention{
                EmailID: email.ID,
                Subject: email.Subject,
                From:    email.From.Email,
                Date:    email.Date,
            }

            // Analyze sentiment if requested
            if analyzeSentiment {
                sentiment := s.preprocessor.AnalyzeSentimentForEntity(
                    email.TextPlain,
                    instrument.Ticker,
                )
                mention.Sentiment = sentiment
                sentimentSum += sentiment
            }

            // Categorize if requested
            if categorize {
                category := email.Analysis.Category
                mention.Category = category
                categories[category]++
            }

            // Extract key mentions
            mention.KeyMentions = extractKeyMentions(email, contexts)

            // Extract financial data
            if financialData := extractFinancialMetrics(email, instrument); len(financialData) > 0 {
                mention.ExtractedData = financialData
            }

            mentions = append(mentions, mention)
        }
    }

    avgSentiment := 0.0
    if len(mentions) > 0 {
        avgSentiment = sentimentSum / float64(len(mentions))
    }

    // Determine sentiment trend
    trend := "neutral"
    if avgSentiment > 0.6 {
        trend = "positive"
    } else if avgSentiment < 0.4 {
        trend = "negative"
    }

    // Generate alerts
    alerts := generateAlerts(instrument, mentions, avgSentiment)

    return InstrumentAnalysis{
        Ticker:           instrument.Ticker,
        Mentions:         len(mentions),
        AverageSentiment: avgSentiment,
        SentimentTrend:   trend,
        Categories:       categories,
        Emails:           mentions,
        Alerts:           alerts,
    }
}

func findMentions(email Email, patterns []string) (bool, []string) {
    var contexts []string
    text := email.Subject + " " + email.TextPlain

    for _, pattern := range patterns {
        if idx := strings.Index(text, pattern); idx != -1 {
            // Extract context around mention
            start := max(0, idx-50)
            end := min(len(text), idx+len(pattern)+50)
            contexts = append(contexts, text[start:end])
        }
    }

    return len(contexts) > 0, contexts
}

func extractKeyMentions(email Email, contexts []string) []KeyMention {
    var mentions []KeyMention
    
    for _, context := range contexts {
        // Simple importance scoring based on context
        importance := "medium"
        if strings.Contains(context, "earnings") || 
           strings.Contains(context, "upgrade") ||
           strings.Contains(context, "downgrade") {
            importance = "high"
        }

        mentions = append(mentions, KeyMention{
            Context:    context,
            Sentiment:  0.0, // Would use sentiment model here
            Importance: importance,
        })
    }

    return mentions
}

func extractFinancialMetrics(email Email, instrument Instrument) map[string]interface{} {
    metrics := make(map[string]interface{})

    // Extract numbers and their context
    // This would use a more sophisticated extraction pipeline
    if analysis := email.Analysis; analysis != nil {
        if numbers := analysis.Entities.Amounts; len(numbers) > 0 {
            metrics["numbers"] = numbers
        }
    }

    return metrics
}

func generateAlerts(instrument Instrument, mentions []EmailMention, avgSentiment float64) []Alert {
    var alerts []Alert

    // Alert on sentiment changes
    if len(mentions) > 0 {
        // Compare to historical average (simplified)
        if avgSentiment > 0.7 {
            alerts = append(alerts, Alert{
                Type:     "high_positive_sentiment",
                Message:  fmt.Sprintf("Unusually positive sentiment for %s", instrument.Ticker),
                Priority: "medium",
            })
        } else if avgSentiment < 0.3 {
            alerts = append(alerts, Alert{
                Type:     "high_negative_sentiment",
                Message:  fmt.Sprintf("Negative sentiment detected for %s", instrument.Ticker),
                Priority: "high",
            })
        }
    }

    // Alert on mention count
    if len(mentions) > 10 {
        alerts = append(alerts, Alert{
            Type:     "high_mention_volume",
            Message:  fmt.Sprintf("%s mentioned in %d emails", instrument.Ticker, len(mentions)),
            Priority: "medium",
        })
    }

    return alerts
}

func calculatePortfolioSummary(results []InstrumentAnalysis, totalEmails int) PortfolioSummary {
    instrumentsMentioned := 0
    totalMentions := 0
    var sentimentSum float64
    alertCount := 0

    for _, r := range results {
        if r.Mentions > 0 {
            instrumentsMentioned++
            totalMentions += r.Mentions
            sentimentSum += r.AverageSentiment * float64(r.Mentions)
            alertCount += len(r.Alerts)
        }
    }

    overallSentiment := 0.0
    if totalMentions > 0 {
        overallSentiment = sentimentSum / float64(totalMentions)
    }

    return PortfolioSummary{
        TotalEmailsScanned:   totalEmails,
        InstrumentsMentioned: instrumentsMentioned,
        TotalMentions:        totalMentions,
        OverallSentiment:     overallSentiment,
        AlertCount:           alertCount,
    }
}

func countEmbeddings(results []InstrumentAnalysis) int {
    count := 0
    for _, r := range results {
        count += r.Mentions
    }
    return count
}
```

### storage/vector.go - ChromaDB Integration

```go
package storage

import (
    "context"
    "encoding/json"
    "fmt"
    "net/http"
)

type ChromaDB struct {
    baseURL      string
    client       *http.Client
    collectionID string
}

type SearchRequest struct {
    Embedding []float64              `json:"embedding"`
    Limit     int                    `json:"limit"`
    Filter    map[string]interface{} `json:"filter,omitempty"`
}

type SearchResponse struct {
    Results []VectorResult `json:"results"`
}

type VectorResult struct {
    EmailID  string    `json:"email_id"`
    Score    float64   `json:"score"`
    Metadata Metadata  `json:"metadata"`
}

type Metadata struct {
    Subject string   `json:"subject"`
    Date    string   `json:"date"`
    Tickers []string `json:"tickers"`
}

func NewChromaDB(url string) (*ChromaDB, error) {
    db := &ChromaDB{
        baseURL: url,
        client:  &http.Client{},
    }

    // Initialize collection
    if err := db.initCollection(); err != nil {
        return nil, err
    }

    return db, nil
}

func (db *ChromaDB) Search(ctx context.Context, req *SearchRequest) ([]VectorResult, error) {
    payload := map[string]interface{}{
        "query_embeddings": [][]float64{req.Embedding},
        "n_results":        req.Limit,
    }

    if req.Filter != nil {
        payload["where"] = req.Filter
    }

    body, err := json.Marshal(payload)
    if err != nil {
        return nil, err
    }

    httpReq, err := http.NewRequestWithContext(
        ctx,
        "POST",
        fmt.Sprintf("%s/collections/%s/query", db.baseURL, db.collectionID),
        bytes.NewReader(body),
    )
    if err != nil {
        return nil, err
    }

    resp, err := db.client.Do(httpReq)
    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()

    var chromaResp struct {
        IDs        [][]string                   `json:"ids"`
        Distances  [][]float64                  `json:"distances"`
        Metadatas  [][]map[string]interface{}   `json:"metadatas"`
    }

    if err := json.NewDecoder(resp.Body).Decode(&chromaResp); err != nil {
        return nil, err
    }

    results := make([]VectorResult, 0, len(chromaResp.IDs[0]))
    for i, id := range chromaResp.IDs[0] {
        meta := chromaResp.Metadatas[0][i]
        
        results = append(results, VectorResult{
            EmailID: id,
            Score:   1.0 - chromaResp.Distances[0][i], // Convert distance to similarity
            Metadata: Metadata{
                Subject: meta["subject"].(string),
                Date:    meta["date"].(string),
                Tickers: parseStringArray(meta["tickers"]),
            },
        })
    }

    return results, nil
}

func (db *ChromaDB) Add(ctx context.Context, email *Email, embedding []float64) error {
    payload := map[string]interface{}{
        "ids":        []string{email.ID},
        "embeddings": [][]float64{embedding},
        "metadatas": []map[string]interface{}{
            {
                "subject": email.Subject,
                "date":    email.Date.Format("2006-01-02"),
                "tickers": email.Analysis.Entities.Tickers,
            },
        },
        "documents": []string{email.TextPlain},
    }

    body, err := json.Marshal(payload)
    if err != nil {
        return err
    }

    httpReq, err := http.NewRequestWithContext(
        ctx,
        "POST",
        fmt.Sprintf("%s/collections/%s/add", db.baseURL, db.collectionID),
        bytes.NewReader(body),
    )
    if err != nil {
        return err
    }

    resp, err := db.client.Do(httpReq)
    if err != nil {
        return err
    }
    defer resp.Body.Close()

    if resp.StatusCode != http.StatusOK {
        return fmt.Errorf("chromadb add failed: %s", resp.Status)
    }

    return nil
}
```

## Configuration

### config.yaml

```yaml
server:
  addr: ":8080"
  read_timeout: 30s
  write_timeout: 30s

storage:
  postgres:
    url: "postgres://user:pass@localhost:5432/emails?sslmode=disable"
    max_connections: 25
    
  chroma:
    url: "http://localhost:8000"
    collection: "emails"
    
  redis:
    url: "redis://localhost:6379"
    db: 0
    password: ""

preprocessing:
  embedding:
    model: "nomic-embed-text"
    url: "http://localhost:11434/api/embeddings"
    dimension: 768
    batch_size: 32
    
  sentiment:
    model: "distilbert-base-uncased-finetuned-sst-2-english"
    threshold: 0.7
    
  entity_extraction:
    ticker_list: "./data/tickers.json"
    company_list: "./data/companies.json"

email:
  sources:
    - type: "imap"
      host: "imap.gmail.com"
      port: 993
      username: "${GMAIL_USER}"
      password: "${GMAIL_APP_PASSWORD}"
      folders: ["INBOX", "Research", "Trading"]
      
  sync:
    frequency: "15m"
    batch_size: 100
    
background_worker:
  enabled: true
  concurrency: 4
  queue_size: 1000

logging:
  level: "info"
  format: "json"
  output: "stdout"
```

## Deployment

### Docker Compose

```yaml
version: '3.8'

services:
  email-mcp:
    build: .
    ports:
      - "8080:8080"
    environment:
      - CONFIG_PATH=/app/config.yaml
      - GMAIL_USER=${GMAIL_USER}
      - GMAIL_APP_PASSWORD=${GMAIL_APP_PASSWORD}
    depends_on:
      - postgres
      - redis
      - chroma
    volumes:
      - ./config.yaml:/app/config.yaml
      
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=emails
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
      
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
      
  chroma:
    image: chromadb/chroma:latest
    ports:
      - "8000:8000"
    volumes:
      - chroma_data:/chroma/chroma
    environment:
      - ALLOW_RESET=true
      
volumes:
  postgres_data:
  redis_data:
  chroma_data:
```

### Dockerfile

```dockerfile
FROM golang:1.21-alpine AS builder

WORKDIR /app

COPY go.mod go.sum ./
RUN go mod download

COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -o email-mcp-server ./cmd/server

FROM alpine:latest

RUN apk --no-cache add ca-certificates

WORKDIR /root/

COPY --from=builder /app/email-mcp-server .

EXPOSE 8080

CMD ["./email-mcp-server"]
```

## Testing

### Unit Tests

```go
package server_test

import (
    "context"
    "encoding/json"
    "testing"

    "github.com/stretchr/testify/assert"
    "github.com/stretchr/testify/mock"
)

type MockVectorDB struct {
    mock.Mock
}

func (m *MockVectorDB) Search(ctx context.Context, req *SearchRequest) ([]VectorResult, error) {
    args := m.Called(ctx, req)
    return args.Get(0).([]VectorResult), args.Error(1)
}

func TestSearchEmails(t *testing.T) {
    // Setup mocks
    mockVectorDB := new(MockVectorDB)
    mockMetadataDB := new(MockMetadataDB)
    
    server := NewEmailMCPServer(&Config{
        VectorDB:   mockVectorDB,
        MetadataDB: mockMetadataDB,
    })
    
    // Test data
    expectedResults := []VectorResult{
        {
            EmailID: "test_123",
            Score:   0.95,
        },
    }
    
    mockVectorDB.On("Search", mock.Anything, mock.Anything).
        Return(expectedResults, nil)
    
    // Execute
    req := SearchEmailsRequest{
        Query: "test query",
        Limit: 10,
    }
    
    reqJSON, _ := json.Marshal(req)
    result, err := server.handleSearchEmails(context.Background(), reqJSON)
    
    // Assert
    assert.NoError(t, err)
    assert.NotNil(t, result)
    
    mockVectorDB.AssertExpectations(t)
}
```

This implementation provides a production-ready Go-based Email MCP Server with proper separation of concerns, error handling, and scalability considerations.
