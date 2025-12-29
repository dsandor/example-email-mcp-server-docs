# Email MCP Server - Tool Examples & Usage

## Complete Tool Catalog

### Quick Reference

| Tool | Use Case | Requires Vector DB |
|------|----------|-------------------|
| `search_emails` | Semantic search | ✅ Yes |
| `filter_emails` | Metadata filtering | ❌ No |
| `get_email_by_id` | Retrieve specific email | ❌ No |
| `scan_portfolio_mentions` | Find instrument mentions | ✅ Yes |
| `get_daily_brief` | Morning briefing | ✅ Yes |
| `analyze_email_thread` | Thread analysis | ❌ No |
| `extract_financial_data` | Extract structured data | ❌ No |
| `categorize_emails` | Auto-categorize | ✅ Optional |
| `list_attachments` | Find attachments | ❌ No |
| `extract_attachment_content` | Parse attachments | ❌ No |
| `register_portfolio` | Setup monitoring | ❌ No |

## Detailed Tool Examples

### 1. search_emails

**Scenario**: Trading analyst wants to find emails about chip shortage affecting auto manufacturers.

```json
{
  "tool": "search_emails",
  "arguments": {
    "query": "semiconductor chip shortage automotive industry supply chain",
    "limit": 10,
    "date_range": {
      "start": "2024-12-01",
      "end": "2024-12-27"
    },
    "folders": ["inbox", "research"],
    "include_attachments": true
  }
}
```

**Response**:
```json
{
  "results": [
    {
      "email_id": "msg_001",
      "subject": "Auto Sector Update: Chip Supply Constraints Easing",
      "from": "auto.analyst@research.com",
      "date": "2024-12-20T14:30:00Z",
      "relevance_score": 0.95,
      "snippet": "Major automotive manufacturers report improving semiconductor availability...",
      "tickers_mentioned": ["TSLA", "F", "GM", "NVDA"],
      "sentiment": 0.6,
      "has_attachments": true,
      "attachment_count": 2
    },
    {
      "email_id": "msg_002",
      "subject": "TSMC Production Ramp Benefits Auto Chip Supply",
      "from": "semiconductor@analysis.com",
      "date": "2024-12-18T09:15:00Z",
      "relevance_score": 0.92,
      "snippet": "Taiwan Semiconductor's expanded capacity is alleviating automotive chip shortages...",
      "tickers_mentioned": ["TSM", "ASML"],
      "sentiment": 0.75,
      "has_attachments": false
    }
  ],
  "total_found": 8,
  "query_metadata": {
    "search_type": "semantic",
    "embedding_model": "nomic-embed-text",
    "search_time_ms": 45
  }
}
```

### 2. scan_portfolio_mentions

**Scenario**: Daily morning scan for portfolio mentions.

```json
{
  "tool": "scan_portfolio_mentions",
  "arguments": {
    "instruments": [
      {
        "ticker": "TSLA",
        "name": "Tesla Inc",
        "aliases": ["Tesla", "Tesla Motors", "TSLA", "Elon Musk's company"]
      },
      {
        "ticker": "NVDA",
        "name": "NVIDIA Corporation",
        "aliases": ["NVIDIA", "Nvidia", "NVDA", "Jensen Huang's company"]
      },
      {
        "ticker": "AAPL",
        "name": "Apple Inc",
        "aliases": ["Apple", "AAPL", "iPhone maker", "Tim Cook's company"]
      }
    ],
    "date_range": {
      "start": "2024-12-27T00:00:00Z",
      "end": "2024-12-27T23:59:59Z"
    },
    "sentiment_analysis": true,
    "categorize": true
  }
}
```

