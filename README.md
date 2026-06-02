# 🤖 Company CLI Chatbot - Quick Start Guide

Welcome to the Company CLI Chatbot! This tool lets you ask natural language questions about your company's employees, roles, and assets using Google's Gemini AI and a local SQLite database.

## 🚀 Setup Instructions

1. **Install Python & pip**
   Ensure you have Python 3.9+ installed on your computer.

2. **Install Dependencies**
   Run the following command in your terminal:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Your API Key**
   - Copy the `.env.example` file and rename it to `.env`
   - Get a free API key from [Google AI Studio](https://ai.google.dev/)
   - Open the `.env` file and paste your API key:
     `GEMINI_API_KEY=your_actual_key_here`

4. **Run the Chatbot!**
   Start the application by running:
   ```bash
   python main.py
   ```

## 💡 How to Use

Once the chatbot is running, simply type your question when prompted with `You:`.

**Great example questions to try:**
- "How many employees do we have?"
- "What is Alice's role?"
- "Who has a laptop?"
- "Who is the highest paid employee?" (Note: The bot will tell you the person, but securely hide the exact salary figure!)

To exit the chatbot, simply type `quit` or `exit`.

## 🔒 Privacy

This chatbot has a built-in Data Sanitization Layer. It is physically impossible for the chatbot to reveal exact salaries or dates of birth to the user. If you ask for someone's specific salary, the bot will politely decline due to privacy rules.
