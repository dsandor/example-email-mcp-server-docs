# Email MCP Server - System Diagrams

Visual representations of the Email MCP Server architecture, data flows, and interactions.

**See also:** [EMAIL_MCP_MULTI_TENANCY.md](EMAIL_MCP_MULTI_TENANCY.md) for multi-tenant architecture and data isolation diagrams.

## Table of Contents
1. [High-Level Architecture](#high-level-architecture)
2. [Component Interactions](#component-interactions)
3. [Data Flow Diagrams](#data-flow-diagrams)
4. [Storage Architecture](#storage-architecture)
5. [Trading Analyst Workflows](#trading-analyst-workflows)
6. [Deployment Topologies](#deployment-topologies)

---

## High-Level Architecture

### System Overview

```mermaid
graph TB
    subgraph "User Layer"
        Analyst[Trading Analyst]
        PM[Portfolio Manager]
        Research[Research Team]
    end
    
    subgraph "LLM Layer"
        Claude[Claude AI]
        GPT[GPT-4]
        Gemini[Gemini]
    end
    
    subgraph "MCP Layer"
        MCP[Email MCP Server<br/>11 Tools]
    end
    
    subgraph "Processing Layer"
        Preprocess[Preprocessor]
        Entities[Entity Extractor]
        Sentiment[Sentiment Analyzer]
        Embeddings[Embedding Generator]
    end
    
    subgraph "Storage Layer"
        Postgres[(PostgreSQL<br/>Metadata)]
        Chroma[(ChromaDB<br/>Vectors)]
        Redis[(Redis<br/>Cache)]
        S3[(S3<br/>Attachments)]
    end
    
    subgraph "Data Sources"
        Gmail[Gmail API]
        Exchange[Exchange/O365]
        IMAP[IMAP Server]
    end
    
    Analyst --> Claude
    PM --> GPT
    Research --> Gemini
    
    Claude --> MCP
    GPT --> MCP
    Gemini --> MCP
    
    MCP --> Preprocess
    Preprocess --> Entities
    Preprocess --> Sentiment
    Preprocess --> Embeddings
    
    MCP --> Postgres
    MCP --> Chroma
    MCP --> Redis
    MCP --> S3
    
    Preprocess --> Gmail
    Preprocess --> Exchange
    Preprocess --> IMAP
    
    style MCP fill:#fff4e1,stroke:#ff9800,stroke-width:3px
    style Claude fill:#e1f5ff
    style Postgres fill:#e1ffe1
    style Chroma fill:#f0e1ff
    style Redis fill:#ffe1e1
```

---

## Component Interactions

### MCP Tool Call Flow

```mermaid
sequenceDiagram
    autonumber
    
    participant User as Trading Analyst
    participant LLM as Claude
    participant MCP as MCP Server
    participant Cache as Redis Cache
    participant Meta as PostgreSQL
    participant Vec as ChromaDB
    participant Proc as Preprocessor
    
    User->>LLM: "What news about TSLA today?"
    
    LLM->>MCP: scan_portfolio_mentions({instruments: [TSLA]})
    
    MCP->>Cache: Check cache for "TSLA:2024-12-27"
    
    alt Cache Hit
        Cache-->>MCP: Cached results
        MCP-->>LLM: Return cached data
    else Cache Miss
        MCP->>Meta: Get emails for date range
        Meta-->>MCP: List of email IDs
        
        MCP->>Vec: Search for "TSLA" mentions
        Vec-->>MCP: Relevant email vectors
        
        loop For each email
            MCP->>Proc: Analyze sentiment for TSLA
            Proc-->>MCP: Sentiment score
        end
        
        MCP->>MCP: Aggregate results
        MCP->>Cache: Store results (TTL: 5min)
        MCP-->>LLM: Analysis results
    end
    
    LLM->>LLM: Generate response
    LLM-->>User: "TSLA had 5 mentions today...<br/>Average sentiment: 0.72 (positive)"
```

### Email Ingestion Flow

```mermaid
sequenceDiagram
    autonumber
    
    participant Email as Email Server
    participant Worker as Background Worker
    participant Preproc as Preprocessor
    participant Postgres as PostgreSQL
    participant Chroma as ChromaDB
    participant S3 as S3 Storage
    
    loop Every 15 minutes
        Worker->>Email: Fetch new emails
        Email-->>Worker: Batch of emails
        
        par Process in parallel
            Worker->>Preproc: Extract & clean text
            Worker->>Preproc: Extract entities
            Worker->>Preproc: Analyze sentiment
            Worker->>Preproc: Generate embeddings
        end
        
        Preproc-->>Worker: Processed email data
        
        par Store in parallel
            Worker->>Postgres: Store metadata + analysis
            Worker->>Chroma: Store vector embedding
            
            alt Has Attachments
                Worker->>S3: Upload attachments
            end
        end
        
        Worker->>Worker: Mark as processed
    end
```

---

## Data Flow Diagrams

### Search Request Flow

```mermaid
flowchart TB
    Start([User Query]) --> Parse{Parse Query Type}
    
    Parse -->|Semantic| Semantic[Semantic Search Path]
    Parse -->|Filtered| Filtered[Filtered Search Path]
    Parse -->|Hybrid| Hybrid[Hybrid Search Path]
    
    Semantic --> Embed1[Generate Query Embedding]
    Embed1 --> VecSearch1[Vector DB Search]
    VecSearch1 --> Enrich1[Enrich with Metadata]
    Enrich1 --> Return1([Return Results])
    
    Filtered --> MetaFilter[Apply Metadata Filters]
    MetaFilter --> DBQuery[SQL Query]
    DBQuery --> Return2([Return Results])
    
    Hybrid --> MetaFilter2[Apply Metadata Filters]
    MetaFilter2 --> GetIDs[Get Filtered Email IDs]
    GetIDs --> Embed2[Generate Query Embedding]
    Embed2 --> VecSearch2[Vector Search<br/>Within Filtered Set]
    VecSearch2 --> Enrich2[Enrich with Metadata]
    Enrich2 --> Rerank[Re-rank by<br/>Relevance + Recency]
    Rerank --> Return3([Return Results])
    
    style Semantic fill:#f0e1ff
    style Filtered fill:#e1ffe1
    style Hybrid fill:#fff4e1
```

### Daily Brief Generation Flow

```mermaid
flowchart TB
    Start([Start Daily Brief]) --> GetPort[Load Portfolio Config]
    GetPort --> DateRange[Set Date Range<br/>Last 24 hours]
    
    DateRange --> FetchEmails[Fetch All Emails<br/>in Date Range]
    
    FetchEmails --> ParallelScan{Scan Each<br/>Instrument}
    
    ParallelScan -->|Instrument 1| Scan1[Scan for TSLA]
    ParallelScan -->|Instrument 2| Scan2[Scan for NVDA]
    ParallelScan -->|Instrument N| ScanN[Scan for AAPL]
    
    Scan1 --> Analyze1[Analyze Sentiment<br/>Extract Data<br/>Categorize]
    Scan2 --> Analyze2[Analyze Sentiment<br/>Extract Data<br/>Categorize]
    ScanN --> AnalyzeN[Analyze Sentiment<br/>Extract Data<br/>Categorize]
    
    Analyze1 --> Aggregate[Aggregate Results]
    Analyze2 --> Aggregate
    AnalyzeN --> Aggregate
    
    Aggregate --> GenAlerts[Generate Alerts<br/>High/Med/Low Priority]
    GenAlerts --> Format[Format Brief<br/>Summary + Details]
    Format --> Cache[Cache Brief<br/>TTL: 1 hour]
    Cache --> Return([Return Brief])
    
    style ParallelScan fill:#e1f5ff
    style Aggregate fill:#fff4e1
```

---

## Storage Architecture

### Database Relationships

```mermaid
erDiagram
    EMAILS ||--o{ ENTITY_MENTIONS : contains
    EMAILS ||--o{ EMAIL_CATEGORIES : has
    EMAILS ||--o{ SENTIMENT_SCORES : has
    EMAILS ||--o{ ATTACHMENTS : has
    EMAILS }o--|| THREADS : belongs_to
    
    PORTFOLIOS ||--o{ PORTFOLIO_INSTRUMENTS : contains
    PORTFOLIO_INSTRUMENTS }o--o{ ENTITY_MENTIONS : references
    
    EMAILS {
        string email_id PK
        string thread_id FK
        string message_id UK
        string from_email
        string subject
        timestamp date
        text text_plain
        text text_html
        text cleaned_text
        boolean is_read
        boolean has_attachments
        timestamp indexed_at
    }
    
    ENTITY_MENTIONS {
        int mention_id PK
        string email_id FK
        string entity_type
        string entity_value
        text context
        float confidence
    }
    
    EMAIL_CATEGORIES {
        string email_id FK
        string category
        float confidence
    }
    
    SENTIMENT_SCORES {
        int score_id PK
        string email_id FK
        string entity
        float sentiment_score
        float confidence
    }
    
    ATTACHMENTS {
        string attachment_id PK
        string email_id FK
        string filename
        string content_type
        int size_bytes
        text extracted_text
    }
    
    PORTFOLIOS {
        string portfolio_id PK
        string name
        string owner
        timestamp created_at
    }
    
    PORTFOLIO_INSTRUMENTS {
        string portfolio_id FK
        string ticker
        string name
        jsonb aliases
        jsonb alert_keywords
    }
```

### Vector Database Structure

```mermaid
graph TB
    subgraph "ChromaDB Collection: emails"
        Doc1[Document 1<br/>email_abc123]
        Doc2[Document 2<br/>email_def456]
        DocN[Document N<br/>email_xyz789]
    end
    
    subgraph "Document Structure"
        ID[ID: email_abc123]
        Emb[Embedding<br/>[0.123, 0.456, ..., 0.789]<br/>768 dimensions]
        Meta[Metadata<br/>{subject, date, tickers, sentiment}]
        Text[Document Text<br/>Full email content]
    end
    
    Doc1 --> ID
    Doc1 --> Emb
    Doc1 --> Meta
    Doc1 --> Text
    
    Query[Query Vector] -.->|Cosine Similarity| Emb
    
    style Emb fill:#f0e1ff
    style Query fill:#ffe1e1
```

### Three-Tier Caching Strategy

```mermaid
graph LR
    Query[Query Request] --> L1{L1: In-Memory<br/>Recent queries}
    
    L1 -->|Hit| Return1[Return Cached]
    L1 -->|Miss| L2{L2: Redis<br/>Hot data}
    
    L2 -->|Hit| Store1[Store in L1]
    Store1 --> Return2[Return Cached]
    
    L2 -->|Miss| L3{L3: PostgreSQL<br/>Metadata}
    
    L3 -->|Hit| Store2[Store in L2 + L1]
    Store2 --> Return3[Return from DB]
    
    L3 -->|Miss| L4[L4: Vector Search<br/>ChromaDB]
    L4 --> Compute[Compute Results]
    Compute --> Store3[Store in L3 + L2 + L1]
    Store3 --> Return4[Return Results]
    
    style L1 fill:#ffe1e1
    style L2 fill:#ffe8e1
    style L3 fill:#fff4e1
    style L4 fill:#f0e1ff
```

---

## Trading Analyst Workflows

### Morning Briefing Workflow

```mermaid
stateDiagram-v2
    [*] --> CheckBrief: Analyst arrives (9:00 AM)
    
    CheckBrief --> BriefExists: get_daily_brief()
    
    BriefExists --> ReviewSummary: Brief cached from earlier
    BriefExists --> GenerateBrief: No brief yet
    
    GenerateBrief --> ScanEmails: Scan overnight emails
    ScanEmails --> AnalyzePortfolio: Match to portfolio
    AnalyzePortfolio --> GenerateAlerts: Check for alerts
    GenerateAlerts --> ReviewSummary
    
    ReviewSummary --> HighPriorityAlert: Found high-priority items
    ReviewSummary --> NoAlerts: All clear
    
    HighPriorityAlert --> DeepDive: Investigate details
    DeepDive --> ExtractData: extract_financial_data()
    ExtractData --> AnalyzeThread: analyze_email_thread()
    AnalyzeThread --> TakeAction: Make trading decision
    
    NoAlerts --> MonitorMarket: Continue monitoring
    TakeAction --> MonitorMarket
    
    MonitorMarket --> [*]
```

### Ad-hoc Research Workflow

```mermaid
flowchart TD
    Start([Analyst Question]) --> Type{Question Type}
    
    Type -->|General| Search[search_emails<br/>'AI chip demand']
    Type -->|Specific Company| Filter[filter_emails<br/>ticker=NVDA]
    Type -->|Thread Analysis| Thread[analyze_email_thread<br/>thread_id=xyz]
    
    Search --> ReviewResults1{Relevant<br/>Results?}
    Filter --> ReviewResults2{Relevant<br/>Results?}
    Thread --> ReviewResults3{Complete<br/>Analysis?}
    
    ReviewResults1 -->|Yes| ExtractData1[extract_financial_data]
    ReviewResults2 -->|Yes| ExtractData2[extract_financial_data]
    ReviewResults3 -->|Yes| Decision
    
    ReviewResults1 -->|No| Refine1[Refine Query]
    ReviewResults2 -->|No| Refine2[Add Filters]
    
    Refine1 --> Search
    Refine2 --> Filter
    
    ExtractData1 --> Decision[Make Investment<br/>Decision]
    ExtractData2 --> Decision
    
    Decision --> Document[Document in<br/>Research Notes]
    Document --> End([Complete])
    
    style Decision fill:#fff4e1
    style Document fill:#e1ffe1
```

### Real-time Monitoring Workflow

```mermaid
sequenceDiagram
    autonumber
    
    participant Market as Market Opens
    participant Email as Email Server
    participant MCP as MCP Server
    participant Analyst as Analyst
    participant Alert as Alert System
    
    Market->>Email: News arrives
    
    loop Every 5 minutes
        Email->>MCP: New emails detected
        MCP->>MCP: Process & index
        
        MCP->>MCP: scan_portfolio_mentions()
        
        alt High Priority Match
            MCP->>Alert: Trigger alert
            Alert->>Analyst: Slack/Email notification
            Analyst->>MCP: get_email_by_id()
            MCP-->>Analyst: Full email content
            Analyst->>Analyst: Review & decide
        else Normal Match
            MCP->>MCP: Add to brief
        else No Match
            MCP->>MCP: Store for later
        end
    end
    
    Note over Analyst: End of day
    Analyst->>MCP: get_daily_brief()
    MCP-->>Analyst: Comprehensive summary
```

---

## Deployment Topologies

### Small Deployment (1-10 Users)

```mermaid
graph TB
    subgraph "Single Server"
        MCP[MCP Server]
        PG[(PostgreSQL)]
        Redis[(Redis)]
        Chroma[(ChromaDB)]
    end
    
    Users[Users 1-10] --> MCP
    MCP --> PG
    MCP --> Redis
    MCP --> Chroma
    
    Email[Email Sources] --> MCP
    
    style MCP fill:#fff4e1
```

**Specs:**
- 1 server: 16GB RAM, 8 vCPUs
- Cost: ~$100/month
- Handles: 10K emails/day

### Medium Deployment (10-100 Users)

```mermaid
graph TB
    subgraph "Load Balanced"
        LB[Load Balancer]
        MCP1[MCP Server 1]
        MCP2[MCP Server 2]
        MCP3[MCP Server 3]
    end
    
    subgraph "Data Layer"
        PG[(PostgreSQL<br/>Primary)]
        PGR[(PostgreSQL<br/>Replica)]
        Redis[(Redis<br/>Cluster)]
        Chroma[(ChromaDB<br/>Distributed)]
    end
    
    subgraph "Workers"
        W1[Worker 1]
        W2[Worker 2]
        Queue[RabbitMQ]
    end
    
    Users[Users 10-100] --> LB
    LB --> MCP1
    LB --> MCP2
    LB --> MCP3
    
    MCP1 --> PG
    MCP2 --> PG
    MCP3 --> PG
    
    PG --> PGR
    
    MCP1 --> Redis
    MCP2 --> Redis
    MCP3 --> Redis
    
    MCP1 --> Chroma
    MCP2 --> Chroma
    MCP3 --> Chroma
    
    Email[Email Sources] --> Queue
    Queue --> W1
    Queue --> W2
    
    W1 --> PG
    W2 --> PG
    W1 --> Chroma
    W2 --> Chroma
    
    style LB fill:#e1f5ff
    style MCP1 fill:#fff4e1
    style MCP2 fill:#fff4e1
    style MCP3 fill:#fff4e1
```

**Specs:**
- 3 MCP servers: 16GB RAM each
- PostgreSQL: 32GB RAM
- Redis: 8GB RAM
- ChromaDB: 32GB RAM
- Cost: ~$1000/month
- Handles: 100K emails/day

### Large Deployment (100+ Users)

```mermaid
graph TB
    subgraph "Edge Layer"
        CDN[CloudFront CDN]
        WAF[WAF]
    end
    
    subgraph "API Layer - Auto-scaling"
        ALB[Application LB]
        MCP1[MCP Server 1]
        MCP2[MCP Server 2]
        MCPN[MCP Server N]
    end
    
    subgraph "Data Layer - Managed Services"
        RDS[(RDS PostgreSQL<br/>Multi-AZ)]
        ElastiCache[(ElastiCache<br/>Redis Cluster)]
        Pinecone[(Pinecone<br/>Vector DB)]
        S3[(S3<br/>Attachments)]
    end
    
    subgraph "Processing Layer - Auto-scaling"
        SQS[SQS Queue]
        Lambda1[Lambda Worker 1]
        Lambda2[Lambda Worker 2]
        LambdaN[Lambda Worker N]
    end
    
    subgraph "Monitoring"
        CloudWatch[CloudWatch]
        Datadog[Datadog]
    end
    
    Users[Users 100+] --> CDN
    CDN --> WAF
    WAF --> ALB
    
    ALB --> MCP1
    ALB --> MCP2
    ALB --> MCPN
    
    MCP1 --> RDS
    MCP2 --> RDS
    MCPN --> RDS
    
    MCP1 --> ElastiCache
    MCP2 --> ElastiCache
    MCPN --> ElastiCache
    
    MCP1 --> Pinecone
    MCP2 --> Pinecone
    MCPN --> Pinecone
    
    MCP1 --> S3
    MCP2 --> S3
    MCPN --> S3
    
    Email[Email Sources] --> SQS
    SQS --> Lambda1
    SQS --> Lambda2
    SQS --> LambdaN
    
    Lambda1 --> RDS
    Lambda2 --> RDS
    LambdaN --> RDS
    
    Lambda1 --> Pinecone
    Lambda2 --> Pinecone
    LambdaN --> Pinecone
    
    MCP1 --> CloudWatch
    MCP2 --> CloudWatch
    MCPN --> CloudWatch
    CloudWatch --> Datadog
    
    style ALB fill:#e1f5ff
    style MCP1 fill:#fff4e1
    style MCP2 fill:#fff4e1
    style MCPN fill:#fff4e1
```

**Specs:**
- Auto-scaling: 5-20 MCP servers
- RDS: db.r6g.2xlarge (64GB RAM)
- ElastiCache: 3-node cluster
- Pinecone: Enterprise plan
- Cost: ~$5000-10000/month
- Handles: 1M+ emails/day

---

## Performance Characteristics

### Latency Breakdown

```mermaid
gantt
    title Search Request Latency (p50)
    dateFormat X
    axisFormat %L ms
    
    section Hybrid Search
    Parse Query       :0, 2
    Cache Check       :2, 5
    Metadata Filter   :5, 15
    Generate Embedding:15, 30
    Vector Search     :30, 60
    Enrich Results    :60, 70
    Format Response   :70, 75
    
    section Semantic Only
    Parse Query       :0, 2
    Generate Embedding:2, 20
    Vector Search     :20, 60
    Enrich Results    :60, 70
    Format Response   :70, 75
```

### Throughput Characteristics

```mermaid
graph LR
    subgraph "Request Types"
        Simple[Simple Filter<br/>1000 req/s]
        Semantic[Semantic Search<br/>200 req/s]
        Hybrid[Hybrid Search<br/>150 req/s]
        Brief[Daily Brief<br/>10 req/s]
    end
    
    subgraph "Bottlenecks"
        CPU[CPU: Embedding Gen]
        Network[Network: Vector DB]
        DB[DB: Metadata Joins]
    end
    
    Simple -.->|Low| CPU
    Semantic -.->|High| CPU
    Hybrid -.->|Medium| CPU
    Brief -.->|Very High| CPU
    
    Semantic -.->|High| Network
    Hybrid -.->|High| Network
    
    Simple -.->|Medium| DB
    Hybrid -.->|High| DB
    
    style CPU fill:#ffe1e1
    style Network fill:#ffe8e1
    style DB fill:#fff4e1
```

---

## Security Architecture

```mermaid
graph TB
    subgraph "External"
        User[User]
        Email[Email Server]
    end
    
    subgraph "DMZ"
        WAF[Web Application<br/>Firewall]
        LB[Load Balancer]
    end
    
    subgraph "Application Tier - Private Subnet"
        MCP[MCP Server]
        Auth[OAuth2 Service]
    end
    
    subgraph "Data Tier - Private Subnet"
        PG[(PostgreSQL<br/>Encrypted)]
        Vec[(Vector DB<br/>Encrypted)]
        Cache[(Redis<br/>Auth)]
    end
    
    subgraph "Secrets"
        Vault[HashiCorp Vault<br/>Credentials]
        KMS[AWS KMS<br/>Encryption Keys]
    end
    
    User -->|HTTPS| WAF
    Email -->|OAuth2| Auth
    
    WAF --> LB
    LB -->|Internal TLS| MCP
    
    MCP --> Auth
    Auth --> Vault
    
    MCP -->|Encrypted| PG
    MCP -->|Encrypted| Vec
    MCP -->|TLS| Cache
    
    PG --> KMS
    Vec --> KMS
    
    style WAF fill:#ffe1e1
    style Auth fill:#e1f5ff
    style Vault fill:#fff4e1
    style KMS fill:#fff4e1
```

This comprehensive set of diagrams provides visual documentation for every major aspect of the Email MCP Server system.
