# Email MCP Server Documentation

## Overview

An Email MCP (Model Context Protocol) Server that exposes email data and operations through standardized tools for LLM consumption. This enables natural language queries against email content, with special focus on financial/trading use cases.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        LLM[LLM System<br/>Claude/GPT]
        Client[MCP Client]
    end
    
    subgraph "MCP Server"
        Server[Email MCP Server]
        Tools[Tool Registry]
        
        subgraph "Core Components"
            EmailFetcher[Email Fetcher]
            Preprocessor[Email Preprocessor]
            VectorStore[Vector Database<br/>ChromaDB/Pinecone]
            Cache[Metadata Cache<br/>Redis/SQLite]
        end
        
        subgraph "Data Sources"
            IMAP[IMAP/Gmail API]
            MBOX[MBOX Files]
            Exchange[Exchange/O365]
        end
    end
    
    LLM -->|MCP Protocol| Client
    Client -->|Tool Calls| Server
    Server --> Tools
    Tools --> EmailFetcher
    Tools --> Preprocessor
    Tools --> VectorStore
    Tools --> Cache
    
    EmailFetcher --> IMAP
    EmailFetcher --> MBOX
    EmailFetcher --> Exchange
    
    style LLM fill:#e1f5ff
    style Server fill:#fff4e1
    style VectorStore fill:#f0e1ff
    style Cache fill:#e1ffe1
```

### Data Flow

```mermaid
sequenceDiagram
    participant LLM
    participant MCP as MCP Server
    participant VDB as Vector DB
    participant Cache
    participant Email as Email Source
    
    LLM->>MCP: search_emails("portfolio news")
    MCP->>Cache: Check metadata cache
    Cache-->>MCP: Return if cached
    
    alt Cache Miss
        MCP->>Email: Fetch recent emails
        Email-->>MCP: Raw email data
        MCP->>MCP: Preprocess emails
        MCP->>VDB: Generate embeddings
        MCP->>Cache: Store metadata
    end
    
    MCP->>VDB: Semantic search
    VDB-->>MCP: Relevant emails
    MCP->>MCP: Format results
    MCP-->>LLM: Return email data
    
    LLM->>LLM: Generate response
    LLM-->>User: Answer with context
```

## Why Vector Database?

### Use Cases Requiring Vector DB

1. **Semantic Search** - "Find emails about Tesla's earnings" (not just keyword "Tesla")
2. **Conceptual Queries** - "Any news about renewable energy companies?"
3. **Multi-topic Queries** - "Federal Reserve + inflation + tech stocks"
4. **Contextual Understanding** - "Emails discussing market volatility" (various phrasings)
5. **Portfolio Monitoring** - Daily scan for news matching instruments semantically

### When to Use Vector DB vs. Traditional Search

```mermaid
graph LR
    Query[Email Query] --> Decision{Query Type?}
    
    Decision -->|Exact Match| Traditional[Traditional Search<br/>sender:x@company.com<br/>subject: earnings]
    Decision -->|Semantic| Vector[Vector Search<br/>market sentiment<br/>portfolio impact]
    Decision -->|Hybrid| Both[Use Both<br/>Filter then search]
    
    Traditional --> Cache[Metadata Cache/DB]
    Vector --> VDB[Vector Database]
    Both --> Cache
    Both --> VDB
    
    style Vector fill:#f0e1ff
    style Traditional fill:#e1ffe1
    style Both fill:#fff4e1
