# Example Walkthrough

This example shows a complete workflow for analyzing bank emails.

## Step 1: Export Emails from Gmail

1. Go to Google Takeout
2. Select your bank label/folder
3. Download as MBOX
4. You get a file like: `bank-emails.mbox`

## Step 2: Load Emails

```bash
$ python load_emails.py bank-emails.mbox --limit 400 --collection bank
```

**Output:**
```
Checking Ollama connection...
✓ Connected to Ollama
Loading emails from bank-emails.mbox...
Processed 50 emails...
Processed 100 emails...
Processed 150 emails...
Processed 200 emails...
Processed 250 emails...
Processed 300 emails...
Processed 350 emails...
Processed 400 emails...

Adding 400 emails to ChromaDB...
Added batch 1/4
Added batch 2/4
Added batch 3/4
Added batch 4/4

✓ Successfully loaded 400 emails into ChromaDB

Collection: bank
Total emails in database: 400
```

## Step 3: Query Your Data

### Single Question

```bash
$ python query_emails.py "What are my spending categories and what percentage is each?" --collection bank
```

**Output:**
```
Searching 400 emails in collection 'bank'...

Generating answer with llama3...

Answer:
================================================================================
Based on the transaction emails, here's a breakdown of your spending by category:

**Spending Categories:**

1. **Groceries** - $2,847.50 (28.5%)
   - Walmart, Whole Foods, Trader Joe's

2. **Dining & Restaurants** - $1,923.75 (19.2%)
   - Various restaurants, coffee shops, delivery services

3. **Transportation** - $1,456.20 (14.6%)
   - Gas stations, Uber, parking

4. **Utilities** - $1,234.00 (12.3%)
   - Electric, water, internet, phone

5. **Entertainment** - $987.65 (9.9%)
   - Netflix, Spotify, movie theaters, events

6. **Shopping** - $876.45 (8.8%)
   - Amazon, clothing stores, electronics

7. **Healthcare** - $456.30 (4.6%)
   - Pharmacy, doctor copays

8. **Other** - $218.15 (2.2%)
   - Miscellaneous purchases

**Total Spending:** $10,000.00

The top three categories (Groceries, Dining, Transportation) account for 62.3% 
of your total spending.
================================================================================
```

### Follow-up Questions

```bash
$ python query_emails.py "What were my 3 largest transactions?" --collection bank
```

**Output:**
```
Answer:
================================================================================
Your 3 largest transactions were:

1. **$1,250.00** - Rent payment to Property Management (Jan 1)
2. **$487.50** - Whole Foods grocery purchase (Jan 15)
3. **$398.99** - Best Buy electronics purchase (Jan 22)
================================================================================
```

## Step 4: Interactive Mode

```bash
$ python query_emails.py --interactive --collection bank
```

**Session:**
```
================================================================================
Interactive Email Query Mode
Collection: bank
Model: llama3
================================================================================
Type your questions (or 'quit' to exit)

Question: How much did I spend on coffee?

Searching 400 emails in collection 'bank'...
Generating answer with llama3...

Answer:
================================================================================
Based on your transactions, you spent approximately $156.75 on coffee across
multiple coffee shops including Starbucks ($89.25), Peet's Coffee ($43.50),
and local cafes ($24.00).
================================================================================

Question: Any recurring monthly charges?

Searching 400 emails in collection 'bank'...
Generating answer with llama3...

Answer:
================================================================================
Yes, you have several recurring monthly charges:

1. Netflix - $15.99/month
2. Spotify Premium - $10.99/month
3. Amazon Prime - $14.99/month
4. Planet Fitness - $22.99/month
5. Adobe Creative Cloud - $54.99/month

Total recurring: $119.95/month
================================================================================

Question: quit
Goodbye!
```

## Step 5: Advanced Queries

### Verbose Mode (See Retrieved Emails)

```bash
$ python query_emails.py "refunds" --collection bank --verbose
```

Shows you which emails were used to answer your question.

### More Context

```bash
$ python query_emails.py "spending patterns" --collection bank --results 10
```

Retrieves 10 emails instead of default 5 for more comprehensive answers.

### Different Model

```bash
$ python query_emails.py "analyze my subscriptions" --collection bank --model llama3.2
```

## Tips for Better Results

1. **Be specific**: "spending on groceries in January" vs "spending"
2. **Ask for analysis**: "patterns in my restaurant spending"
3. **Request formats**: "breakdown by category with percentages"
4. **Time-based queries**: "spending over the last 30 days"
5. **Comparative**: "dining vs groceries spending"

## Working with Multiple Collections

```bash
# Load different email sources
python load_emails.py personal.mbox --collection personal
python load_emails.py work.mbox --collection work
python load_emails.py bank.mbox --collection bank

# Query specific collections
python query_emails.py "question" --collection personal
python query_emails.py "question" --collection work
python query_emails.py "question" --collection bank
```
