# Quick Reference Guide

## Installation

```bash
pip install chromadb ollama-python
ollama pull llama3
ollama pull nomic-embed-text
```

## Basic Commands

### Load emails once
```bash
python load_emails.py emails.mbox
```

### Query anytime
```bash
python query_emails.py "your question here"
```

### Interactive mode
```bash
python query_emails.py -i
```

## Common Options

### load_emails.py
```bash
--limit 400              # Load only first 400 emails
--collection name        # Use specific collection name
--db-path ./path         # Custom database location
```

### query_emails.py
```bash
-i, --interactive        # Interactive mode
-m, --model llama3.2     # Use different model
-c, --collection name    # Query specific collection
-r, --results 10         # Retrieve more emails for context
-v, --verbose            # Show retrieved emails
```

## Typical Workflow

```bash
# 1. Load (once)
python load_emails.py bank.mbox --limit 400 --collection bank

# 2. Query (many times)
python query_emails.py "spending categories?" -c bank
python query_emails.py "total spending?" -c bank
python query_emails.py "largest transactions?" -c bank

# Or use interactive mode
python query_emails.py -i -c bank
```

## File Structure

```
your-project/
├── email_db.py          # Shared module
├── load_emails.py       # Loading command
├── query_emails.py      # Query command
└── chroma_db/           # Database (auto-created)
    └── gmail_emails/    # Default collection
```

## Example Questions

**Spending Analysis:**
- "Break down my spending by category with percentages"
- "What are my top 5 spending categories?"
- "How much did I spend on groceries vs dining?"
- "What's my total spending this period?"
- "Show me my largest transactions"

**Search & Filter:**
- "Find all transactions over $100"
- "Did I receive any fraud alerts?"
- "Show me all refunds"
- "What subscriptions am I paying for?"

**Patterns & Trends:**
- "What are my recurring monthly charges?"
- "Which merchants do I use most?"
- "Any unusual spending patterns?"

## Troubleshooting

```bash
# Test Ollama connection
ollama list

# Restart Ollama
killall ollama
ollama serve

# Check database
python query_emails.py --interactive  # Will show count on start

# Reset database
rm -rf ./chroma_db/

# Use verbose mode to debug
python query_emails.py "question" --verbose
```

## Multiple Collections

```bash
# Personal emails
python load_emails.py personal.mbox --collection personal
python query_emails.py "question" --collection personal

# Bank emails
python load_emails.py bank.mbox --collection bank
python query_emails.py "question" --collection bank

# Work emails
python load_emails.py work.mbox --collection work
python query_emails.py "question" --collection work
```