**Response**:
```json
{
  "scan_date": "2024-12-27",
  "portfolio_summary": {
    "total_emails_scanned": 247,
    "instruments_mentioned": 3,
    "total_mentions": 15,
    "overall_sentiment": 0.58,
    "alert_count": 2
  },
  "by_instrument": [
    {
      "ticker": "TSLA",
      "mentions": 8,
      "average_sentiment": 0.72,
      "sentiment_trend": "positive",
      "categories": {
        "delivery_numbers": 4,
        "analyst_report": 2,
        "product_news": 2
      },
      "emails": [
        {
          "email_id": "msg_tesla_001",
          "subject": "TSLA Q4 Deliveries Beat Expectations",
          "from": "morning.brief@trading.com",
          "date": "2024-12-27T07:30:00Z",
          "sentiment": 0.85,
          "category": "delivery_numbers",
          "key_mentions": [
            {
              "context": "Tesla delivered 485,000 vehicles in Q4, beating consensus of 475,000",
              "sentiment": 0.9,
              "importance": "high"
            }
          ],
          "extracted_data": {
            "numbers": [
              {"value": 485000, "unit": "vehicles", "period": "Q4"},
              {"value": 475000, "unit": "vehicles", "type": "consensus"}
            ]
          }
        }
      ],
      "alerts": [
        {
          "type": "significant_sentiment_change",
          "message": "Sentiment improved from 0.45 (yesterday) to 0.72 (today)",
          "priority": "medium"
        }
      ]
    },
    {
      "ticker": "NVDA",
      "mentions": 5,
      "average_sentiment": 0.55,
      "sentiment_trend": "neutral",
      "categories": {
        "market_news": 3,
        "analyst_report": 2
      },
      "emails": [
        {
          "email_id": "msg_nvda_001",
          "subject": "AI Chip Demand Outlook 2025",
          "from": "tech.research@bank.com",
          "date": "2024-12-27T09:00:00Z",
          "sentiment": 0.65,
          "category": "analyst_report",
          "key_mentions": [
            {
              "context": "NVIDIA expected to maintain AI chip dominance through 2025",
              "sentiment": 0.7,
              "importance": "medium"
            }
          ]
        }
      ]
    }
  ],
  "processing_metadata": {
    "scan_time_ms": 1250,
    "emails_processed": 247,
    "embeddings_generated": 15
  }
}
```

### 3. get_daily_brief

**Scenario**: Generate comprehensive morning briefing.

```json
{
  "tool": "get_daily_brief",
  "arguments": {
    "portfolio_id": "tech_growth_portfolio",
    "date": "2024-12-27",
    "categories": [
      "earnings",
      "analyst_reports",
      "market_news",
      "regulatory",
      "product_announcements"
    ],
    "format": "detailed"
  }
}
```

**Response**:
```json
{
  "brief_id": "brief_tech_growth_20241227",
  "portfolio": {
    "id": "tech_growth_portfolio",
    "name": "Tech Growth Portfolio",
    "instrument_count": 15
  },
  "date": "2024-12-27",
  "executive_summary": {
    "total_emails": 247,
    "relevant_emails": 23,
    "instruments_with_mentions": 8,
    "overall_market_sentiment": 0.62,
    "key_themes": [
      "AI infrastructure spending",
      "Year-end tech rallies",
      "Semiconductor supply improvements"
    ],
    "alerts": [
      {
        "priority": "high",
        "message": "TSLA delivery numbers significantly beat expectations",
        "impact": "positive"
      },
      {
        "priority": "medium",
        "message": "Fed minutes released - tech sentiment neutral",
        "impact": "neutral"
      }
    ]
  },
  "by_category": {
    "earnings": {
      "count": 3,
      "highlights": [
        {
          "ticker": "TSLA",
          "title": "Q4 Delivery Beat",
          "summary": "485K units vs 475K consensus",
          "sentiment": 0.85,
          "source_emails": ["msg_001", "msg_002", "msg_003"]
        }
      ]
    },
    "analyst_reports": {
      "count": 8,
      "upgrades": 3,
      "downgrades": 0,
      "highlights": [
        {
          "ticker": "NVDA",
          "analyst": "Morgan Stanley",
          "action": "upgrade",
          "old_rating": "equal-weight",
          "new_rating": "overweight",
          "old_target": 140,
          "new_target": 160,
          "source_email": "msg_004"
        }
      ]
    },
    "market_news": {
      "count": 9,
      "key_stories": [
        {
          "title": "Tech Sector Leads Year-End Rally",
          "tickers_affected": ["AAPL", "MSFT", "GOOGL", "META"],
          "sentiment": 0.7,
          "source_emails": ["msg_005", "msg_006"]
        }
      ]
    }
  },
  "by_instrument": [
    {
      "ticker": "TSLA",
      "company": "Tesla Inc",
      "mention_count": 8,
      "sentiment": 0.72,
      "price_targets": [
        {"analyst": "Morgan Stanley", "target": 350, "date": "2024-12-27"},
        {"analyst": "Goldman Sachs", "target": 325, "date": "2024-12-26"}
      ],
      "key_developments": [
        "Q4 deliveries beat by 2%",
        "Cybertruck production ramping faster than expected",
        "China sales up 20% MoM"
      ],
      "top_emails": [
        {
          "email_id": "msg_001",
          "subject": "TSLA Q4 Deliveries Beat",
          "priority": "high",
          "summary": "Detailed breakdown of delivery numbers...",
          "has_attachments": true
        }
      ]
    }
  ],
  "attachments_summary": {
    "total_attachments": 12,
    "by_type": {
      "pdf": 7,
      "xlsx": 4,
      "pptx": 1
    },
    "notable_attachments": [
      {
        "filename": "TSLA_Q4_Delivery_Analysis.pdf",
        "email_id": "msg_001",
        "description": "Detailed regional breakdown",
        "size_mb": 2.3
      }
    ]
  },
  "recommended_actions": [
    "Review TSLA delivery details in attached PDF",
    "Read NVDA upgrade rationale from Morgan Stanley",
    "Check Fed minutes impact on tech valuations"
  ],
  "generated_at": "2024-12-27T09:00:00Z",
  "processing_time_ms": 2150
}
```

