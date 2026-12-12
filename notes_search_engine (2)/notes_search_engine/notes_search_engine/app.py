import streamlit as st
import os
import re
import json
import math
from collections import defaultdict

# --- PAGE CONFIG ---
st.set_page_config(page_title="Notes Search Engine", page_icon="🔍", layout="wide")

INDEX_FILE = "search_index.json"
DEFAULT_FOLDER = "notes"

# --- HELPER FUNCTIONS ---
def clean_and_tokenize(text):
    """Remove punctuation, lowercase text, and split into words using regex."""
    text = text.lower()
    words = re.findall(r'\b[a-z0-9]+\b', text)
    return words

def build_index(folder_path):
    """Read all .txt files, index words with line numbers, and calculate TF-IDF data."""
    if not os.path.exists(folder_path):
        return None, f"Folder '{folder_path}' does not exist."

    txt_files = [f for f in os.listdir(folder_path) if f.endswith(".txt")]
    if not txt_files:
        return None, f"No .txt files found in '{folder_path}'."

    # Structure: { word: { filename: {"lines": [line_nums], "count": int} } }
    inverted_index = defaultdict(lambda: defaultdict(lambda: {"lines": [], "count": 0}))
    doc_word_counts = {}
    file_contents = {}

    for filename in txt_files:
        filepath = os.path.join(folder_path, filename)
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
            file_contents[filename] = lines
            
            total_words_in_doc = 0
            for line_num, line_text in enumerate(lines, start=1):
                words = clean_and_tokenize(line_text)
                total_words_in_doc += len(words)
                
                for word in words:
                    if line_num not in inverted_index[word][filename]["lines"]:
                        inverted_index[word][filename]["lines"].append(line_num)
                    inverted_index[word][filename]["count"] += 1
                    
            doc_word_counts[filename] = max(total_words_in_doc, 1)  # Avoid division by zero

    index_data = {
        "total_docs": len(txt_files),
        "doc_word_counts": doc_word_counts,
        "index": inverted_index,
        "file_contents": file_contents
    }

    # Save index to JSON
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index_data, f, indent=4)

    return index_data, f"Successfully indexed {len(txt_files)} files and saved to {INDEX_FILE}!"

def load_index():
    """Load existing JSON index if available."""
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def highlight_word(text, query):
    """Highlight matching word (case-insensitive) using HTML/Markdown."""
    pattern = re.compile(rf'\b({re.escape(query)})\b', re.IGNORECASE)
    return pattern.sub(r'<mark style="background-color: #ffe066; color: black; padding: 2px 4px; border-radius: 3px;"><b>\1</b></mark>', text)

def search_query(query, index_data):
    """Search index and rank results using TF-IDF score."""
    clean_words = clean_and_tokenize(query)
    if not clean_words:
        return None
    
    target_word = clean_words[0]  # Search for the primary keyword
    inverted_index = index_data["index"]
    
    if target_word not in inverted_index:
        return None

    total_docs = index_data["total_docs"]
    doc_word_counts = index_data["doc_word_counts"]
    matching_docs = inverted_index[target_word]
    
    # Calculate IDF: log(Total Documents / Documents containing the word) + 1
    docs_with_word = len(matching_docs)
    idf = math.log((total_docs / docs_with_word)) + 1

    results = []
    for filename, data in matching_docs.items():
        # Calculate TF: (Count of word in doc) / (Total words in doc)
        tf = data["count"] / doc_word_counts[filename]
        tfidf_score = round(tf * idf, 4)
        
        results.append({
            "filename": filename,
            "score": tfidf_score,
            "count": data["count"],
            "lines": data["lines"]
        })

    # Rank by TF-IDF score (highest first)
    results.sort(key=lambda x: x["score"], reverse=True)
    return results, target_word

# --- STREAMLIT UI ---
st.title("🔍 Notes Keyword Search Engine")
st.caption("Python Hackathon · A.Y. 2026-27 | Powered by Inverted Index & TF-IDF Ranking")

# Sidebar for Indexing Controls
with st.sidebar:
    st.header("⚙️ Index Settings")
    folder_path = st.text_input("Notes Folder Path:", value=DEFAULT_FOLDER)
    
    if st.button("🔄 Build / Rebuild Index", use_container_width=True):
        data, msg = build_index(folder_path)
        if data:
            st.success(msg)
        else:
            st.error(msg)

    st.divider()
    st.markdown("### How it works:")
    st.markdown("""
    1. **Regex Tokenizer** strips punctuation & ignores case.
    2. **Inverted Index** maps every word to files & line numbers, then saves to `search_index.json`.
    3. **TF-IDF Ranking** scores files higher if the keyword appears frequently and is unique to that note.
    """)

# Load index into memory
index_data = load_index()

if not index_data:
    st.info(f"👈 Click **Build / Rebuild Index** in the sidebar to index your `.txt` files inside the `{DEFAULT_FOLDER}` folder.")
else:
    # Main Search Bar
    query = st.text_input("Enter a keyword to search across your notes:", placeholder="e.g., photosynthesis, algorithm, revolution...")

    if query:
        search_output = search_query(query, index_data)
        
        if not search_output:
            st.warning(f"No matches found for **'{query}'**.")
        else:
            results, target_word = search_output
            st.subheader(f"Found '{target_word}' in {len(results)} file(s)")

            for rank, res in enumerate(results, start=1):
                filename = res["filename"]
                score = res["score"]
                count = res["count"]
                line_nums = res["lines"]
                file_lines = index_data["file_contents"][filename]

                with st.expander(f"#{rank} 📄 {filename}  —  Relevance Score (TF-IDF): {score} | Matches: {count}", expanded=True):
                    st.write(f"**Appears on line(s):** {', '.join(map(str, line_nums))}")
                    
                    for l_num in line_nums:
                        raw_line = file_lines[l_num - 1].strip()
                        highlighted = highlight_word(raw_line, target_word)
                        st.markdown(f"`Line {l_num}:` {highlighted}", unsafe_allow_html=True)
