#!/usr/bin/env python3
"""
Query emails using Ollama with RAG (Retrieval Augmented Generation)
"""

import argparse
import sys
import ollama
from email_db import EmailDatabase


def query_emails(question: str, collection_name: str = "gmail_emails",
                model: str = "llama3", n_results: int = 5, 
                db_path: str = "./chroma_db", verbose: bool = False):
    """Query the email database using RAG with Ollama"""
    
    # Initialize database
    try:
        db = EmailDatabase(collection_name=collection_name, db_path=db_path)
    except Exception as e:
        print(f"Error initializing database: {e}")
        print("Make sure Ollama is running: ollama serve")
        return False
    
    # Check if collection has emails
    count = db.count()
    if count == 0:
        print(f"No emails found in collection '{collection_name}'")
        print(f"Load emails first using: python load_emails.py <mbox_file>")
        return False
    
    print(f"Searching {count} emails in collection '{collection_name}'...")
    
    # Get relevant emails from ChromaDB
    try:
        results = db.get_collection().query(
            query_texts=[question],
            n_results=n_results
        )
    except Exception as e:
        print(f"Error querying database: {e}")
        return False
    
    if not results['documents'][0]:
        print("No relevant emails found.")
        return False
    
    # Build context from retrieved emails
    context = "Here are the relevant emails:\n\n"
    
    if verbose:
        print(f"\nFound {len(results['documents'][0])} relevant emails:")
        print("=" * 80)
    
    for i, (doc, metadata) in enumerate(zip(results['documents'][0], 
                                              results['metadatas'][0])):
        email_info = f"Email {i+1}:\n"
        email_info += f"From: {metadata.get('from', 'Unknown')}\n"
        email_info += f"Date: {metadata.get('date', 'Unknown')}\n"
        email_info += f"Subject: {metadata.get('subject', 'No Subject')}\n"
        email_info += f"Content: {metadata.get('body_preview', '')}\n"
        
        if verbose:
            print(email_info)
            print("-" * 80)
        
        context += email_info + "\n" + "-" * 80 + "\n\n"
    
    # Create prompt for Ollama
    prompt = f"""{context}

Based on the emails above, please answer this question:
{question}

Provide a clear, concise answer based on the email content. If you're asked to categorize or analyze spending, provide specific amounts and percentages when possible."""
    
    if verbose:
        print("\nPrompt being sent to LLM:")
        print("=" * 80)
        print(prompt)
        print("=" * 80)
    
    print(f"\nGenerating answer with {model}...\n")
    
    # Stream response from Ollama
    try:
        stream = ollama.chat(
            model=model,
            messages=[{'role': 'user', 'content': prompt}],
            stream=True
        )
        
        print("Answer:")
        print("=" * 80)
        for chunk in stream:
            print(chunk['message']['content'], end='', flush=True)
        print("\n" + "=" * 80)
        
        return True
        
    except Exception as e:
        print(f"Error generating response: {e}")
        print(f"Make sure the model '{model}' is available: ollama pull {model}")
        return False


def interactive_mode(collection_name: str = "gmail_emails", 
                    model: str = "llama3", n_results: int = 5,
                    db_path: str = "./chroma_db"):
    """Interactive query mode"""
    
    print("=" * 80)
    print(f"Interactive Email Query Mode")
    print(f"Collection: {collection_name}")
    print(f"Model: {model}")
    print("=" * 80)
    print("Type your questions (or 'quit' to exit)\n")
    
    while True:
        try:
            question = input("\nQuestion: ").strip()
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if not question:
                continue
            
            print()
            query_emails(
                question=question,
                collection_name=collection_name,
                model=model,
                n_results=n_results,
                db_path=db_path,
                verbose=False
            )
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except EOFError:
            print("\n\nGoodbye!")
            break


def main():
    parser = argparse.ArgumentParser(
        description="Query emails using Ollama with RAG",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Ask a single question
  python query_emails.py "What are my spending categories?"
  
  # Interactive mode
  python query_emails.py --interactive
  
  # Use different model
  python query_emails.py "Analyze my spending" --model llama3.2
  
  # Get more context (retrieve more emails)
  python query_emails.py "What did I spend on groceries?" --results 10
  
  # Query specific collection
  python query_emails.py "Question" --collection bank_emails
  
  # Verbose mode (show retrieved emails)
  python query_emails.py "Question" --verbose
        """
    )
    
    parser.add_argument(
        'question',
        nargs='?',
        help='Question to ask (omit for interactive mode)'
    )
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Enter interactive query mode'
    )
    parser.add_argument(
        '--model', '-m',
        help='Ollama model to use (default: llama3)',
        default='llama3'
    )
    parser.add_argument(
        '--collection', '-c',
        help='ChromaDB collection name (default: gmail_emails)',
        default='gmail_emails'
    )
    parser.add_argument(
        '--results', '-r',
        type=int,
        help='Number of emails to retrieve for context (default: 5)',
        default=5
    )
    parser.add_argument(
        '--db-path',
        help='Path to ChromaDB database directory (default: ./chroma_db)',
        default='./chroma_db'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Show retrieved emails before answer'
    )
    
    args = parser.parse_args()
    
    # Check Ollama is running
    try:
        ollama.list()
    except Exception as e:
        print("✗ Error: Cannot connect to Ollama.")
        print("  Make sure it's running: ollama serve")
        sys.exit(1)
    
    # Interactive mode or single question
    if args.interactive or not args.question:
        interactive_mode(
            collection_name=args.collection,
            model=args.model,
            n_results=args.results,
            db_path=args.db_path
        )
    else:
        success = query_emails(
            question=args.question,
            collection_name=args.collection,
            model=args.model,
            n_results=args.results,
            db_path=args.db_path,
            verbose=args.verbose
        )
        
        if not success:
            sys.exit(1)


if __name__ == "__main__":
    main()
