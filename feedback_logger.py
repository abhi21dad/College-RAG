
import csv
import os
from datetime import datetime
from typing import List, Dict, Any

LOG_FILE = "feedback_log.csv"
LOG_HEADER = ["timestamp", "question", "answer", "rating", "text_feedback", "sources"]

def initialize_log_file():
    """Creates the log file with a header if it doesn't exist."""
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(LOG_HEADER)
    else:
       
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header and "text_feedback" not in header:
                    
                    migrate_feedback_file()
        except Exception as e:
            
            with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(LOG_HEADER)

def migrate_feedback_file():
    """Migrates old feedback file to include text_feedback column."""
    import shutil
    backup_file = LOG_FILE + ".backup"
    shutil.copy(LOG_FILE, backup_file)
    
    rows = []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        old_header = next(reader)
        rows.append(LOG_HEADER)  
        for row in reader:
            if len(row) < len(LOG_HEADER):
                row.append("")  
            rows.append(row)
    
    with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

def log_feedback(question: str, response: Dict[str, Any], rating: str, text_feedback: str = ""):
    """Logs the question, answer, sources, user rating, and optional text feedback to a CSV file."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    sanitized_question = question.replace("\n", " ").replace("\r", " ")
    answer = response.get("answer", "N/A")
    sanitized_answer = answer.replace("\n", " ").replace("\r", " ")
    sanitized_text_feedback = text_feedback.replace("\n", " ").replace("\r", " ") if text_feedback else ""
    
    sources = response.get("sources", [])
    
    formatted_sources = " | ".join([
        f"Source: {s.metadata.get('source', 'N/A')}, Page: {s.metadata.get('page')}, Role: {s.metadata.get('access_role')}" 
        for s in sources
    ])
    
    log_entry = [timestamp, sanitized_question, sanitized_answer, rating, sanitized_text_feedback, formatted_sources]
    
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(log_entry)

