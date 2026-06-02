"""Main CLI entry point for the company chatbot."""
import sys
from pathlib import Path
from database import init_database, DB_PATH
from chatbot import process_question

def print_banner():
    """Print welcome banner."""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║           🤖 Company Employee Chatbot 🤖                  ║
║                                                           ║
║  Ask me questions about our employees, roles, and assets! ║
║  Type 'quit' or 'exit' to leave                           ║
╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)

def main():
    """Main CLI loop."""
    # Initialize database if needed
    if not DB_PATH.exists():
        print("Initializing database...")
        init_database()
    else:
        print(f"✓ Using database: {DB_PATH}")
    
    print_banner()
    
    try:
        while True:
            try:
                user_input = input("\nYou: ").strip()
                
                # Check for exit commands
                if user_input.lower() in ["quit", "exit", "bye", "q"]:
                    print("\nBot: Goodbye! Have a great day! 👋")
                    break
                
                # Ignore empty input
                if not user_input:
                    continue
                
                # Process question
                print("Bot: ", end="", flush=True)
                answer = process_question(user_input)
                print(answer)
                
            except KeyboardInterrupt:
                print("\n\nBot: Interrupted. Goodbye! 👋")
                break
            except Exception as e:
                print(f"Bot: An error occurred: {e}")
    
    except EOFError:
        # Handle end of input (e.g., piped input)
        pass

if __name__ == "__main__":
    main()