```

**Recommendation:** Use **both** - metadata DB for filtering, vector DB for semantic search.

## MCP Tools Specification

### 1. Email Search & Retrieval Tools

#### `search_emails`
Semantic search across email content.

```json
{
  "name": "search_emails",
  "description": "Search emails using semantic/natural language queries",
  "parameters": {
    "query": {
      "type": "string",
      "description": "Natural language search query",
      "required": true
    },
    "limit": {
      "type": "integer",
      "description": "Maximum results to return",
      "default": 10
    },
    "date_range": {
      "type": "object",
      "properties": {
        "start": {"type": "string", "format": "date"},
        "end": {"type": "string", "format": "date"}
      }
    },
    "folders": {
      "type": "array",
      "items": {"type": "string"},
      "description": "Limit to specific folders/labels"
    },
    "include_attachments": {
      "type": "boolean",
      "default": false
    }
  }
}
```

**Example Usage:**
```json
{
  "query": "Tesla earnings report or stock analysis",
  "limit": 5,
  "date_range": {
    "start": "2024-12-01",
    "end": "2024-12-31"
  }
}
```

#### `get_email_by_id`
Retrieve specific email by ID.

```json
{
  "name": "get_email_by_id",
  "description": "Get complete email content by ID",
  "parameters": {
    "email_id": {
      "type": "string",
      "required": true
    },
    "include_raw": {
      "type": "boolean",
      "default": false,
      "description": "Include raw email headers"
    }
  }
}
```

#### `filter_emails`
Traditional metadata-based filtering.

```json
{
  "name": "filter_emails",
  "description": "Filter emails by metadata (sender, subject, date, etc.)",
  "parameters": {
    "sender": {"type": "string"},
    "subject_contains": {"type": "string"},
    "has_attachments": {"type": "boolean"},
    "date_range": {"type": "object"},
    "labels": {"type": "array"},
    "unread_only": {"type": "boolean"},
    "starred_only": {"type": "boolean"},
    "limit": {"type": "integer"}
  }
}
```

### 2. Portfolio/Watchlist Monitoring Tools

#### `scan_portfolio_mentions`
Scan emails for mentions of portfolio instruments.

```json
{
  "name": "scan_portfolio_mentions",
  "description": "Find emails mentioning portfolio instruments",
  "parameters": {
    "instruments": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "ticker": {"type": "string"},
          "name": {"type": "string"},
          "aliases": {"type": "array"}
        }
      },
      "required": true,
      "description": "List of instruments to monitor"
    },
    "date_range": {
      "type": "object",
      "description": "Time window to scan"
    },
    "sentiment_analysis": {
      "type": "boolean",
      "default": false,
      "description": "Include sentiment scoring"
    },
    "categorize": {
      "type": "boolean",
      "default": true,
      "description": "Categorize by news type"
    }
  }
}
```

**Example Usage:**
```json
{
  "instruments": [
    {
      "ticker": "TSLA",
      "name": "Tesla Inc",
      "aliases": ["Tesla", "TSLA", "Tesla Motors"]
    },
    {
      "ticker": "NVDA",
      "name": "NVIDIA Corporation",
      "aliases": ["NVIDIA", "Nvidia", "NVDA"]
    }
  ],
  "date_range": {
    "start": "2024-12-27",
    "end": "2024-12-27"
  },
  "sentiment_analysis": true
}
```

#### `get_daily_brief`
Get daily summary of relevant emails.

```json
{
  "name": "get_daily_brief",
  "description": "Generate daily brief of portfolio-relevant emails",
  "parameters": {
    "portfolio_id": {
      "type": "string",
      "description": "Reference to stored portfolio/watchlist"
    },
    "date": {
      "type": "string",
      "format": "date",
      "description": "Date for brief (default: today)"
    },
    "categories": {
      "type": "array",
      "items": {"type": "string"},
      "description": "News categories to include",
      "default": ["earnings", "analyst_reports", "market_news", "regulatory"]
    },
    "format": {
      "type": "string",
      "enum": ["summary", "detailed", "structured"],
      "default": "summary"
    }
  }
}
```

### 3. Analysis & Aggregation Tools

#### `analyze_email_thread`
Analyze email conversation threads.

```json
{
  "name": "analyze_email_thread",
  "description": "Analyze entire email thread/conversation",
  "parameters": {
    "thread_id": {
      "type": "string",
      "required": true
    },
    "analysis_type": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["summary", "participants", "timeline", "decisions", "action_items"]
      }
    }
  }
}
```

#### `extract_financial_data`
Extract financial data from emails.

```json
{
  "name": "extract_financial_data",
  "description": "Extract structured financial data from emails",
  "parameters": {
    "email_ids": {
      "type": "array",
      "items": {"type": "string"}
    },
    "data_types": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["prices", "volumes", "dates", "percentages", "currencies", "targets"]
      }
    }
  }
}
```

#### `categorize_emails`
Categorize emails by type/topic.

```json
{
  "name": "categorize_emails",
  "description": "Automatically categorize emails",
  "parameters": {
    "email_ids": {
      "type": "array",
      "items": {"type": "string"}
    },
    "categories": {
      "type": "array",
      "description": "Predefined categories or auto-detect",
      "default": "auto"
    },
    "confidence_threshold": {
      "type": "number",
      "minimum": 0,
      "maximum": 1,
      "default": 0.7
    }
  }
}
```

### 4. Attachment & Document Tools

#### `list_attachments`
List attachments across emails.

```json
{
  "name": "list_attachments",
  "description": "List attachments from emails",
  "parameters": {
    "email_ids": {"type": "array"},
    "file_types": {
      "type": "array",
      "items": {"type": "string"},
      "description": "Filter by file type (pdf, xlsx, csv, etc.)"
    }
  }
}
```

#### `extract_attachment_content`
Extract and parse attachment content.

```json
{
  "name": "extract_attachment_content",
  "description": "Extract text/data from attachments",
  "parameters": {
    "attachment_id": {
      "type": "string",
      "required": true
    },
    "parse_tables": {
      "type": "boolean",
      "default": true,
      "description": "Parse tables from PDFs/Excel"
    },
    "ocr": {
      "type": "boolean",
      "default": false,
      "description": "Apply OCR to images"
    }
  }
}
```

### 5. Management & Configuration Tools

#### `register_portfolio`
Register a portfolio/watchlist for monitoring.

```json
{
  "name": "register_portfolio",
  "description": "Register portfolio for automated monitoring",
  "parameters": {
    "name": {"type": "string", "required": true},
    "instruments": {"type": "array", "required": true},
    "alert_keywords": {"type": "array"},
    "alert_threshold": {"type": "number"}
  }
}
```

#### `configure_email_source`
Configure email data source.

```json
{
  "name": "configure_email_source",
  "description": "Configure email account/source",
  "parameters": {
    "source_type": {
      "type": "string",
      "enum": ["imap", "gmail_api", "exchange", "mbox"]
    },
    "credentials": {"type": "object"},
    "sync_frequency": {"type": "string"}
  }
}
```

## Multi-Tenancy & Data Isolation

**CRITICAL:** The Email MCP Server supports multiple users with strict data isolation. Every email is tagged with a `user_id` during ingestion, and all queries MUST filter by `user_id`.

See [EMAIL_MCP_MULTI_TENANCY.md](EMAIL_MCP_MULTI_TENANCY.md) for complete details on:
- Authentication and user context extraction
- Database schema with user_id
- Query-time filtering
- Security checklist
- Testing data isolation

**Key principle:** User A can NEVER see User B's emails, even though all data is stored in shared databases.

## Data Formats

### Email Document Format

```json
{
  "email_id": "msg_abc123xyz",
  "user_id": "alice@firm.com",
  "thread_id": "thread_xyz789",
  "message_id": "<unique@mail.server>",
  "metadata": {
    "from": {
      "email": "analyst@research.com",
      "name": "John Analyst"
    },
    "to": [
      {"email": "trader@firm.com", "name": "Trader"}
    ],
    "cc": [],
    "bcc": [],
    "subject": "TSLA Q4 Earnings Analysis",
    "date": "2024-12-27T09:15:00Z",
    "received_date": "2024-12-27T09:15:02Z",
    "labels": ["research", "earnings"],
    "folder": "inbox/research",
    "is_read": false,
    "is_starred": true,
    "has_attachments": true,
    "importance": "high"
  },
  "content": {
    "text_plain": "Full plain text body...",
    "text_html": "<html>...</html>",
    "cleaned_text": "Preprocessed text for embeddings...",
    "language": "en",
    "word_count": 450
  },
  "attachments": [
    {
      "attachment_id": "att_123",
      "filename": "TSLA_earnings_model.xlsx",
      "content_type": "application/vnd.ms-excel",
      "size_bytes": 524288,
      "extracted_text": "...",
      "extracted_tables": []
    }
  ],
  "analysis": {
    "entities": {
      "tickers": ["TSLA", "NVDA"],
      "companies": ["Tesla Inc", "NVIDIA"],
      "people": ["Elon Musk"],
      "dates": ["2024-01-24"],
      "currencies": ["$", "USD"],
      "amounts": [50000000000]
    },
    "topics": ["earnings", "revenue", "guidance"],
    "sentiment": {
      "overall": 0.75,
      "aspects": {
        "revenue": 0.8,
        "guidance": 0.6,
        "execution": 0.85
      }
    },
    "category": "analyst_report",
    "relevance_score": 0.92
  },
  "embeddings": {
    "subject_embedding": [0.123, 0.456, ...],  // 768-dim vector
    "body_embedding": [0.789, 0.012, ...],     // 768-dim vector
    "combined_embedding": [0.345, 0.678, ...]  // Primary search vector
  },
  "processing": {
    "indexed_at": "2024-12-27T09:16:00Z",
    "embedding_model": "nomic-embed-text",
    "preprocessor_version": "1.0.0"
  }
}
```

### Portfolio Configuration Format

```json
{
  "portfolio_id": "port_123",
  "name": "Tech Growth Portfolio",
  "owner": "trader@firm.com",
  "instruments": [
    {
      "ticker": "TSLA",
      "name": "Tesla Inc",
      "aliases": ["Tesla", "Tesla Motors", "TSLA"],
      "sector": "Automotive/Tech",
      "position_size": 1000,
      "alert_keywords": ["earnings", "delivery", "production", "Musk"],
      "sentiment_threshold": 0.3
    },
    {
      "ticker": "NVDA",
      "name": "NVIDIA Corporation",
      "aliases": ["NVIDIA", "Nvidia", "NVDA"],
      "sector": "Semiconductors",
      "position_size": 500,
      "alert_keywords": ["AI", "datacenter", "gaming", "Jensen"],
      "sentiment_threshold": 0.3
    }
  ],
  "monitoring": {
    "enabled": true,
    "frequency": "realtime",
    "alert_methods": ["email", "slack"],
    "briefing_schedule": "daily_9am"
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-12-27T00:00:00Z"
}
```

### Daily Brief Output Format

```json
{
  "brief_id": "brief_20241227",
  "date": "2024-12-27",
  "portfolio_id": "port_123",
  "summary": {
    "total_emails": 47,
    "relevant_emails": 12,
    "instruments_mentioned": ["TSLA", "NVDA", "AAPL"],
    "top_topics": ["earnings", "product_launch", "regulation"],
    "overall_sentiment": 0.65
  },
  "by_instrument": [
    {
      "ticker": "TSLA",
      "email_count": 8,
      "sentiment": 0.7,
      "key_topics": ["delivery_numbers", "china_sales", "cybertruck"],
      "highlights": [
        {
          "email_id": "msg_abc123",
          "subject": "TSLA December Delivery Beat",
          "from": "analyst@research.com",
          "date": "2024-12-27T08:30:00Z",
          "summary": "Tesla reported stronger than expected December deliveries...",
          "sentiment": 0.85,
          "relevance": 0.95,
          "key_points": [
            "Q4 deliveries: 485K vs 475K expected",
            "China sales up 20% MoM",
            "Cybertruck production ramping"
          ]
        }
      ],
      "attachments": [
        {
          "email_id": "msg_abc123",
          "filename": "TSLA_deliveries_detail.xlsx",
          "description": "Detailed delivery breakdown by region"
        }
      ]
    }
  ],
  "alerts": [
    {
      "priority": "high",
      "instrument": "TSLA",
      "type": "earnings_date",
      "message": "TSLA earnings call scheduled for Jan 24, 2025"
    }
  ],
  "generated_at": "2024-12-27T09:00:00Z"
}
```

## Preprocessing Pipeline

```mermaid
graph TB
    Start[Raw Email] --> Extract[Extract Content]
    Extract --> Clean[Clean HTML/Text]
    Clean --> Normalize[Normalize Text]
    
    Normalize --> Entity[Entity Extraction]
    Normalize --> Topic[Topic Detection]
    Normalize --> Sentiment[Sentiment Analysis]
    
    Entity --> Ticker[Ticker Recognition]
    Entity --> Company[Company Names]
    Entity --> Financial[Financial Data]
    
    Topic --> Category[Categorization]
    
    Normalize --> Embed[Generate Embeddings]
    
    Ticker --> Metadata[Metadata DB]
    Company --> Metadata
    Financial --> Metadata
    Category --> Metadata
    Sentiment --> Metadata
    
    Embed --> Vector[Vector DB]
    
    Metadata --> Index[Indexed Email]
    Vector --> Index
    
    style Extract fill:#e1f5ff
    style Embed fill:#f0e1ff
    style Vector fill:#f0e1ff
    style Metadata fill:#e1ffe1
```

### Preprocessing Steps

#### 1. Content Extraction
```python
def extract_email_content(raw_email):
    """Extract and clean email content"""
    return {
        'subject': extract_subject(raw_email),
        'from': parse_email_address(raw_email.from),
        'body_text': extract_text_body(raw_email),
        'body_html': extract_html_body(raw_email),
        'attachments': extract_attachments(raw_email),
        'headers': extract_headers(raw_email)
    }
```

#### 2. Text Cleaning
```python
def clean_text(text):
    """Clean and normalize text"""
    # Remove HTML tags
    text = strip_html(text)
    
    # Remove email signatures
    text = remove_signatures(text)
    
    # Remove quoted replies
    text = remove_quoted_text(text)
    
    # Normalize whitespace
    text = normalize_whitespace(text)
    
    # Remove URLs (or extract and store separately)
    urls = extract_urls(text)
    text = remove_urls(text)
    
    # Expand contractions
    text = expand_contractions(text)
    
    return text, urls
```

#### 3. Entity Extraction
```python
def extract_entities(text):
    """Extract financial entities"""
    return {
        'tickers': extract_tickers(text),  # $TSLA, TSLA, Tesla Inc
        'companies': extract_companies(text),  # Named entity recognition
        'people': extract_people(text),
        'dates': extract_dates(text),
        'currencies': extract_currencies(text),
        'amounts': extract_financial_amounts(text),
        'percentages': extract_percentages(text)
    }

def extract_tickers(text):
    """Extract stock tickers with context"""
    # Pattern matching: $TICKER, standalone TICKER (2-5 caps)
    # NLP context: "Tesla (TSLA)", "TSLA stock"
    # Validate against known ticker list
    pass
```

#### 4. Topic Detection & Categorization
```python
def categorize_email(text, subject):
    """Categorize email content"""
    categories = {
        'earnings': ['earnings', 'quarterly', 'results', 'EPS'],
        'analyst_report': ['rating', 'price target', 'recommendation'],
        'market_news': ['market', 'index', 'trading', 'volume'],
        'regulatory': ['SEC', 'filing', 'regulation', 'compliance'],
        'product': ['launch', 'product', 'announcement', 'release'],
        'management': ['CEO', 'executive', 'management', 'leadership'],
        'm_and_a': ['merger', 'acquisition', 'takeover', 'deal']
    }
    
    # Keyword matching + ML classification
    detected_categories = detect_categories(text, subject, categories)
    
    return detected_categories
```

#### 5. Sentiment Analysis
```python
def analyze_sentiment(text, entities):
    """Multi-level sentiment analysis"""
    return {
        'overall': sentiment_score(text),  # -1 to 1
        'aspects': {
            # Sentiment for each mentioned ticker/company
            entity: aspect_sentiment(text, entity)
            for entity in entities['tickers']
        },
        'confidence': sentiment_confidence(text)
    }
```

#### 6. Embedding Generation
```python
def generate_embeddings(email):
    """Generate vector embeddings"""
    # Prepare text for embedding
    subject_text = email['subject']
    body_text = email['content']['cleaned_text']
    
    # Generate separate embeddings
    subject_emb = embed_model.encode(subject_text)
    body_emb = embed_model.encode(body_text)
    
    # Combined embedding (weighted)
    combined_emb = (subject_emb * 0.3) + (body_emb * 0.7)
    
    return {
        'subject_embedding': subject_emb,
        'body_embedding': body_emb,
        'combined_embedding': combined_emb
    }
```

## Database Schema

### Metadata Database (PostgreSQL/SQLite)

```sql
-- Users and authentication
CREATE TABLE users (
    user_id VARCHAR(255) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    display_name VARCHAR(255),
    auth_provider VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW(),
    last_sync TIMESTAMP,
    
    INDEX idx_email(email)
);

-- Email sources per user
CREATE TABLE email_sources (
    source_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) REFERENCES users(user_id),
    source_type VARCHAR(50),
    credentials_encrypted TEXT,
    folders JSONB,
    sync_enabled BOOLEAN DEFAULT TRUE,
    
    INDEX idx_user(user_id)
);