### 4. extract_financial_data

**Scenario**: Extract all price targets from analyst emails.

```json
{
  "tool": "extract_financial_data",
  "arguments": {
    "email_ids": ["msg_004", "msg_007", "msg_009"],
    "data_types": ["prices", "targets", "dates", "percentages", "currencies"]
  }
}
```

**Response**:
```json
{
  "extraction_results": [
    {
      "email_id": "msg_004",
      "subject": "NVDA Upgrade - Morgan Stanley",
      "extracted_data": {
        "price_targets": [
          {
            "ticker": "NVDA",
            "target": 160,
            "currency": "USD",
            "timeframe": "12-month",
            "analyst": "Morgan Stanley",
            "context": "raising price target to $160 from $140"
          }
        ],
        "prices": [
          {
            "ticker": "NVDA",
            "price": 145.23,
            "currency": "USD",
            "type": "current",
            "context": "trading at $145.23"
          }
        ],
        "percentages": [
          {
            "value": 10,
            "context": "implies 10% upside from current levels",
            "type": "upside"
          }
        ],
        "dates": [
          {
            "date": "2025-12-31",
            "context": "12-month target",
            "type": "target_date"
          }
        ]
      }
    },
    {
      "email_id": "msg_007",
      "subject": "Q1 2025 Earnings Preview",
      "extracted_data": {
        "dates": [
          {
            "date": "2025-01-24",
            "context": "TSLA earnings call scheduled for January 24",
            "type": "earnings_date"
          },
          {
            "date": "2025-01-30",
            "context": "AAPL reports January 30",
            "type": "earnings_date"
          }
        ],
        "prices": [
          {
            "ticker": "TSLA",
            "price": 450,
            "currency": "USD",
            "type": "consensus_eps",
            "context": "consensus EPS of $4.50"
          }
        ]
      }
    }
  ],
  "summary": {
    "total_price_targets": 1,
    "total_dates": 3,
    "total_prices": 2,
    "total_percentages": 1,
    "tickers_mentioned": ["NVDA", "TSLA", "AAPL"]
  }
}
```

### 5. analyze_email_thread

**Scenario**: Analyze a discussion thread about merger rumors.

```json
{
  "tool": "analyze_email_thread",
  "arguments": {
    "thread_id": "thread_merger_discussion",
    "analysis_type": ["summary", "participants", "timeline", "decisions", "action_items"]
  }
}
```

