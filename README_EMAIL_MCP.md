# Email MCP Server - Documentation Index

Complete documentation for building an Email MCP (Model Context Protocol) server for LLM-powered email analysis and portfolio monitoring.

## 📚 Documentation Overview

### [EMAIL_MCP_MULTI_TENANCY.md](EMAIL_MCP_MULTI_TENANCY.md)
**Multi-tenancy and data isolation** - CRITICAL for production deployments

**Contents:**
- User authentication and context extraction
- Database schemas with user_id
- Ingestion process with user tagging
- Query-time filtering strategies
- Security checklist and best practices
- Testing data isolation
- Monitoring and auditing
- Collection strategy (single vs. per-user)

**Key Concepts:**
- Every email tagged with `user_id` during ingestion
- All queries MUST filter by `user_id`
- Row Level Security (RLS) in PostgreSQL
- Defense-in-depth verification
- Audit logging for compliance

**Use When:** Understanding how to support multiple users with data isolation

---

### [EMAIL_MCP_SERVER.md](EMAIL_MCP_SERVER.md)
**Main specification document** - Complete architectural design and requirements

**Contents:**
- System architecture with diagrams
- Why use vector databases
- Complete MCP tool specifications (11 tools)
- Data formats (JSON schemas)
- Preprocessing pipeline
- Database schemas (PostgreSQL + ChromaDB)
- Trading analyst use case walkthrough
- Performance optimization strategies
- Deployment architecture

**Key Sections:**
- ✅ Architecture diagrams (Mermaid)
- ✅ Tool catalog with JSON specs
- ✅ Email document format
- ✅ Portfolio configuration format
- ✅ Preprocessing steps with code examples
- ✅ Storage estimates and scaling

---

### [EMAIL_MCP_EXAMPLES.md](EMAIL_MCP_EXAMPLES.md)
**Detailed tool examples and usage patterns**

**Contents:**
- Complete tool catalog quick reference
- Detailed examples for each tool
- Request/response examples
- Vector DB vs traditional search decision matrix
- Entity recognition examples
- Categorization examples
- Sentiment analysis examples
- Performance benchmarks
- Scaling recommendations

**Key Examples:**
- `search_emails` - Semantic search with filters
- `scan_portfolio_mentions` - Daily portfolio scan
- `get_daily_brief` - Morning briefing generation
- `extract_financial_data` - Price targets, earnings dates
- `analyze_email_thread` - Thread analysis with decisions

**Use When:** Understanding how to use specific tools and what responses look like

---

### [EMAIL_MCP_GO_IMPLEMENTATION.md](EMAIL_MCP_GO_IMPLEMENTATION.md)
**Production-ready Go implementation**

**Contents:**
- Complete project structure
- Core server implementation (`main.go`, `server.go`, `tools.go`)
- Storage layer (PostgreSQL, ChromaDB, Redis)
- Processing layer (preprocessor, entities, sentiment)
- Configuration management
- Docker Compose deployment
- Unit tests

**Key Features:**
- ✅ Implements all 11 MCP tools
- ✅ ChromaDB integration for vector search
- ✅ PostgreSQL for metadata
- ✅ Redis caching layer
- ✅ Background worker for email ingestion
- ✅ Production deployment configs

**Use When:** Building or deploying the actual server

---

## 🎯 Quick Navigation by Use Case

### "I want to understand the system"
→ Start with [EMAIL_MCP_SERVER.md](EMAIL_MCP_SERVER.md)
- Read Architecture section
- Review the data flow diagram
- Understand why vector DB is needed

### "I want to see what tools are available"
→ Go to [EMAIL_MCP_SERVER.md](EMAIL_MCP_SERVER.md) → MCP Tools Specification
- Browse the 11 tool definitions
- See JSON schemas for each tool

### "I want to see example queries and responses"
→ Go to [EMAIL_MCP_EXAMPLES.md](EMAIL_MCP_EXAMPLES.md)
- See detailed request/response examples
- Understand real-world usage patterns

### "I want to build this"
→ Go to [EMAIL_MCP_GO_IMPLEMENTATION.md](EMAIL_MCP_GO_IMPLEMENTATION.md)
- Copy project structure
- Use provided Go code
- Deploy with Docker Compose

### "I'm a trading analyst"
→ Read Trading Analyst Use Case in [EMAIL_MCP_SERVER.md](EMAIL_MCP_SERVER.md)
- See daily workflow diagram
- Review example queries
- Understand portfolio monitoring

---

## 🔐 Multi-Tenancy & Data Isolation

**CRITICAL for production:** The Email MCP Server supports multiple users with strict data isolation:

1. **During Ingestion:** Every email is tagged with `user_id` from the email source configuration
2. **In Storage:** All databases (PostgreSQL, ChromaDB) store `user_id` with every record
3. **During Queries:** All queries MUST filter by `user_id` extracted from authentication token
4. **Verification:** Multiple layers verify user_id matches (defense in depth)