-- Core email metadata
CREATE TABLE emails (
    email_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- MULTI-TENANCY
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
    
    -- Indexes for multi-tenancy
    UNIQUE(user_id, message_id),
    INDEX idx_user_date(user_id, date),
    INDEX idx_user_thread(user_id, thread_id),
    INDEX idx_user_from(user_id, from_email)
);

-- Enable Row Level Security (RLS)
ALTER TABLE emails ENABLE ROW LEVEL SECURITY;

CREATE POLICY user_isolation_policy ON emails
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::VARCHAR);

-- Entity mentions
CREATE TABLE entity_mentions (
    mention_id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- MULTI-TENANCY
    email_id VARCHAR(255) REFERENCES emails(email_id),
    entity_type VARCHAR(50),  -- ticker, company, person
    entity_value VARCHAR(255),
    context TEXT,
    confidence FLOAT,
    
    INDEX idx_user_entity(user_id, entity_type, entity_value),
    INDEX idx_email(email_id)
);

ALTER TABLE entity_mentions ENABLE ROW LEVEL SECURITY;
CREATE POLICY user_isolation_policy ON entity_mentions
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::VARCHAR);

-- Email categories
CREATE TABLE email_categories (
    email_id VARCHAR(255) REFERENCES emails(email_id),
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- MULTI-TENANCY
    category VARCHAR(100),
    confidence FLOAT,
    
    PRIMARY KEY (email_id, category),
    INDEX idx_user_category(user_id, category)
);

