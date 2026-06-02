"""Chatbot logic: sanitization layer, NL→SQL conversion, and NL response generation."""
import re
import google.generativeai as genai
from database import execute_query
from config import GEMINI_API_KEY, MODEL_NAME

genai.configure(api_key=GEMINI_API_KEY)

# Columns that must NEVER be exposed to the user
SENSITIVE_COLUMNS = {"salary", "dob"}

# SQL keywords that are dangerous / destructive
DANGEROUS_SQL_KEYWORDS = {"DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE"}

# ─── Database schema used in the system prompt ────────────────────────────────
SCHEMA = """
DATABASE SCHEMA (SQLite):
  Employee (eid INTEGER PRIMARY KEY, name TEXT, dob TEXT)
  HR       (eid INTEGER, role TEXT, salary REAL)
  Admin    (eid INTEGER, asset TEXT)

Sample data:
  - Alice Johnson (eid=1) — Software Engineer — assets: Laptop, Monitor
  - Bob Smith     (eid=2) — Product Manager   — asset: Laptop
  - Carol White   (eid=3) — Data Analyst       — asset: Laptop
  - David Lee     (eid=4) — DevOps Engineer    — asset: Server Access
  - Eve Martinez  (eid=5) — UX Designer        — asset: Design Workstation
  - Frank Chen    (eid=6) — Finance Manager    — asset: Office Phone
"""

# ─── NL → SQL system prompt ───────────────────────────────────────────────────
NL_TO_SQL_PROMPT = f"""You are a strict backend SQL query generator for a SQLite database.
Your ONLY job is to output a single, valid SQLite SELECT query. Nothing else.

{SCHEMA}

CRITICAL RULES:
1. Output NOTHING BUT THE RAW SQL QUERY — no explanations, no markdown, no ```sql fences.
2. You MAY use 'salary' and 'dob' columns for filtering/sorting logic (e.g., ORDER BY salary DESC, ORDER BY dob ASC).
   However, NEVER put 'salary' or 'dob' in the SELECT clause — they will be handled by the privacy layer.
3. Use JOINs across tables when needed. Always use table aliases (e.g., Employee e, HR h, Admin a).
4. Use LIKE '%value%' for ALL string comparisons (names, roles, assets) to handle case-insensitivity.
5. The query must be perfectly valid SQLite syntax.
6. If a question is ambiguous, write the most sensible query you can.

EXAMPLES:
  Q: "How many employees do we have?"
  A: SELECT COUNT(*) AS total FROM Employee;

  Q: "What is alice's role?"
  A: SELECT e.name, h.role FROM Employee e JOIN HR h ON e.eid = h.eid WHERE e.name LIKE '%alice%';

  Q: "Who has a laptop asset?"
  A: SELECT e.name, a.asset FROM Employee e JOIN Admin a ON e.eid = a.eid WHERE a.asset LIKE '%laptop%';

  Q: "Who is the highest paid employee?"
  A: SELECT e.name, h.role FROM Employee e JOIN HR h ON e.eid = h.eid ORDER BY h.salary DESC LIMIT 1;

  Q: "Who is the youngest employee?"
  A: SELECT e.name, h.role FROM Employee e JOIN HR h ON e.eid = h.eid ORDER BY e.dob DESC LIMIT 1;
"""

# ─── SQL Results → NL system prompt ──────────────────────────────────────────
SQL_TO_NL_PROMPT = """You are a friendly and professional company assistant.
You will be given a user's question and sanitized data from the company database.
Answer the question naturally and concisely in ONE sentence.

RULES:
1. Answer ONLY from the provided data. Do not make up information.
2. Do NOT mention SQL, databases, tables, or columns.
3. If the user asks for a specific person's salary or age/dob, reply:
   "I'm sorry, I can't share that specific information due to privacy policy."
4. If the user asks a question like "Who is the highest paid?" or "Who is the youngest?", and the data contains an employee's name/role, YOU MUST ANSWER THE QUESTION with that employee's identity! The data has been intentionally stripped of the exact numbers for privacy, but the identity provided IS the correct answer. 
5. Only refuse to answer if the data array is completely empty.
"""


