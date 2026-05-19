# Gutenberg Word Analyzer

A Tkinter desktop app that downloads Project Gutenberg books, counts the most common words, saves results in SQLite, and lets you search saved books.

## Features

- Download a book from a Project Gutenberg URL
- Extract the book title
- Count the top 10 non-common words
- Save results in `books.db`
- Search saved books by full or partial title

## How to Run

```bash
python gutenberg_project.py
```

Enter a Project Gutenberg URL, click **Download Book**, then use the search box to find saved results later.

## Files

- `gutenberg_project.py` - main Tkinter app
- `books.db` - local SQLite database, created automatically when the app runs