-- Sentiment scores
CREATE TABLE sentiment_scores (
    score_id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- MULTI-TENANCY
    email_id VARCHAR(255) REFERENCES emails(email_id),
    entity VARCHAR(255),  -- NULL for overall sentiment
    sentiment_score FLOAT,  -- -1 to 1
    confidence FLOAT,
    
    INDEX idx_user_email(user_id, email_id),
    INDEX idx_entity(entity)
);

-- Attachments
CREATE TABLE attachments (
    attachment_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- MULTI-TENANCY
    email_id VARCHAR(255) REFERENCES emails(email_id),
    filename VARCHAR(255),
    content_type VARCHAR(100),
    size_bytes INTEGER,
    extracted_text TEXT,
    
    INDEX idx_user_email(user_id, email_id)
);

-- Portfolios
CREATE TABLE portfolios (
    portfolio_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL REFERENCES users(user_id),  -- MULTI-TENANCY
    name VARCHAR(255),
    owner VARCHAR(255),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    
    INDEX idx_user(user_id)
);

ALTER TABLE portfolios ENABLE ROW LEVEL SECURITY;
CREATE POLICY user_isolation_policy ON portfolios
    FOR ALL
    USING (user_id = current_setting('app.current_user_id')::VARCHAR);

-- Portfolio instruments
CREATE TABLE portfolio_instruments (
    portfolio_id VARCHAR(255) REFERENCES portfolios(portfolio_id),
    ticker VARCHAR(20),
    name VARCHAR(255),
    aliases JSONB,
    alert_keywords JSONB,
    sentiment_threshold FLOAT,
    
    PRIMARY KEY (portfolio_id, ticker)
);
```

### Vector Database Schema (ChromaDB)

```python
# Collection schema - shared across all users with user_id filtering
collection_config = {
    "name": "emails",
    "metadata": {
        "description": "Multi-tenant email embeddings with user isolation",
        "embedding_model": "nomic-embed-text",
        "dimension": 768
    }
}