**Response**:
```json
{
  "thread_id": "thread_merger_discussion",
  "subject": "RE: Potential NVDA Acquisition Rumors",
  "email_count": 7,
  "date_range": {
    "start": "2024-12-20T08:00:00Z",
    "end": "2024-12-27T16:30:00Z"
  },
  "participants": [
    {
      "email": "senior.analyst@firm.com",
      "name": "Senior Analyst",
      "message_count": 3,
      "role": "initiator"
    },
    {
      "email": "portfolio.manager@firm.com",
      "name": "Portfolio Manager",
      "message_count": 2,
      "role": "decision_maker"
    },
    {
      "email": "research@firm.com",
      "name": "Research Team",
      "message_count": 2,
      "role": "contributor"
    }
  ],
  "summary": {
    "main_topic": "Evaluating NVDA acquisition rumors impact on position",
    "key_points": [
      "Bloomberg reported potential acquisition interest from major tech companies",
      "Team discussed regulatory hurdles and probability",
      "Decision to maintain position with slight increase in monitoring",
      "Request for legal team input on antitrust implications"
    ],
    "sentiment_evolution": [
      {"date": "2024-12-20", "sentiment": 0.3, "note": "Initial skepticism"},
      {"date": "2024-12-23", "sentiment": 0.5, "note": "More sources confirm"},
      {"date": "2024-12-27", "sentiment": 0.45, "note": "Cautious optimism"}
    ]
  },
  "timeline": [
    {
      "date": "2024-12-20T08:00:00Z",
      "from": "senior.analyst@firm.com",
      "type": "initial",
      "summary": "Flagged Bloomberg rumor about NVDA acquisition interest"
    },
    {
      "date": "2024-12-20T14:30:00Z",
      "from": "research@firm.com",
      "type": "analysis",
      "summary": "Provided historical M&A comparables and regulatory analysis"
    },
    {
      "date": "2024-12-23T09:15:00Z",
      "from": "portfolio.manager@firm.com",
      "type": "decision",
      "summary": "Decided to maintain position, increase monitoring frequency"
    }
  ],
  "decisions": [
    {
      "decision": "Maintain current NVDA position",
      "rationale": "Low probability of deal, strong standalone story",
      "decided_by": "portfolio.manager@firm.com",
      "date": "2024-12-23T09:15:00Z"
    },
    {
      "decision": "Increase monitoring to daily",
      "rationale": "Situation developing, need closer watch",
      "decided_by": "portfolio.manager@firm.com",
      "date": "2024-12-23T09:15:00Z"
    }
  ],
  "action_items": [
    {
      "action": "Contact legal team for antitrust assessment",
      "assigned_to": "senior.analyst@firm.com",
      "due_date": "2024-12-30",
      "status": "pending"
    },
    {
      "action": "Set up daily Bloomberg alerts for NVDA M&A keywords",
      "assigned_to": "research@firm.com",
      "due_date": "2024-12-21",
      "status": "completed"
    }
  ],
  "related_emails": [
    "msg_nvda_001",
    "msg_nvda_002",
    "msg_nvda_003"
  ]
}
```

## Vector Database vs Traditional Search

### Decision Matrix

```
Use Vector DB when:
✅ Semantic/conceptual queries ("bearish sentiment on tech")
✅ Multi-language support needed
✅ Finding similar emails ("find emails like this one")
✅ Topic-based search ("renewable energy opportunities")
✅ Fuzzy matching (company names, misspellings)
✅ Cross-lingual search (English query, Chinese email content)

Use Traditional Search when:
✅ Exact matches (email addresses, specific dates)
✅ Structured filters (sender, date range, has attachments)
✅ Boolean queries (AND, OR, NOT)
✅ Performance critical (< 10ms response)
✅ Simple keyword matching

Use BOTH (Hybrid) when:
✅ Filter first, then semantic search
✅ "Find analyst reports from Morgan Stanley about AI chips"
   - Filter: sender=morgan-stanley, category=analyst_report
   - Vector: semantic search "AI chips semiconductor analysis"
```

### Implementation Pattern