**User A can NEVER see User B's emails**, even though all data shares the same database infrastructure.

```
┌─────────────────────────────────────────────────────────────┐
│ Multi-Tenant Data Isolation                                 │
│                                                              │
│  Alice's Emails          Database           Bob's Emails    │
│  ┌──────────┐           ┌────────┐         ┌──────────┐    │
│  │ Gmail    │──────────>│ Tagged │<────────│ Exchange │    │
│  │          │ user_id:  │  with  │ user_id:│          │    │
│  │          │  alice    │ user_id│  bob    │          │    │
│  └──────────┘           └────────┘         └──────────┘    │
│                              │                              │
│                         ┌────▼────┐                         │
│                         │PostgreSQL│                        │
│                         │ChromaDB  │                        │
│                         └────┬────┘                         │
│                              │                              │
│  Alice queries         ┌─────▼─────┐        Bob queries    │
│  ┌──────────┐         │   Filter   │         ┌──────────┐  │
│  │Filter by │◄────────┤  by        │────────>│Filter by │  │
│  │user_id:  │         │ user_id    │         │user_id:  │  │
│  │  alice   │         └────────────┘         │  bob     │  │
│  └──────────┘                                 └──────────┘  │
│       │                                             │       │
│   Returns                                       Returns     │
│ Alice's emails                                Bob's emails  │
│    ONLY                                           ONLY      │
└─────────────────────────────────────────────────────────────┘
```

**See:** [EMAIL_MCP_MULTI_TENANCY.md](EMAIL_MCP_MULTI_TENANCY.md) for complete details on:
- Authentication and user context
- Database schemas with user_id
- Query-time filtering
- Security checklist
- Testing strategies

---

## 🛠️ MCP Tools Summary

| Tool | Purpose | Returns | Vector DB |
|------|---------|---------|-----------|
| `search_emails` | Semantic search | Relevant emails | ✅ |
| `filter_emails` | Metadata filtering | Filtered emails | ❌ |
| `get_email_by_id` | Retrieve specific email | Single email | ❌ |
| `scan_portfolio_mentions` | Find instrument mentions | Analysis by ticker | ✅ |
| `get_daily_brief` | Morning briefing | Structured summary | ✅ |
| `analyze_email_thread` | Thread analysis | Summary + decisions | ❌ |
| `extract_financial_data` | Extract prices/targets | Structured data | ❌ |
| `categorize_emails` | Auto-categorize | Categories | ✅ Optional |
| `list_attachments` | List attachments | Attachment metadata | ❌ |
| `extract_attachment_content` | Parse attachments | Extracted content | ❌ |
| `register_portfolio` | Setup monitoring | Portfolio ID | ❌ |

---

## 🏗️ System Components

### Data Storage

```
┌─────────────────┐
│  PostgreSQL     │ ← Email metadata, entities, sentiment
│  (Metadata DB)  │   Fast filtering, SQL queries
└─────────────────┘

┌─────────────────┐
│  ChromaDB       │ ← Vector embeddings
│  (Vector DB)    │   Semantic search
└─────────────────┘

┌─────────────────┐
│  Redis          │ ← Query cache, hot data
│  (Cache)        │   Low-latency reads
└─────────────────┘

┌─────────────────┐
│  S3             │ ← Email attachments
│  (Object Store) │   PDFs, spreadsheets
└─────────────────┘
```

### Processing Pipeline

```
Raw Email
    ↓
Extract Content (subject, body, attachments)
    ↓
Clean Text (remove HTML, signatures, quoted text)
    ↓
┌─────────────────────────────────────┐
│  Parallel Processing                │
│  ┌──────────┐  ┌──────────┐        │
│  │ Entities │  │ Topics   │        │
│  │ Extract  │  │ Detect   │        │
│  └──────────┘  └──────────┘        │
│  ┌──────────┐  ┌──────────┐        │
│  │Sentiment │  │Embedding │        │
│  │ Analyze  │  │ Generate │        │
│  └──────────┘  └──────────┘        │
└─────────────────────────────────────┘
    ↓
Store in Databases (Metadata + Vector)
    ↓
Indexed Email (ready for queries)
```

---

## 🚀 Getting Started

### 1. Development Setup

```bash
# Clone repository
git clone <repo-url>
cd email-mcp-server

# Install dependencies
go mod download

# Start dependencies (Docker)
docker-compose up -d postgres redis chroma

# Configure
cp config.example.yaml config.yaml
# Edit config.yaml with your settings

# Run server
go run cmd/server/main.go
```

### 2. Load Sample Data

```bash
# Using the Python scripts from the other project
python load_emails.py bank_emails.mbox --limit 100
```

### 3. Test the API

```bash
# Health check
curl http://localhost:8080/health

# Search emails
curl -X POST http://localhost:8080/tools \
  -H "Content-Type: application/json" \
  -d '{
    "tool": "search_emails",
    "arguments": {
      "query": "Tesla earnings",
      "limit": 5
    }
  }'
```