# Document structure with user_id for data isolation
document = {
    "id": "alice_msg_abc123",  # Prefix with user_id for uniqueness
    "embedding": [0.123, 0.456, ...],  # 768-dim vector
    "metadata": {
        "user_id": "alice@firm.com",  # CRITICAL: For data isolation
        "email_id": "msg_abc123",
        "subject": "TSLA Q4 Earnings",
        "from_email": "analyst@research.com",
        "date": "2024-12-27",
        "tickers": ["TSLA"],
        "category": "earnings",
        "sentiment": 0.75,
        "has_attachments": True
    },
    "document": "Subject: TSLA Q4 Earnings\n\nCleaned email body text..."
}

# Query with user_id filter - ALWAYS REQUIRED for multi-tenancy
query_result = collection.query(
    query_embeddings=[[0.123, 0.456, ...]],
    n_results=10,
    where={
        "user_id": "alice@firm.com"  # CRITICAL: Always filter by user
    }
)

# Alternative: Separate collections per user (better isolation)
def get_user_collection(user_id):
    """Get dedicated collection for user (optional approach)"""
    collection_name = f"emails_{sanitize_user_id(user_id)}"
    return chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"user_id": user_id}
    )
```

## Trading Analyst Use Case

### Daily Workflow

```mermaid
sequenceDiagram
    participant Analyst
    participant LLM
    participant MCP as Email MCP
    participant VDB as Vector DB
    participant Email as Email Server
    
    Note over Analyst: Morning routine (9:00 AM)
    
    Analyst->>LLM: "What's in my daily portfolio brief?"
    LLM->>MCP: get_daily_brief(portfolio_id="tech_portfolio")
    
    MCP->>Email: Fetch emails since last check
    Email-->>MCP: New emails
    
    MCP->>MCP: Process & analyze emails
    MCP->>VDB: Store embeddings
    
    MCP->>MCP: Match against portfolio instruments
    MCP->>MCP: Generate brief
    
    MCP-->>LLM: Structured brief data
    LLM-->>Analyst: "Here's your brief:<br/>- TSLA: 5 emails (positive sentiment)<br/>- NVDA: 3 emails (neutral)<br/>..."
    
    Note over Analyst: Follow-up questions
    
    Analyst->>LLM: "Show me the TSLA delivery numbers"
    LLM->>MCP: search_emails("TSLA delivery numbers")
    MCP->>VDB: Semantic search
    VDB-->>MCP: Relevant emails
    MCP-->>LLM: Email content
    LLM-->>Analyst: "According to this morning's email:<br/>Q4 deliveries: 485K..."
    
    Analyst->>LLM: "Any analyst upgrades/downgrades?"
    LLM->>MCP: filter_emails(category="analyst_report")
    MCP-->>LLM: Analyst reports
    LLM-->>Analyst: "2 reports:<br/>1. Morgan Stanley upgrade..."
    
    Analyst->>LLM: "Extract the price targets"
    LLM->>MCP: extract_financial_data(data_types=["targets"])
    MCP-->>LLM: Structured data
    LLM-->>Analyst: "Price targets:<br/>MS: $350<br/>GS: $325"