```mermaid
graph TB
    Query[User Query] --> Parse[Query Parser]
    
    Parse --> HasFilters{Has Metadata<br/>Filters?}
    
    HasFilters -->|Yes| Metadata[Metadata DB Filter]
    HasFilters -->|No| Vector[Vector DB Search]
    
    Metadata --> EmailIDs[Filtered Email IDs]
    EmailIDs --> Vector2[Vector Search<br/>Within Subset]
    
    Vector --> Results[Results]
    Vector2 --> Results
    
    Results --> Rank[Re-rank by<br/>Relevance + Recency]
    Rank --> Return[Return to User]
    
    style Parse fill:#e1f5ff
    style Metadata fill:#e1ffe1
    style Vector fill:#f0e1ff
    style Vector2 fill:#f0e1ff
```

### Example: Hybrid Search

```python
def hybrid_search(query_params):
    """
    Implement hybrid search combining metadata and vector search
    """
    # Step 1: Apply metadata filters
    filtered_ids = None
    if has_metadata_filters(query_params):
        filtered_ids = metadata_db.filter(
            sender=query_params.get('sender'),
            date_range=query_params.get('date_range'),
            categories=query_params.get('categories'),
            has_attachments=query_params.get('has_attachments')
        )
        
        if not filtered_ids:
            return []  # No emails match filters
    
    # Step 2: Semantic search
    query_embedding = generate_embedding(query_params['query'])
    
    if filtered_ids:
        # Search only within filtered subset
        vector_results = vector_db.search(
            embedding=query_embedding,
            filter={'email_id': {'$in': filtered_ids}},
            limit=query_params.get('limit', 10)
        )
    else:
        # Search all emails
        vector_results = vector_db.search(
            embedding=query_embedding,
            limit=query_params.get('limit', 10)
        )
    
    # Step 3: Re-rank by combined score
    results = []
    for result in vector_results:
        # Combine vector similarity with recency
        recency_score = calculate_recency_score(result.date)
        final_score = (result.similarity * 0.7) + (recency_score * 0.3)
        
        results.append({
            **result,
            'final_score': final_score
        })
    
    # Sort by final score
    results.sort(key=lambda x: x['final_score'], reverse=True)
    
    return results
```

## Preprocessing Pipeline Details

### Entity Recognition Examples

```python
# Input email text
text = """
Tesla (TSLA) reported Q4 deliveries of 485,000 vehicles, beating 
analyst consensus of 475,000. The stock rose 7.5% to $245 in 
after-hours trading. CEO Elon Musk announced on X that Cybertruck 
production reached 5,000 units per week.
"""

# Expected entity extraction
entities = {
    "tickers": [
        {
            "symbol": "TSLA",
            "name": "Tesla",
            "context": "Tesla (TSLA) reported",
            "confidence": 0.99
        }
    ],
    "companies": [
        {
            "name": "Tesla",
            "canonical_name": "Tesla Inc",
            "confidence": 0.98
        }
    ],
    "people": [
        {
            "name": "Elon Musk",
            "role": "CEO",
            "company": "Tesla",
            "confidence": 0.95
        }
    ],
    "financial_metrics": [
        {
            "type": "deliveries",
            "value": 485000,
            "unit": "vehicles",
            "period": "Q4",
            "beat_type": "above_consensus",
            "consensus": 475000
        },
        {
            "type": "stock_price",
            "value": 245,
            "currency": "USD",
            "change_percent": 7.5,
            "session": "after_hours"
        },
        {
            "type": "production",
            "value": 5000,
            "unit": "units per week",
            "product": "Cybertruck"
        }
    ],
    "products": [
        {
            "name": "Cybertruck",
            "company": "Tesla",
            "metric": "production",
            "value": 5000
        }
    ],
    "dates": [
        {
            "period": "Q4",
            "type": "quarter",
            "context": "deliveries"
        }
    ]
}
```

### Categorization Examples

