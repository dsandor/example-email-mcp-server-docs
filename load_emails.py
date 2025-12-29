#!/usr/bin/env python3
"""
Load emails from Gmail MBOX file into ChromaDB
"""

import mailbox
import argparse
import sys
from email.utils import parsedate_to_datetime
import ollama
from email_db import EmailDatabase


def load_emails(mbox_path: str, collection_name: str = "gmail_emails", 
                limit: int = None, db_path: str = "./chroma_db"):
    """Load emails from MBOX file into ChromaDB"""
    
    print(f"Loading emails from {mbox_path}...")
    
    # Initialize database
    try:
        db = EmailDatabase(collection_name=collection_name, db_path=db_path)
    except Exception as e:
        print(f"Error initializing database: {e}")
        print("Make sure Ollama is running: ollama serve")
        return False
    
    # Open MBOX file
    try:
        mbox = mailbox.mbox(mbox_path)
    except Exception as e:
        print(f"Error opening MBOX file: {e}")
        return False
    
    documents = []
    metadatas = []
    ids = []
    
    count = 0
    skipped = 0
    
    for idx, message in enumerate(mbox):
        if limit and count >= limit:
            break
        
        try:
            # Extract email details
            subject = message.get('Subject', 'No Subject')
            from_addr = message.get('From', 'Unknown')
            to_addr = message.get('To', 'Unknown')
            date_str = message.get('Date', '')
            
            # Parse date
            try:
                date_obj = parsedate_to_datetime(date_str)
                date_formatted = date_obj.strftime('%Y-%m-%d %H:%M:%S')
            except:
                date_formatted = date_str
            
            # Extract body
            body = db.extract_email_body(message)
            
            # Skip if no meaningful content
            if not body or len(body) < 10:
                skipped += 1
                continue
            
            # Combine subject and body for embedding
            full_text = f"Subject: {subject}\n\n{body}"
            
            # Limit text length for embedding (ChromaDB has limits)
            if len(full_text) > 8000:
                full_text = full_text[:8000] + "..."
            
            documents.append(full_text)
            metadatas.append({
                'subject': subject,
                'from': from_addr,
                'to': to_addr,
                'date': date_formatted,
                'body_preview': body[:200] + "..." if len(body) > 200 else body
            })
            ids.append(f"email_{idx}_{count}")
            
            count += 1
            
            if count % 50 == 0:
                print(f"Processed {count} emails...")
                
        except Exception as e:
            print(f"Error processing email {idx}: {e}")
            skipped += 1
            continue
    
    # Add to ChromaDB in batches
    if documents:
        print(f"\nAdding {len(documents)} emails to ChromaDB...")
        collection = db.get_collection()
        
        batch_size = 100
        for i in range(0, len(documents), batch_size):
            batch_docs = documents[i:i+batch_size]
            batch_meta = metadatas[i:i+batch_size]
            batch_ids = ids[i:i+batch_size]
            
            try:
                collection.add(
                    documents=batch_docs,
                    metadatas=batch_meta,
                    ids=batch_ids
                )
                print(f"Added batch {i//batch_size + 1}/{(len(documents)-1)//batch_size + 1}")
            except Exception as e:
                print(f"Error adding batch: {e}")
                return False
        
        print(f"\n✓ Successfully loaded {len(documents)} emails into ChromaDB")
        if skipped > 0:
            print(f"  Skipped {skipped} emails (empty or invalid content)")
        print(f"\nCollection: {collection_name}")
        print(f"Total emails in database: {db.count()}")
        return True
    else:
        print("No emails were loaded.")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Load Gmail emails from MBOX file into ChromaDB",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Load all emails from MBOX file
  python load_emails.py emails.mbox
  
  # Load first 400 emails
  python load_emails.py emails.mbox --limit 400
  
  # Load into a specific collection
  python load_emails.py bank.mbox --collection bank_emails
  
  # Use custom database path
  python load_emails.py emails.mbox --db-path ./my_db
        """
    )
    
    parser.add_argument(
        'mbox',
        help='Path to MBOX file'
    )
    parser.add_argument(
        '--limit',
        type=int,
        help='Limit number of emails to load',
        default=None
    )
    parser.add_argument(
        '--collection',
        help='ChromaDB collection name (default: gmail_emails)',
        default='gmail_emails'
    )
    parser.add_argument(
        '--db-path',
        help='Path to ChromaDB database directory (default: ./chroma_db)',
        default='./chroma_db'
    )
    
    args = parser.parse_args()
    
    # Check Ollama is running
    print("Checking Ollama connection...")
    try:
        ollama.list()
        print("✓ Connected to Ollama")
    except Exception as e:
        print("✗ Error: Cannot connect to Ollama.")
        print("  Make sure it's running: ollama serve")
        print("  Also ensure you have the embedding model: ollama pull nomic-embed-text")
        sys.exit(1)
    
    # Load emails
    success = load_emails(
        mbox_path=args.mbox,
        collection_name=args.collection,
        limit=args.limit,
        db_path=args.db_path
    )
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