```

### Example Queries

```
Query 1: "What news came in overnight about my tech holdings?"
Tool Calls:
  1. scan_portfolio_mentions(instruments=tech_portfolio, date_range=last_24h)
  
Query 2: "Any negative news about Tesla?"
Tool Calls:
  1. search_emails(query="Tesla", date_range=last_week)
  2. filter results by sentiment < 0
  
Query 3: "Did any analyst change their rating on NVDA?"
Tool Calls:
  1. filter_emails(category="analyst_report", subject_contains="NVDA")
  2. extract_financial_data(data_types=["ratings", "targets"])
  
Query 4: "Summarize the Fed meeting discussion from economists"
Tool Calls:
  1. search_emails(query="Federal Reserve meeting", sender_domain="research.com")
  2. analyze_email_thread() for each relevant thread
  
Query 5: "Show me all earnings dates mentioned this week"
Tool Calls:
  1. filter_emails(date_range=this_week)
  2. extract_financial_data(data_types=["dates", "events"])
  3. Filter for "earnings" events
```

## Implementation Considerations

### Performance Optimization

```mermaid
graph LR
    subgraph "Caching Strategy"
        L1[L1: In-Memory<br/>Recent queries]
        L2[L2: Redis<br/>Hot data]
        L3[L3: Metadata DB<br/>All emails]
        L4[L4: Vector DB<br/>Embeddings]
    end
    
    Query[Query] --> L1
    L1 -->|Cache miss| L2
    L2 -->|Cache miss| L3
    L3 -->|Semantic search| L4
    
    style L1 fill:#ffe1e1
    style L2 fill:#ffe8e1
    style L3 fill:#fff4e1
    style L4 fill:#f0e1ff