```python
# Example 1: Earnings Email
subject = "NVDA Q3 Earnings Beat - Data Center Revenue Surges"
body = """
NVIDIA reported Q3 earnings that significantly exceeded expectations,
driven by strong data center demand for AI chips...
"""

category_scores = {
    "earnings": 0.95,           # High confidence
    "analyst_report": 0.05,
    "product_news": 0.15,
    "market_news": 0.40
}

final_categories = ["earnings", "market_news"]  # Multi-label

# Example 2: Analyst Report
subject = "Upgrading TSLA to Buy - $350 PT"
body = """
We are upgrading Tesla to Buy from Hold with a new 12-month
price target of $350, implying 25% upside...
"""

category_scores = {
    "analyst_report": 0.98,     # Very high confidence
    "earnings": 0.02,
    "market_news": 0.30
}

final_categories = ["analyst_report"]

# Example 3: Regulatory News
subject = "SEC Proposes New Crypto Trading Rules"
body = """
The Securities and Exchange Commission announced proposed 
regulations for cryptocurrency trading platforms...
"""

category_scores = {
    "regulatory": 0.92,
    "market_news": 0.65,
    "analyst_report": 0.01
}

final_categories = ["regulatory", "market_news"]
```

### Sentiment Analysis Examples

```python
# Example 1: Positive sentiment
text = """
Tesla's Q4 deliveries significantly exceeded expectations,
demonstrating strong execution and growing demand. The company's
margin improvement is particularly impressive given the competitive
environment.
"""

sentiment = {
    "overall": 0.82,
    "confidence": 0.91,
    "aspects": {
        "deliveries": 0.90,
        "execution": 0.85,
        "margins": 0.78,
        "competition": 0.45  # Neutral mention of competition
    },
    "key_phrases": [
        {"phrase": "significantly exceeded expectations", "sentiment": 0.95},
        {"phrase": "strong execution", "sentiment": 0.88},
        {"phrase": "particularly impressive", "sentiment": 0.90}
    ]
}

# Example 2: Negative sentiment
text = """
NVIDIA faces mounting concerns over AI chip demand sustainability.
The company's guidance disappointed investors, and competitive
pressure from AMD is intensifying. We downgrade to Hold.
"""

sentiment = {
    "overall": -0.65,
    "confidence": 0.88,
    "aspects": {
        "demand": -0.75,
        "guidance": -0.80,
        "competition": -0.70,
        "rating": -0.85  # Downgrade
    },
    "key_phrases": [
        {"phrase": "mounting concerns", "sentiment": -0.70},
        {"phrase": "disappointed investors", "sentiment": -0.80},
        {"phrase": "downgrade to Hold", "sentiment": -0.90}
    ]
}

# Example 3: Mixed sentiment
text = """
While Tesla's delivery numbers were strong, the margin compression
is concerning. Cybertruck production ramp is ahead of schedule,
but scaling to profitability remains a challenge.
"""

sentiment = {
    "overall": 0.15,  # Slightly positive
    "confidence": 0.72,
    "aspects": {
        "deliveries": 0.75,
        "margins": -0.60,
        "cybertruck_production": 0.70,
        "profitability": -0.50
    },
    "contradiction_detected": true,
    "key_phrases": [
        {"phrase": "delivery numbers were strong", "sentiment": 0.80},
        {"phrase": "margin compression is concerning", "sentiment": -0.70},
        {"phrase": "ahead of schedule", "sentiment": 0.75},
        {"phrase": "remains a challenge", "sentiment": -0.55}
    ]
}
```

## Storage & Performance Benchmarks

### Expected Performance

| Operation | Latency (p50) | Latency (p99) | Throughput |
|-----------|---------------|---------------|------------|
| Metadata filter | 10ms | 50ms | 1000 req/s |
| Vector search | 50ms | 200ms | 200 req/s |
| Hybrid search | 75ms | 300ms | 150 req/s |
| Email indexing | 500ms | 2s | 20 emails/s |
| Daily brief generation | 2s | 5s | 10 briefs/s |

### Scaling Recommendations

```
Small deployment (1 user, 10K emails):
- Single server
- SQLite for metadata
- ChromaDB local
- No caching needed

Medium deployment (10-50 users, 500K emails):
- 2-3 MCP servers
- PostgreSQL for metadata
- ChromaDB distributed
- Redis cache
- 16GB RAM per server

Large deployment (100+ users, 5M+ emails):
- 5-10 MCP servers (auto-scaling)
- PostgreSQL cluster
- Pinecone/Weaviate cloud vector DB
- Redis cluster
- 32GB RAM per server
- CDN for attachments
```