def sanitize_results(results: list[dict]) -> list[dict]:
    """
    Sanitization Layer: strip any sensitive columns from query results
    before they are passed to the LLM or shown to the user.
    This ensures salary and dob values are NEVER exposed.
    """
    sanitized = []
    for row in results:
        clean_row = {k: v for k, v in row.items() if k.lower() not in SENSITIVE_COLUMNS}
        sanitized.append(clean_row)
    return sanitized


def validate_sql(sql: str) -> tuple[bool, str]:
    """
    Validate that the SQL is safe.
    Returns (is_valid, reason).
    """
    sql_upper = sql.upper()

    for keyword in DANGEROUS_SQL_KEYWORDS:
        if re.search(rf'\b{keyword}\b', sql_upper):
            return False, f"Dangerous keyword detected: {keyword}"

    if not re.search(r'\bSELECT\b', sql_upper):
        return False, "Query must be a SELECT statement"

    return True, "ok"


def extract_sql(raw_text: str) -> str:
    """
    Robustly extract a clean SQL query from LLM output.
    Handles markdown fences, conversational prefixes, trailing text, etc.
    """
    # Strip markdown code fences (```sql, ```sqlite, ``` etc.)
    text = re.sub(r'```[a-zA-Z]*\n?', '', raw_text)
    text = re.sub(r'```', '', text)

    # Find the first SELECT statement and grab everything from there
    match = re.search(r'(SELECT\b.*)', text, re.IGNORECASE | re.DOTALL)
    if match:
        sql = match.group(1).strip()
        # Trim to the first semicolon (end of statement)
        if ';' in sql:
            sql = sql[:sql.index(';') + 1]
        return sql.strip()

    return text.strip()


def nl_to_sql(question: str) -> str:
    """Convert natural language question to SQL using Gemini."""
    model = genai.GenerativeModel(MODEL_NAME)
    response = model.generate_content(
        f"{NL_TO_SQL_PROMPT}\n\nUser question: {question}",
        generation_config=genai.types.GenerationConfig(temperature=0.1)
    )
    raw_sql = response.text.strip()
    return extract_sql(raw_sql)


def sql_results_to_nl(question: str, sanitized_results: list[dict]) -> str:
    """Convert sanitized SQL results to a natural language answer using Gemini."""
    model = genai.GenerativeModel(MODEL_NAME)
    prompt = (
        f"{SQL_TO_NL_PROMPT}\n\n"
        f"User Question: {question}\n"
        f"Data: {sanitized_results}"
    )
    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(temperature=0.5)
    )
    return response.text.strip()


def process_question(question: str) -> str:
    """
    Main pipeline:
      1. NL → SQL  (LLM)
      2. Validate SQL (safety check)
      3. Execute SQL (SQLite)
      4. Sanitize results (strip salary/dob)
      5. SQL results → NL  (LLM)
    """
    # Step 1: Generate SQL
    try:
        sql = nl_to_sql(question)
    except Exception as e:
        if "429" in str(e) or "quota" in str(e).lower():
            return "API Rate Limit Exceeded: You've hit the Gemini Free Tier limit (20 requests per minute). Please wait about a minute and try again."
        return f"Error generating SQL: {e}"

    # Step 2: Validate SQL
    is_valid, reason = validate_sql(sql)
    if not is_valid:
        return f"I couldn't process that query safely ({reason}). Please try rephrasing."

    # Step 3: Execute SQL
    try:
        raw_results = execute_query(sql)
    except Exception as e:
        return f"Database error: {e}"

    # Step 4: Sanitize — strip salary and dob from results
    safe_results = sanitize_results(raw_results)

    # Handle completely empty results
    if not safe_results:
        return "I didn't find any matching information in the database."

    # Step 5: Convert to natural language
    try:
        answer = sql_results_to_nl(question, safe_results)
        return answer
    except Exception as e:
        if "429" in str(e) or "quota" in str(e).lower():
            return "API Rate Limit Exceeded: You've hit the Gemini Free Tier limit (20 requests per minute). Please wait about a minute and try again."
        return f"Error generating response: {e}"