```

### Preprocessing Schedule

- **Real-time**: High-priority senders (analysts, news services)
- **Batch (every 15 min)**: Regular inbox processing
- **Daily**: Full re-indexing of unprocessed emails
- **Weekly**: Embedding model updates, re-categorization

### Storage Estimates

For a trading analyst receiving ~200 emails/day:

```
Metadata DB:
  - 200 emails/day × 365 days = 73K emails/year
  - ~5KB per email record = 365MB/year
  
Vector DB:
  - 73K emails × 768 dimensions × 4 bytes = 224MB vectors/year
  - With metadata: ~500MB/year
  
Attachments:
  - Variable, but estimate 50MB/day = 18GB/year
  
Total: ~20GB/year (manageable on single server)
```

### Security Considerations

1. **Email Access**: OAuth2 for Gmail/Exchange, encrypted credentials
2. **Data at Rest**: Encrypt vector DB and metadata DB
3. **Access Control**: Portfolio-based permissions
4. **PII**: Scrub sensitive personal information
5. **Compliance**: SOC2, GDPR data handling

## MCP Server Implementation (Go)

```go
package main

import (
    "context"
    "github.com/anthropics/mcp-go/server"
)

type EmailMCPServer struct {
    vectorDB    VectorDatabase
    metadataDB  MetadataDatabase
    emailFetcher EmailFetcher
    preprocessor Preprocessor
}

