# Notes Keyword Search Engine
**Python Hackathon · A.Y. 2026-27**

## Overview
A fast, local keyword search engine built with Python and Streamlit that indexes `.txt` study notes, highlights matching keywords with line numbers, saves an inverted index to JSON, and ranks results using TF-IDF.

## Setup & Run
1. Install Streamlit:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the app:
   ```bash
   streamlit run app.py
   ```
3. Click **Build / Rebuild Index** in the sidebar to index the sample `.txt` files inside the `notes/` folder.
