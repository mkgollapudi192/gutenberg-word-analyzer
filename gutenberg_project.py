"""
Project Gutenberg Word Frequency Analyzer
Author: Madhavkarthik Gollapudi
Date: May 18, 2026

This program downloads books from Project Gutenberg,
analyzes the most frequent words,
stores them in a SQLite database,
and allows users to search books using a Tkinter GUI.
"""

import tkinter as tk
import sqlite3
import re
import html
import difflib

from pathlib import Path
from urllib.request import urlopen
from collections import Counter

DB_PATH = Path(__file__).with_name("books.db")

def create_database():
    """
    Creates the SQLite database and required tables.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE
        )
        """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS word_frequency (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            word TEXT,
            frequency INTEGER,
            FOREIGN KEY(book_id) REFERENCES books(id)
      )
      """)
    conn.commit()
    conn.close()
    
STOP_WORDS = {
    "the", "and", "a", "to", "of", "in", "is",
    "it", "that", "i", "you", "he", "she",
    "they", "we", "at", "on", "for", "with",
    "as", "was", "are", "be", "this", "have"
}
def download_book(url):
    """
    Downloads the text of a book from Project Gutenberg.
    """

    try:
        response = urlopen(url)
        text = response.read().decode()
        return text

    except Exception as e:
        print("Error downloading book:", e)
        return None

def extract_title(text):
    """
    Extracts the title from the Project Gutenberg text.
    """

    match = re.search(r"Title:\s*(.*)", text)

    if match:
        return match.group(1).strip()

    match = re.search(r"<title>\s*(.*?)\s*</title>", text, re.IGNORECASE | re.DOTALL)

    if match:
        title = re.sub(r"<.*?>", "", match.group(1))
        title = html.unescape(title).strip()
        title = re.sub(r"\s*\|\s*Project Gutenberg.*$", "", title, flags=re.IGNORECASE)

        if title:
            return title

    return "Unknown Title"
    
def process_text(text):
    """
    Processes text and returns the ten most common words.
    """

    text = html.unescape(text)
    text = re.sub(r"<script.*?</script>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<.*?>", " ", text)

    start = text.find("*** START OF")
    end = text.find("*** END OF")

    if start != -1 and end != -1:
        text = text[start:end]

    words = re.findall(r"[a-zA-Z']+", text.lower())
    filtered = [word for word in words if word not in STOP_WORDS]

    counter = Counter(filtered)

    return counter.most_common(10)
    
def save_to_database(title, word_list):
    """
    Saves book data and word frequencies to the database.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT OR IGNORE INTO books(title) VALUES(?)",
        (title,)
    )

    conn.commit()

    cursor.execute(
        "SELECT id FROM books WHERE title = ?",
        (title,)
    )

    book_id = cursor.fetchone()[0]

    cursor.execute(
        "DELETE FROM word_frequency WHERE book_id = ?",
        (book_id,)
    )

    for word, frequency in word_list:
        cursor.execute(
            """
            INSERT INTO word_frequency(book_id, word, frequency)
            VALUES (?, ?, ?)
            """,
            (book_id, word, frequency)
        )
    conn.commit()
    conn.close()

def search_database(title):
    """
    Searches the database for a title.
    """

    title = title.strip()

    if not title:
        return None

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, title
        FROM books
        WHERE title LIKE ? COLLATE NOCASE
        ORDER BY
            CASE WHEN title = ? COLLATE NOCASE THEN 0 ELSE 1 END,
            title
        LIMIT 1
        """,
        (f"%{title}%", title)
    )

    result = cursor.fetchone()

    if not result:
        cursor.execute("SELECT id, title FROM books")
        books = cursor.fetchall()
        matches = difflib.get_close_matches(
            title.lower(),
            [book_title.lower() for _, book_title in books],
            n=1,
            cutoff=0.45
        )

        if matches:
            result = next(
                (book_id, book_title)
                for book_id, book_title in books
                if book_title.lower() == matches[0]
            )
    
    if result:
        book_id = result[0]
        matched_title = result[1]

        cursor.execute(
            """
            SELECT word, frequency
            FROM word_frequency
            WHERE book_id = ?
            ORDER BY frequency DESC
            LIMIT 10
            """,
            (book_id,)
        )
        words = cursor.fetchall()
        conn.close()
        return matched_title, words

    conn.close()
    return None

def get_saved_titles():
    """
    Returns the titles currently saved in the database.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT title FROM books ORDER BY title")
    titles = [row[0] for row in cursor.fetchall()]

    conn.close()
    return titles

root = tk.Tk()
root.title("Gutenberg Word Analyzer")
root.geometry("700x500")

title_label = tk.Label(root, text="Enter Book Title")
title_label.pack()

title_entry = tk.Entry(root, width=50)
title_entry.pack()

search_button = tk.Button(root, text="Search Database")
search_button.pack()

url_label = tk.Label(root, text="Enter Gutenberg URL")
url_label.pack()

url_entry = tk.Entry(root, width=50)
url_entry.pack()

download_button = tk.Button(root, text="Download Book")
download_button.pack()

results_text = tk.Text(root, height=20, width=70)
results_text.pack()

def display_results(word_list):
    """
    Displays results in the GUI.
    """

    results_text.delete("1.0", tk.END)

    for word, frequency in word_list:
        results_text.insert(
            tk.END,
            f"{word}: {frequency}\n"
        )

def handle_search():
    title = title_entry.get()

    result = search_database(title)

    if result:
        matched_title, words = result
        display_results(words)
        results_text.insert("1.0", f"Results for: {matched_title}\n\n")
    else:
        results_text.delete("1.0", tk.END)
        saved_titles = get_saved_titles()

        if saved_titles:
            results_text.insert(tk.END, "Book was not found.\n\nSaved books:\n")

            for saved_title in saved_titles:
                results_text.insert(tk.END, f"- {saved_title}\n")
        else:
            results_text.insert(tk.END, "Book was not found.\n\nNo books have been saved yet.")


search_button.config(command=handle_search)

def handle_download():
    url = url_entry.get()

    text = download_book(url)

    if text:
        title = extract_title(text)

        words = process_text(text)

        save_to_database(title, words)

        title_entry.delete(0, tk.END)
        title_entry.insert(0, title)

        display_results(words)
        results_text.insert("1.0", f"Saved: {title}\n\n")


download_button.config(command=handle_download)

create_database()

root.mainloop()