func (s *EmailMCPServer) RegisterTools() {
    // Search tools
    server.RegisterTool("search_emails", s.searchEmails)
    server.RegisterTool("filter_emails", s.filterEmails)
    server.RegisterTool("get_email_by_id", s.getEmailByID)
    
    // Portfolio monitoring
    server.RegisterTool("scan_portfolio_mentions", s.scanPortfolioMentions)
    server.RegisterTool("get_daily_brief", s.getDailyBrief)
    
    // Analysis
    server.RegisterTool("analyze_email_thread", s.analyzeThread)
    server.RegisterTool("extract_financial_data", s.extractFinancialData)
    server.RegisterTool("categorize_emails", s.categorizeEmails)
    
    // Attachments
    server.RegisterTool("list_attachments", s.listAttachments)
    server.RegisterTool("extract_attachment_content", s.extractAttachment)
    
    // Management
    server.RegisterTool("register_portfolio", s.registerPortfolio)
    server.RegisterTool("configure_email_source", s.configureSource)
}

func (s *EmailMCPServer) searchEmails(ctx context.Context, params map[string]interface{}) (interface{}, error) {
    query := params["query"].(string)
    limit := params["limit"].(int)
    
    // Generate embedding for query
    queryEmbedding := s.preprocessor.GenerateEmbedding(query)
    
    // Search vector DB
    results := s.vectorDB.Search(queryEmbedding, limit)
    
    // Enrich with metadata
    emails := s.metadataDB.EnrichResults(results)
    
    return emails, nil
}

func (s *EmailMCPServer) scanPortfolioMentions(ctx context.Context, params map[string]interface{}) (interface{}, error) {
    instruments := params["instruments"].([]Instrument)
    dateRange := params["date_range"].(DateRange)
    
    // Build search queries for each instrument
    var allMentions []EmailMention
    
    for _, instrument := range instruments {
        // Search by ticker and aliases
        queries := append([]string{instrument.Ticker}, instrument.Aliases...)
        
        for _, query := range queries {
            emails := s.searchEmails(ctx, map[string]interface{}{
                "query": query,
                "date_range": dateRange,
            })
            
            // Analyze sentiment for this instrument
            for _, email := range emails.([]Email) {
                sentiment := s.preprocessor.AnalyzeSentiment(email.Content, instrument)
                
                allMentions = append(allMentions, EmailMention{
                    Email: email,
                    Instrument: instrument,
                    Sentiment: sentiment,
                })
            }
        }
    }
    
    return allMentions, nil
}
```

## Deployment Architecture

```mermaid
graph TB
    subgraph "Production Deployment"
        LB[Load Balancer]
        
        subgraph "MCP Servers (Auto-scaling)"
            MCP1[MCP Server 1]
            MCP2[MCP Server 2]
            MCP3[MCP Server N]
        end
        
        subgraph "Data Layer"
            PG[(PostgreSQL<br/>Metadata)]
            Redis[(Redis<br/>Cache)]
            Chroma[(ChromaDB<br/>Vectors)]
            S3[(S3<br/>Attachments)]
        end
        
        subgraph "Processing"
            Worker1[Background Worker 1]
            Worker2[Background Worker 2]
            Queue[Message Queue<br/>RabbitMQ]
        end
        
        Email[Email Sources] --> Queue
        Queue --> Worker1
        Queue --> Worker2
        
        Worker1 --> PG
        Worker1 --> Chroma
        Worker1 --> S3
        Worker2 --> PG
        Worker2 --> Chroma
        Worker2 --> S3
        
        LB --> MCP1
        LB --> MCP2
        LB --> MCP3
        
        MCP1 --> Redis
        MCP1 --> PG
        MCP1 --> Chroma
        MCP1 --> S3
        
        MCP2 --> Redis
        MCP2 --> PG
        MCP2 --> Chroma
        
        MCP3 --> Redis
        MCP3 --> PG
        MCP3 --> Chroma
    end
    
    style LB fill:#e1f5ff
    style PG fill:#e1ffe1
    style Chroma fill:#f0e1ff
    style Redis fill:#ffe1e1
```

## Next Steps

1. **Phase 1**: Core MCP server with basic search tools
2. **Phase 2**: Portfolio monitoring and daily briefing
3. **Phase 3**: Advanced analysis (sentiment, entity extraction)
4. **Phase 4**: Attachment processing and financial data extraction
5. **Phase 5**: Multi-source integration (Slack, Teams, etc.)