---

## 💡 Key Design Decisions

### Why Vector Database?

**Problem:** Traditional keyword search can't understand semantics
- "TSLA delivery numbers" vs "Tesla vehicle shipments" (same meaning)
- "bullish on tech" vs "optimistic technology outlook" (same sentiment)
- "chip shortage impact" (many phrasings, one concept)

**Solution:** Vector embeddings capture semantic meaning
- Convert text to 768-dimensional vectors
- Similar concepts have similar vectors
- Enables semantic search, not just keyword matching

### Why Hybrid Approach (Metadata + Vector)?

**Best of both worlds:**
1. **Metadata DB** - Fast exact matching (sender, date, labels)
2. **Vector DB** - Semantic understanding
3. **Combination** - Filter first, then semantic search

**Example:**
```
Query: "Find analyst reports from Morgan Stanley about AI chips this week"

Step 1 (Metadata): sender=morgan-stanley AND date=this_week
                   AND category=analyst_report
                   → 50 emails

Step 2 (Vector):   Semantic search "AI chips semiconductor"
                   within those 50 emails
                   → Top 5 most relevant
```

### Why Go for Implementation?

- **Performance:** Native concurrency, low latency
- **Deployment:** Single binary, easy containerization
- **Libraries:** Great ecosystem for APIs, databases
- **David's preference:** Aligns with your Golang expertise

---

## 📊 Expected Performance

| Operation | Latency (p50) | Latency (p99) | Throughput |
|-----------|---------------|---------------|------------|
| Metadata filter | 10ms | 50ms | 1000 req/s |
| Vector search | 50ms | 200ms | 200 req/s |
| Hybrid search | 75ms | 300ms | 150 req/s |
| Email indexing | 500ms | 2s | 20 emails/s |
| Daily brief | 2s | 5s | 10 briefs/s |

**Storage (per 100K emails):**
- Metadata: ~500MB
- Vectors: ~300MB  
- Attachments: Variable (10-50GB)
- **Total:** ~1GB (excluding attachments)

---

## 🎓 Learning Path

### Beginner
1. Read EMAIL_MCP_SERVER.md → Architecture + Tools
2. Review examples in EMAIL_MCP_EXAMPLES.md
3. Understand the trading analyst use case

### Intermediate
1. Study preprocessing pipeline
2. Understand vector DB vs traditional search
3. Review data formats and schemas

### Advanced
1. Implement in Go using EMAIL_MCP_GO_IMPLEMENTATION.md
2. Optimize performance (caching, batching)
3. Deploy to production with monitoring

---

## 🔗 Related Projects

This documentation complements the Python email analyzer scripts:
- `load_emails.py` - Load MBOX into ChromaDB
- `query_emails.py` - Query with Ollama
- `email_db.py` - Shared database functionality

**Key Difference:**
- **Python scripts:** Quick prototyping, local use
- **MCP Server:** Production service, multi-user, standardized protocol

---

## 📝 Next Steps

### Phase 1: MVP
- [ ] Implement basic search tools
- [ ] PostgreSQL metadata storage
- [ ] ChromaDB vector search
- [ ] Simple preprocessing

### Phase 2: Portfolio Features
- [ ] Portfolio monitoring
- [ ] Daily briefing generation
- [ ] Sentiment analysis
- [ ] Alert system

### Phase 3: Advanced Features
- [ ] Attachment processing
- [ ] Thread analysis
- [ ] Financial data extraction
- [ ] Multi-source integration

### Phase 4: Production
- [ ] Caching layer (Redis)
- [ ] Background workers
- [ ] Monitoring & logging
- [ ] Auto-scaling

---

## 📞 Support & Questions

**Architecture questions:** See EMAIL_MCP_SERVER.md
**Tool usage questions:** See EMAIL_MCP_EXAMPLES.md
**Implementation questions:** See EMAIL_MCP_GO_IMPLEMENTATION.md

**Common Issues:**
- Vector search slow? → Add metadata filters first
- Out of memory? → Reduce embedding dimensions or batch size
- Missing results? → Check date range filters
- Low relevance scores? → Adjust preprocessing or model

---

## 🎯 Success Metrics

### For Trading Analysts
- ✅ Daily brief generated in < 5 seconds
- ✅ 95%+ relevant emails in results
- ✅ Sentiment accuracy > 80%
- ✅ All portfolio instruments monitored
- ✅ Zero missed critical news

### For System
- ✅ < 100ms p50 search latency
- ✅ 99.9% uptime
- ✅ < 1 hour lag in email indexing
- ✅ Horizontal scalability
- ✅ < $100/month operating cost (small deployment)

---

**Last Updated:** December 2024  
**Version:** 1.0  
**Author:** Documentation for David's Email MCP Server Project
