<<<<<<< HEAD

# ChatSense — Universal Chat Intelligence

ChatSense is a Python and Streamlit application backed by local SQLite (`chatsense.db`) for triaging group chat exports (`.txt` / `.csv`), scoring message relevance, detecting schedule clashes, filtering multilingual messages (English, Hinglish, and Tamil-English), tracking action checklists, querying chat insights with source citations, and exporting `.txt` digests or `.csv` reports.

## Tech Stack
- **Frontend & App Framework:** Streamlit
- **Persistence:** Python `sqlite3` (`db.py` + local `chatsense.db`, zero external database server required)
- **Core Processing:** Python regex, custom scoring & classification, schedule clash detection, and grounded Q&A

## Project Structure
- `app.py` — Streamlit workspace, UI themes (`Daylight Blue`, `Ocean Breeze`, `Midnight Slate`), chat parser, filters, checklist, AI assistant, and exports
- `db.py` — SQLite connection and table helpers (`user_profile`, `chat_sessions`, `checklist_state`)
- `requirements.txt` — Python package dependencies
- `chatsense.db` — Auto-generated local SQLite database file (created on startup)

## Setup & Run

```bash
pip install -r requirements.txt
streamlit run app.py
<FollowUp label="Want me to also give you the exact contents for requirements.txt?" query="Give me the exact contents to put inside requirements.txt."/
=======
# chat-sense
>>>>>>> dc048e3430009e0e265019ba6c07bf7b42d86eca
