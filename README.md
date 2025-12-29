# Gmail Email Analyzer

Analyze your Gmail emails using ChromaDB and Ollama for local, private LLM-powered insights.

📖 **[Quick Reference](QUICKREF.md)** | 🎯 **[Example Walkthrough](EXAMPLE.md)**

## Features

- 🔒 **100% Local** - All processing happens on your Mac (no cloud services)
- 📧 **MBOX Support** - Import emails from Gmail Takeout
- 🔍 **Semantic Search** - Find relevant emails using AI embeddings
- 💬 **Natural Language Queries** - Ask questions about your emails in plain English
- 🤖 **Powered by Llama** - Uses Ollama for local LLM inference

## Prerequisites

1. **Ollama** - Install from https://ollama.ai
2. **Python 3.8+**

## Installation

```bash
# Option 1: Quick setup (recommended)
bash setup.sh
pip install -r requirements.txt

# Option 2: Manual setup
chmod +x load_emails.py query_emails.py
pip install chromadb ollama-python

# Pull the required Ollama models
ollama pull llama3
ollama pull nomic-embed-text

# Make sure Ollama is running
ollama serve
```

## Exporting Emails from Gmail

1. Go to [Google Takeout](https://takeout.google.com)
2. Deselect all, then select only **Mail**
3. Click "All Mail data included" to select specific labels (e.g., your bank emails)
4. Choose MBOX format
5. Download and extract the `.mbox` file

## Usage

The tool consists of two commands:

### 1. Load Emails (`load_emails.py`)

Load emails from an MBOX file into ChromaDB:

```bash
# Load all emails
python load_emails.py emails.mbox

# Load first 400 emails
python load_emails.py emails.mbox --limit 400

# Load into a specific collection
python load_emails.py bank.mbox --collection bank_emails
```

**Options:**
- `--limit N` - Load only first N emails
- `--collection NAME` - Use a specific collection name (default: gmail_emails)
- `--db-path PATH` - Custom database directory (default: ./chroma_db)

### 2. Query Emails (`query_emails.py`)

Query your loaded emails with natural language:

```bash
# Single question
python query_emails.py "What are my spending categories and percentages?"

# Interactive mode
python query_emails.py --interactive

# Use a different model
python query_emails.py "Your question" --model llama3.2

# Get more context
python query_emails.py "Your question" --results 10

# Query specific collection
python query_emails.py "Question" --collection bank_emails

# Verbose mode (see retrieved emails)
python query_emails.py "Question" --verbose
```

**Options:**
- `--interactive` or `-i` - Enter interactive mode (ask multiple questions)
- `--model MODEL` or `-m` - Ollama model to use (default: llama3)
- `--collection NAME` or `-c` - Collection to query (default: gmail_emails)
- `--results N` or `-r` - Number of emails to retrieve (default: 5)
- `--verbose` or `-v` - Show retrieved emails before answer

## Example Queries

```bash
# Analyze spending
python query_emails.py "Break down my spending by category"

# Find specific transactions
python query_emails.py "How much did I spend on restaurants last month?"

# Identify patterns
python query_emails.py "What are my largest recurring expenses?"

# Search for specific information
python query_emails.py "Did I receive any emails about fraud alerts?"

# Get totals
python query_emails.py "What's my total spending this period?"
```

## How It Works

### Loading Phase (`load_emails.py`)
1. **Parse**: Reads your MBOX file and extracts email content (subject, body, sender, date)
2. **Embed**: Converts each email to a vector embedding using `nomic-embed-text` model
3. **Store**: Saves embeddings in ChromaDB (a local vector database)

### Query Phase (`query_emails.py`)
1. **Search**: Uses semantic search to find relevant emails based on your question
2. **Retrieve**: Gets the top N most relevant emails from ChromaDB
3. **Generate**: Passes relevant emails to Llama3 as context
4. **Answer**: Llama3 analyzes the content and provides an answer

## Complete Workflow: Bank Spending Analysis

Here's a step-by-step example for analyzing 400 bank transaction emails:

```bash
# Step 1: Load your bank emails (one-time setup)
python load_emails.py bank_emails.mbox --limit 400 --collection bank_emails

# Step 2: Ask questions (query as many times as you want)
python query_emails.py "Analyze all my transactions and give me a breakdown by spending category (groceries, dining, transportation, utilities, entertainment, shopping, etc.) with dollar amounts and percentages" --collection bank_emails

# Step 3: Get more insights
python query_emails.py "What are my top 5 spending categories?" --collection bank_emails
python query_emails.py "How much did I spend total this period?" --collection bank_emails
python query_emails.py "What unusual or large transactions did I have?" --collection bank_emails

# Or use interactive mode for multiple questions
python query_emails.py --interactive --collection bank_emails
```

## Troubleshooting

**"Cannot connect to Ollama"**
- Make sure Ollama is running: `ollama serve`

**"Model not found"**
- Pull the models: `ollama pull llama3` and `ollama pull nomic-embed-text`

**Slow processing**
- On Apple Silicon, Ollama should be fast. If not, try using smaller models
- Limit the number of emails: `--limit 100`
- Reduce results retrieved: `--results 3`

**Memory issues**
- Process emails in batches using `--limit`
- Use a smaller embedding model if needed

## Privacy Note

Everything runs locally on your Mac:
- Emails stay on your machine
- ChromaDB database is stored in `./chroma_db/` directory
- Ollama runs locally (no data sent to external servers)

## Data Location

- **ChromaDB**: Stored in `./chroma_db/` in the directory where you run the script
- To reset/delete: `rm -rf ./chroma_db/`
