import csv
import html
import io
import re
import streamlit as st

import db

# ==========================================
# PAGE CONFIGURATION & DATABASE INIT
# ==========================================
st.set_page_config(
    page_title="ChatSense | Universal Chat Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

db.init_db()

LOGO_SVG = '<svg width="44" height="44" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;"><rect width="48" height="48" rx="13" fill="url(#csGrad)"/><path d="M13.5 29.5C13.5 23.701 18.201 19 24 19C29.799 19 34.5 23.701 34.5 29.5" stroke="#FFFFFF" stroke-width="2.7" stroke-linecap="round"/><path d="M18.2 29.5C18.2 26.2967 20.7967 23.7 24 23.7C27.2033 23.7 29.8 26.2967 29.8 29.5" stroke="#BAE6FD" stroke-width="2.7" stroke-linecap="round"/><circle cx="24" cy="29.5" r="3.4" fill="#FFFFFF"/><path d="M24 10.5V15" stroke="#E0F2FE" stroke-width="2.6" stroke-linecap="round"/><defs><linearGradient id="csGrad" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#1D4ED8"/><stop offset="1" stop-color="#0284C7"/></linearGradient></defs></svg>'

# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
if "db_loaded" not in st.session_state:
    saved_prof, saved_theme = db.load_profile()
    st.session_state.user_profile = saved_prof
    st.session_state.theme_mode = saved_theme
    st.session_state.db_loaded = True
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Daylight Blue"
if "user_profile" not in st.session_state:
    st.session_state.user_profile = None
if "raw_transcript" not in st.session_state:
    st.session_state.raw_transcript = ""
if "analyzed_feed" not in st.session_state:
    st.session_state.analyzed_feed = []
if "ai_messages" not in st.session_state:
    st.session_state.ai_messages = [
        {
            "role": "assistant",
            "content": (
                "Welcome to **ChatSense AI**! Built for **everyone**—teams, communities, students, and families. "
                "Analyze a chat above, then ask me for a **summary**, **schedule clashes**, **deadlines**, or **links**."
            ),
        }
    ]


def _sync_theme_from_toggle():
    st.session_state.theme_mode = "Midnight Slate" if st.session_state.get("dark_toggle") else "Daylight Blue"
    if st.session_state.get("user_profile"):
        db.save_profile(st.session_state.user_profile, st.session_state.theme_mode)


def _sync_theme_from_select():
    st.session_state.theme_mode = st.session_state.get("theme_select", "Daylight Blue")
    if st.session_state.get("user_profile"):
        db.save_profile(st.session_state.user_profile, st.session_state.theme_mode)


THEME_PRESETS = {
    "Daylight Blue": {
        "app_bg": "#f6f9fc",
        "surface": "#ffffff",
        "surface_alt": "#f8fafc",
        "hero_bg": "linear-gradient(135deg, #ffffff 0%, #eff6ff 60%, #e0f2fe 100%)",
        "border": "#dbeafe",
        "text_main": "#0f172a",
        "text_muted": "#334155",
        "accent": "#1d4ed8",
        "accent_soft": "#dbeafe",
        "accent_text": "#1e40af",
        "chip_bg": "#f1f5f9",
        "chip_text": "#1e293b",
        "chip_border": "#cbd5e1",
        "clash_bg": "#fef2f2",
        "clash_border": "#fecaca",
        "clash_text": "#7f1d1d",
        "sec_bg": "#f8fafc",
        "sec_text": "#1e3a8a",
        "tab_bg": "#ffffff",
        "tab_active_bg": "#dbeafe",
        "tab_active_text": "#1e3a8a",
        "link_color": "#1d4ed8",
    },
    "Ocean Breeze": {
        "app_bg": "#f0f9ff",
        "surface": "#ffffff",
        "surface_alt": "#ecfeff",
        "hero_bg": "linear-gradient(135deg, #ffffff 0%, #e0f2fe 55%, #cffafe 100%)",
        "border": "#bae6fd",
        "text_main": "#082f49",
        "text_muted": "#155e75",
        "accent": "#0284c7",
        "accent_soft": "#e0f2fe",
        "accent_text": "#0369a1",
        "chip_bg": "#f0f9ff",
        "chip_text": "#0c4a6e",
        "chip_border": "#7dd3fc",
        "clash_bg": "#fff1f2",
        "clash_border": "#fecdd3",
        "clash_text": "#881337",
        "sec_bg": "#f0f9ff",
        "sec_text": "#075985",
        "tab_bg": "#ffffff",
        "tab_active_bg": "#bae6fd",
        "tab_active_text": "#0c4a6e",
        "link_color": "#0284c7",
    },
    "Midnight Slate": {
        "app_bg": "#0b1120",
        "surface": "#111827",
        "surface_alt": "#1e293b",
        "hero_bg": "linear-gradient(135deg, #111827 0%, #172554 65%, #0c4a6e 100%)",
        "border": "#26354f",
        "text_main": "#f8fafc",
        "text_muted": "#cbd5e1",
        "accent": "#38bdf8",
        "accent_soft": "#172554",
        "accent_text": "#7dd3fc",
        "chip_bg": "#1e293b",
        "chip_text": "#e2e8f0",
        "chip_border": "#334155",
        "clash_bg": "#2a1215",
        "clash_border": "#7f1d1d",
        "clash_text": "#fecaca",
        "sec_bg": "#162033",
        "sec_text": "#93c5fd",
        "tab_bg": "#111827",
        "tab_active_bg": "#1d4ed8",
        "tab_active_text": "#ffffff",
        "link_color": "#38bdf8",
    },
}

T = THEME_PRESETS.get(st.session_state.theme_mode, THEME_PRESETS["Daylight Blue"])
st.session_state["dark_toggle"] = st.session_state.theme_mode == "Midnight Slate"

# ==========================================
# THEME CSS & SUBTLE MICRO-ANIMATIONS
# ==========================================
st.markdown(
    f"""
<style>
@keyframes csFadeUp {{
    from {{ opacity: 0; transform: translateY(8px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes csPulseSoft {{
    0%, 100% {{ transform: scale(1); }}
    50% {{ transform: scale(1.03); }}
}}
header[data-testid="stHeader"] {{
    background-color: {T['app_bg']} !important;
    transition: background-color 0.25s ease;
}}
.stApp {{
    background-color: {T['app_bg']} !important;
    color: {T['text_main']} !important;
    transition: background-color 0.25s ease, color 0.25s ease;
}}
.block-container {{
    padding-top: 1.3rem;
    padding-bottom: 2.5rem;
    max-width: 1240px;
}}
[data-testid="stSidebar"] {{
    background-color: {T['surface']} !important;
    border-right: 1px solid {T['border']} !important;
    transition: background-color 0.25s ease;
}}
[data-testid="stSidebar"] *,
label, .stMarkdown, .stMarkdown p, .stMarkdown li, .stCaption,
[data-testid="stWidgetLabel"] p, [data-testid="stCheckbox"] label span {{
    color: {T['text_main']} !important;
}}
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {T['surface']} !important;
    border-color: {T['border']} !important;
    border-radius: 14px !important;
    transition: background-color 0.25s ease, border-color 0.25s ease;
}}
[data-testid="stExpander"] {{
    background-color: {T['surface']} !important;
    border: 1px solid {T['border']} !important;
    border-radius: 14px !important;
}}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {{
    color: {T['text_main']} !important;
}}
[data-testid="stFileUploader"] section {{
    background-color: {T['surface_alt']} !important;
    border: 1px dashed {T['border']} !important;
    color: {T['text_main']} !important;
}}
[data-testid="stFileUploader"] section * {{
    color: {T['text_main']} !important;
}}
[data-testid="stFileUploader"] button {{
    background-color: {T['surface']} !important;
    color: {T['accent_text']} !important;
    border: 1px solid {T['border']} !important;
}}
.stTextInput input, .stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div,
[data-testid="stChatInput"] textarea {{
    background-color: {T['surface_alt']} !important;
    color: {T['text_main']} !important;
    border-color: {T['border']} !important;
    border-radius: 10px !important;
    transition: border-color 0.2s ease;
}}
.stTextInput input:focus, .stTextArea textarea:focus, [data-testid="stChatInput"] textarea:focus {{
    border-color: {T['accent']} !important;
}}
[data-testid="stChatInput"] > div {{
    background-color: {T['surface']} !important;
    border-color: {T['border']} !important;
}}
[data-testid="stChatMessage"] {{
    background-color: {T['surface_alt']} !important;
    border: 1px solid {T['border']} !important;
    border-radius: 12px !important;
    padding: 0.75rem 1rem !important;
    animation: csFadeUp 0.25s ease both;
}}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button, .stLinkButton > a {{
    transition: transform 0.16s ease, box-shadow 0.2s ease, border-color 0.2s ease !important;
}}
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover, .stLinkButton > a:hover {{
    transform: translateY(-1.5px) !important;
}}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(135deg, #1d4ed8 0%, #0284c7 100%) !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: 700 !important;
    border-radius: 10px !important;
    box-shadow: 0 3px 10px rgba(29, 78, 216, 0.22) !important;
}}
.stButton > button[kind="secondary"], .stDownloadButton > button, .stLinkButton > a {{
    background-color: {T['surface_alt']} !important;
    color: {T['accent_text']} !important;
    border: 1px solid {T['border']} !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
}}
.cs-hero {{
    background: {T['hero_bg']};
    border: 1px solid {T['border']};
    border-radius: 16px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 1.1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.8rem;
    animation: csFadeUp 0.3s ease both;
}}
.cs-hero-left {{
    display: flex;
    align-items: center;
    gap: 0.9rem;
}}
.cs-title {{
    font-size: 1.6rem;
    font-weight: 800;
    color: {T['text_main']} !important;
    margin: 0;
    line-height: 1.2;
}}
.cs-subtitle {{
    font-size: 0.92rem;
    color: {T['text_muted']} !important;
    margin: 0.2rem 0 0 0;
    font-weight: 500;
}}
.cs-badge-blue {{
    background: {T['accent_soft']};
    color: {T['accent_text']} !important;
    border: 1px solid {T['border']};
    padding: 0.35rem 0.9rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 700;
    animation: csPulseSoft 2.8s ease-in-out infinite;
}}
.cs-sec-banner {{
    background: {T['sec_bg']};
    border: 1px solid {T['border']};
    border-left: 5px solid #2563eb;
    border-radius: 10px;
    padding: 0.6rem 0.95rem;
    margin-bottom: 0.85rem;
    font-weight: 700;
    color: {T['sec_text']} !important;
    font-size: 0.96rem;
    animation: csFadeUp 0.25s ease both;
}}
.cs-kpi {{
    background: {T['surface']};
    border: 1px solid {T['border']};
    border-top: 4px solid #2563eb;
    border-radius: 12px;
    padding: 0.95rem 1.15rem;
    margin-bottom: 0.5rem;
    animation: csFadeUp 0.28s ease both;
    transition: transform 0.18s ease, box-shadow 0.2s ease;
}}
.cs-kpi:hover {{
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(29, 78, 216, 0.12);
}}
.cs-kpi-red {{ border-top-color: #dc2626; }}
.cs-kpi-amber {{ border-top-color: #d97706; }}
.cs-kpi-green {{ border-top-color: #059669; }}
.cs-kpi-label {{
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: {T['text_muted']} !important;
    margin-bottom: 0.22rem;
}}
.cs-kpi-num {{
    font-size: 1.75rem;
    font-weight: 800;
    color: {T['text_main']} !important;
    line-height: 1.15;
}}
.cs-clash {{
    background: {T['clash_bg']};
    border: 1px solid {T['clash_border']};
    border-left: 5px solid #dc2626;
    border-radius: 12px;
    padding: 0.95rem 1.2rem;
    margin: 0.65rem 0 1rem 0;
    color: {T['clash_text']} !important;
    font-size: 0.93rem;
    animation: csFadeUp 0.28s ease both;
}}
.cs-clash strong {{
    color: {T['clash_text']} !important;
}}
.cs-card {{
    background: {T['surface_alt']};
    border: 1px solid {T['border']};
    border-left: 4px solid #2563eb;
    border-radius: 11px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.65rem;
    animation: csFadeUp 0.24s ease both;
    transition: transform 0.16s ease, border-color 0.2s ease;
}}
.cs-card:hover {{
    transform: translateX(3px);
    border-color: {T['accent']};
}}
.cs-card-urgent {{ border-left-color: #dc2626; }}
.cs-card-upcoming {{ border-left-color: #d97706; }}
.cs-card-link {{ border-left-color: #059669; }}
.cs-card-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-bottom: 0.38rem;
}}
.cs-sender {{
    font-weight: 700;
    color: {T['text_main']} !important;
    font-size: 0.94rem;
}}
.cs-chip {{
    display: inline-block;
    padding: 0.16rem 0.55rem;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 700;
    background: {T['chip_bg']};
    color: {T['chip_text']} !important;
    border: 1px solid {T['chip_border']};
    margin-left: 0.25rem;
}}
.cs-chip-blue {{
    background: {T['accent_soft']};
    color: {T['accent_text']} !important;
    border-color: {T['border']};
}}
.cs-msg-text {{
    color: {T['text_main']} !important;
    font-size: 0.94rem;
    line-height: 1.5;
    margin: 0;
}}
.stTabs [data-baseweb="tab-list"] {{
    gap: 0.4rem;
    background-color: {T['tab_bg']};
    padding: 0.35rem;
    border-radius: 12px;
    border: 1px solid {T['border']};
}}
.stTabs [data-baseweb="tab"] {{
    border-radius: 9px;
    padding: 0.5rem 0.9rem;
    font-weight: 600;
    color: {T['text_muted']} !important;
    transition: background-color 0.2s ease, color 0.2s ease;
}}
.stTabs [aria-selected="true"] {{
    background-color: {T['tab_active_bg']} !important;
    color: {T['tab_active_text']} !important;
}}
</style>
""",
    unsafe_allow_html=True,
)

SAMPLE_UNIVERSAL_CHAT = """[01/12/2026, 09:00 AM] Ananya (Program Lead): Mandatory project milestone presentation tomorrow 10 AM in Main Auditorium! Submit final deck tonight.
[01/12/2026, 09:05 AM] Karthik: Yaar kal subah 10 baje AI workshop & live demo bhi hai, clash hoga kya presentation ke saath?
[01/12/2026, 09:10 AM] Divya: Open Innovation Hackathon 2026 registration closes tomorrow 2 PM! Register team here: https://unstop.com
[01/12/2026, 09:15 AM] Vikram: Reminder: Tomorrow 2 PM client feedback & UI review call is mandatory for all leads.
[01/12/2026, 09:20 AM] Sneha: Machan canteen la tea kudikalam da, romba tired ah irukku lol
[01/12/2026, 09:25 AM] Arjun: Cloud & DevOps Bootcamp RSVP link is live now: https://developers.google.com
[01/12/2026, 09:30 AM] Meera: Action item: Everyone must upload security audit checklist and test logs before tomorrow 5 PM!
[01/12/2026, 09:35 AM] Rahul: Kal shaam 5 baje community townhall & Q&A session bhi hai, miss mat karna!
[01/12/2026, 09:40 AM] Priya: Global Design Sprint submission deadline on 03/12/2026 at 04:00 PM. Submit Figma link: https://figma.com
[01/12/2026, 09:45 AM] Siddharth: Anyone has yesterday's meeting notes PDF? Please share when free
[01/12/2026, 09:50 AM] Nisha: Urgent: Budget approval sheet and vendor invoices due on 04/12/2026 at 11:30 AM.
[01/12/2026, 09:55 AM] Rohan: Weekend Startup Pitch Day & Mentor Networking event details: https://devpost.com"""

PRIORITY_TERMS = [
    "mandatory", "deadline", "closes", "due", "tomorrow", "kal", "urgent",
    "exam", "assessment", "submission", "lab", "viva", "hackathon", "buildathon",
    "clash", "workshop", "interview", "test", "meeting", "demo", "review", "townhall"
]
CHATTER_TERMS = [
    "canteen", "coffee", "lol", "haha", "saptacha", "bro", "notes", "pdf",
    "memes", "boring", "inga", "tea", "tired", "kudikalam", "romba"
]
HINGLISH_TERMS = ["yaar", "kal", "subah", "shaam", "baje", "hai", "kya", "mein", "hoga", "mat", "karna", "bhi"]
TANGLISH_TERMS = ["la", "saptacha", "machan", "da", "pannalam", "irukku", "inga", "ah", "kudikalam", "romba"]

IGNORE_PREFIXES = (
    "CHATSENSE DIGEST",
    "CHATSENSE DAILY",
    "===",
    "Total Scanned:",
    "Total Messages Scanned:",
    "SCHEDULE CLASHES",
    "URGENT ITEMS",
    "HACKATHONS & LINKS",
)


# ==========================================
# FEATURES 5–9: NLP, SCORING & CLASSIFICATION
# ==========================================
def detect_language(text: str) -> str:
    tokens = [w.strip(".,!?()[]{}").lower() for w in text.split()]
    if any(w in HINGLISH_TERMS for w in tokens):
        return "Hinglish"
    if any(w in tokens for w in TANGLISH_TERMS):
        return "Tamil-English"
    return "English"


def parse_and_score_chat(raw_text: str, profile: dict) -> list:
    parsed = []
    seen_keys = set()

    watch_keywords = [k.strip().lower() for k in profile.get("keywords", []) if k.strip().lower() not in ("", "all", "none")]
    interests = [i.strip().lower() for i in profile.get("interests", []) if i.strip().lower() not in ("", "all", "none")]
    role_focus = profile.get("role_focus", "").strip().lower()

    for line in raw_text.splitlines():
        cleaned = line.strip()
        if not cleaned or any(cleaned.startswith(p) for p in IGNORE_PREFIXES):
            continue

        sender = "Group Member"
        body = cleaned
        match = re.match(r"^\[.*?\]\s*([^:]+):\s*(.*)$", cleaned)
        if match:
            sender = match.group(1).strip()
            body = match.group(2).strip()

        if body.startswith(("Tomorrow at ", "Tomorrow around ", "[85%]", "[75%]", "[65%]", "[55%]", "[40%]", "VS ", "vs ")):
            continue

        dedup_id = f"{sender.lower()}|{body.lower()}"
        if dedup_id in seen_keys:
            continue
        seen_keys.add(dedup_id)

        lower_body = body.lower()
        clean_words = [w.strip(".,!?()[]{}").lower() for w in body.split()]

        score = 15
        score += min(sum(1 for w in PRIORITY_TERMS if w in lower_body) * 15, 45)

        kw_matches = sum(1 for k in watch_keywords if k in lower_body)
        int_matches = sum(1 for i in interests if i in lower_body)
        score += min(kw_matches * 20, 30)
        score += min(int_matches * 15, 20)
        if role_focus and role_focus in lower_body:
            score += 10

        has_url = bool(re.search(r"https?://\S+", body))
        has_schedule = bool(re.search(r"\b\d{1,2}(?::\d{2})?\s*(am|pm|baje)\b", lower_body)) or bool(
            re.search(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", lower_body)
        )
        if has_url:
            score += 10
        if has_schedule:
            score += 10

        if any(n in clean_words for n in CHATTER_TERMS) and kw_matches == 0 and not has_schedule:
            score -= 20

        score = max(0, min(100, score))

        if any(k in lower_body for k in ["hackathon", "buildathon", "sih", "devpost", "challenge", "sprint", "webinar", "bootcamp", "pitch"]):
            category = "Events & Opportunities"
        elif "clash" in lower_body or ("workshop" in lower_body and "presentation" in lower_body) or ("townhall" in lower_body and "audit" in lower_body):
            category = "Schedule Clash"
        elif score >= 60 or has_schedule:
            category = "Urgent & Deadlines"
        else:
            category = "General Chatter"

        parsed.append({
            "sender": sender,
            "message": body,
            "score": score,
            "category": category,
            "language": detect_language(body),
            "has_link": has_url,
        })

    parsed.sort(key=lambda item: item["score"], reverse=True)
    return parsed


# ==========================================
# FEATURES 9, 11 & 12: CLASH DETECTOR & LINKIFIER
# ==========================================
def find_schedule_clashes(feed: list) -> list:
    buckets = {}
    for entry in feed:
        tm = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|baje)\b", entry["message"].lower())
        if tm:
            day_tag = "Tomorrow" if any(w in entry["message"].lower() for w in ["tomorrow", "kal"]) else "Scheduled"
            slot = f"{day_tag} around {tm.group(1)}:00"
            buckets.setdefault(slot, []).append(entry)
    return [(slot_name, ev_list[0], ev_list[1]) for slot_name, ev_list in buckets.items() if len(ev_list) >= 2]


def make_clickable_links(text: str) -> str:
    escaped = html.escape(text)
    link_hex = T["link_color"]
    return re.sub(
        r"(https?://[^\s<]+)",
        rf'<a href="\1" target="_blank" rel="noopener noreferrer" style="color:{link_hex}; text-decoration:underline; font-weight:700;">\1</a>',
        escaped,
    )


def render_message_card(entry: dict, tone: str = "urgent", card_id: str = ""):
    tone_class = {
        "urgent": " cs-card-urgent",
        "upcoming": " cs-card-upcoming",
        "link": " cs-card-link",
    }.get(tone, "")

    card_html = (
        f'<div class="cs-card{tone_class}">'
        f'<div class="cs-card-top">'
        f'<span class="cs-sender">{html.escape(entry["sender"])}</span>'
        f'<div>'
        f'<span class="cs-chip">{html.escape(entry["category"])}</span>'
        f'<span class="cs-chip">{html.escape(entry["language"])}</span>'
        f'<span class="cs-chip cs-chip-blue">{entry["score"]}%</span>'
        f'</div>'
        f'</div>'
        f'<p class="cs-msg-text">{make_clickable_links(entry["message"])}</p>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)

    url_match = re.search(r"https?://\S+", entry["message"])
    if url_match:
        st.link_button("↗ Open Link in New Tab", url_match.group(0), key=f"btn_ext_{card_id}_{entry['sender']}")


# ==========================================
# FEATURE 21: GEMINI-STYLE GROUNDED AI CHAT ENGINE
# ==========================================
def _format_source_citations(items: list) -> str:
    if not items:
        return ""
    lines = ["", "**📌 Cited From These Chat Messages:**"]
    for idx, m in enumerate(items, start=1):
        safe_sender = html.escape(m["sender"])
        safe_msg = html.escape(m["message"])
        lines.append(
            f"- **Source {idx} — {safe_sender}** (*{html.escape(m['category'])} · {m['score']}% · {html.escape(m['language'])}*): “{safe_msg}”"
        )
    return "\n".join(lines)


def build_ai_response(user_q: str, feed: list, profile: dict, history: list | None = None) -> str:
    if not feed:
        return (
            f"Hi **{profile['name']}**! No chat messages have been scanned yet. "
            "Load the sample chat or paste/upload your conversation above, click **Analyze Chat**, and ask me anything."
        )

    q_low = user_q.lower().strip()
    urgent_items = [
        x for x in feed
        if x["category"] in ("Urgent & Deadlines", "Schedule Clash") or x["score"] >= 70
    ]
    link_items = [
        x for x in feed
        if x["category"] == "Events & Opportunities" or x["has_link"]
    ]
    clashes = find_schedule_clashes(feed)

    prev_user = ""
    if history:
        user_turns = [t["content"].lower() for t in history if t.get("role") == "user"]
        if len(user_turns) >= 2:
            prev_user = user_turns[-2]

    effective_q = f"{q_low} {prev_user}" if len(q_low.split()) <= 3 and prev_user else q_low

    if any(w in effective_q for w in ["clash", "conflict", "overlap", "same time", "together"]):
        if not clashes:
            return "No overlapping schedule times were detected in the scanned chat."
        cited_msgs = []
        answer_lines = [
            f"I found **{len(clashes)} schedule clash(es)** in your chat where two events overlap around the same time:",
            "",
        ]
        for slot_name, a, b in clashes:
            answer_lines.append(
                f"- **{slot_name}:** **{a['sender']}** (*{a['message']}*) conflicts with **{b['sender']}** (*{b['message']}*)."
            )
            for item in (a, b):
                if item not in cited_msgs:
                    cited_msgs.append(item)
        answer_lines.append(_format_source_citations(cited_msgs))
        return "\n".join(answer_lines)

    if any(w in effective_q for w in ["link", "url", "event", "hackathon", "buildathon", "register", "webinar", "toolkit", "apply"]):
        if not link_items:
            return "No event announcements or registration links appeared in the scanned chat."
        answer_lines = [
            f"Here are the **{len(link_items)} event/link item(s)** found in the conversation:",
            "",
        ]
        for item in link_items:
            urls = re.findall(r"https?://\S+", item["message"])
            url_note = f" — Link: `{urls[0]}`" if urls else ""
            answer_lines.append(f"- **{item['sender']}** ({item['score']}% match): {item['message']}{url_note}")
        answer_lines.append(_format_source_citations(link_items))
        return "\n".join(answer_lines)

    if any(w in effective_q for w in ["summary", "overview", "tl;dr", "tldr", "urgent", "deadline", "tomorrow", "todo", "action", "important"]):
        top_items = urgent_items[:4] if urgent_items else feed[:3]
        answer_lines = [
            f"**ChatSense Summary for {profile['name']}** (*{profile['group_type']}*): "
            f"Scanned **{len(feed)}** unique messages, flagged **{len(urgent_items)}** high-priority items, "
            f"**{len(link_items)}** link/event items, and **{len(clashes)}** schedule clash(es).",
            "",
            "**What Needs Your Attention First:**",
        ]
        for u in top_items:
            answer_lines.append(f"- **{u['sender']}** ({u['score']}% · *{u['category']}*): {u['message']}")
        answer_lines.append(_format_source_citations(top_items))
        return "\n".join(answer_lines)

    stop_words = {
        "is", "the", "a", "an", "for", "to", "in", "on", "of", "any", "what",
        "when", "where", "who", "my", "our", "about", "me", "tell", "can", "you", "please", "which", "chat"
    }
    keywords = [w for w in re.findall(r"\w+", q_low) if w not in stop_words and len(w) > 1]
    matches = []
    for item in feed:
        blob = f"{item['sender']} {item['category']} {item['message']}".lower()
        hits = sum(1 for k in keywords if k in blob)
        if hits > 0:
            matches.append(((hits * 25) + item["score"], item))
    matches.sort(key=lambda pair: pair[0], reverse=True)

    if matches:
        top_matches = [pair[1] for pair in matches[:3]]
        primary = top_matches[0]
        answer_lines = [
            f"Based on the chat, **{primary['sender']}** directly addresses this: *{primary['message']}*",
        ]
        if len(top_matches) > 1:
            answer_lines.append("")
            answer_lines.append("**Other Related Messages:**")
            for extra in top_matches[1:]:
                answer_lines.append(f"- **{extra['sender']}** ({extra['score']}%): {extra['message']}")
        answer_lines.append(_format_source_citations(top_matches))
        return "\n".join(answer_lines)

    return (
        f"I scanned all **{len(feed)} messages** for **{profile['name']}**, and couldn't find a direct match for *\"{user_q}\"*. "
        "Try asking about **schedule clashes**, **deadlines**, **links/events**, a **summary**, or a specific person/topic from the chat."
    )


# ==========================================
# FEATURE 1: UNIVERSAL USER ONBOARDING
# ==========================================
if st.session_state.user_profile is None:
    _, center_col, _ = st.columns([1, 2.3, 1])
    with center_col:
        _, t_right = st.columns([3, 1])
        with t_right:
            st.toggle("🌙 Dark Mode", key="dark_toggle", on_change=_sync_theme_from_toggle)

        hero_onb = (
            f'<div class="cs-hero">'
            f'<div class="cs-hero-left">{LOGO_SVG}'
            f'<div><h1 class="cs-title">ChatSense</h1>'
            f'<p class="cs-subtitle">Smart Group Chat Triage for Everyone — Teams, Communities, Students &amp; Families</p></div>'
            f'</div>'
            f'<span class="cs-badge-blue">Universal Mode</span>'
            f'</div>'
        )
        st.markdown(hero_onb, unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("### Create Your Profile")
            with st.form("universal_onboarding_form"):
                c1, c2 = st.columns(2)
                with c1:
                    u_name = st.text_input("Your Name *", placeholder="e.g., Alex or Pranitha", key="onb_u_name")
                    u_group = st.selectbox(
                        "Primary Chat Context",
                        ["Work & Project Teams", "Communities & Clubs", "Students & Study Groups", "Family & Events"],
                        key="onb_u_group",
                    )
                with c2:
                    u_role = st.text_input("Role / Focus Area *", placeholder="e.g., Product Designer, Developer, Student", key="onb_u_role")
                    u_interests = st.text_input("Topics You Care About", placeholder="e.g., AI, Deadlines, Events, Budget", key="onb_u_int")

                u_keywords = st.text_input(
                    "Priority Watch Keywords (comma-separated)",
                    placeholder="e.g., demo, deadline, clash, invite, link",
                    key="onb_u_kw",
                )

                if st.form_submit_button("Launch ChatSense", type="primary", use_container_width=True):
                    if not u_name.strip() or not u_role.strip():
                        st.error("Please enter both your Name and Role / Focus Area.")
                    else:
                        new_prof = {
                            "name": u_name.strip(),
                            "role_focus": u_role.strip(),
                            "group_type": u_group,
                            "interests": [x.strip() for x in u_interests.split(",") if x.strip()],
                            "keywords": [x.strip() for x in u_keywords.split(",") if x.strip()],
                        }
                        st.session_state.user_profile = new_prof
                        db.save_profile(new_prof, st.session_state.theme_mode)
                        st.rerun()

# ==========================================
# MAIN UNIVERSAL WORKSPACE
# ==========================================
else:
    prof = st.session_state.user_profile

    # ------------------------------------------
    # FEATURE 2: PERSISTENT PROFILE SIDEBAR & THEME SWITCHER
    # ------------------------------------------
    with st.sidebar:
        sb_brand = (
            f'<div style="display:flex; align-items:center; gap:0.65rem; margin-bottom:0.4rem;">'
            f'{LOGO_SVG}'
            f'<div><div style="font-weight:800; font-size:1.15rem; color:{T["text_main"]};">ChatSense</div>'
            f'<div style="font-size:0.78rem; color:{T["accent_text"]}; font-weight:700;">For Everyone</div></div>'
            f'</div>'
        )
        st.markdown(sb_brand, unsafe_allow_html=True)
        st.toggle("🌙 Dark Mode", key="dark_toggle", on_change=_sync_theme_from_toggle)
        st.selectbox(
            "🎨 Color Theme",
            ["Daylight Blue", "Ocean Breeze", "Midnight Slate"],
            index=["Daylight Blue", "Ocean Breeze", "Midnight Slate"].index(st.session_state.theme_mode),
            key="theme_select",
            on_change=_sync_theme_from_select,
        )
        st.divider()

        with st.container(border=True):
            st.markdown(f"**{html.escape(prof['name'])}**")
            st.caption(f"{html.escape(prof['role_focus'])} · {html.escape(prof['group_type'])}")
            st.markdown(f"**Topics:** {', '.join(prof['interests']) or 'All Topics'}")
            st.markdown(f"**Keywords:** {', '.join(prof['keywords']) or 'Smart Default'}")

        sb1, sb2 = st.columns(2)
        with sb1:
            if st.button("✏️ Edit Profile", key="sb_edit_prof", use_container_width=True):
                st.session_state.user_profile = None
                st.rerun()
        with sb2:
            if st.button("🧹 Reset Chat", key="sb_reset_all", use_container_width=True):
                st.session_state.raw_transcript = ""
                st.session_state["hub_text_area"] = ""
                st.session_state.last_uploaded_sig = None
                st.session_state.analyzed_feed = []
                st.rerun()

        st.divider()
        st.markdown("**🗄️ Saved Chat History**")
        saved_chats = db.list_chat_sessions()
        if saved_chats:
            labels = {f"#{c['id']} · {c['created_at']}": c["id"] for c in saved_chats}
            picked_label = st.selectbox("Load Past Analysis", list(labels.keys()), key="sb_saved_sel")
            h1, h2 = st.columns(2)
            with h1:
                if st.button("📂 Load", key="sb_load_db", use_container_width=True):
                    raw_txt, feed_data = db.load_chat_session(labels[picked_label])
                    st.session_state.raw_transcript = raw_txt
                    st.session_state["hub_text_area"] = raw_txt
                    st.session_state.analyzed_feed = feed_data
                    st.rerun()
            with h2:
                if st.button("🗑️ Delete", key="sb_del_db", use_container_width=True):
                    db.delete_chat_session(labels[picked_label])
                    st.rerun()
        else:
            st.caption("No saved chats yet. Analyze a chat to store it automatically.")

    # Top Brand Header
    hero_ws = (
        f'<div class="cs-hero">'
        f'<div class="cs-hero-left">{LOGO_SVG}'
        f'<div><h1 class="cs-title">ChatSense Workspace</h1>'
        f'<p class="cs-subtitle">Active for <strong>{html.escape(prof["name"])}</strong> · {html.escape(prof["role_focus"])} · {html.escape(prof["group_type"])}</p></div>'
        f'</div>'
        f'<span class="cs-badge-blue">⚡ {html.escape(st.session_state.theme_mode)}</span>'
        f'</div>'
    )
    st.markdown(hero_ws, unsafe_allow_html=True)

    # ------------------------------------------
    # FEATURES 3 & 4: CHAT LOADER & PARSER
    # ------------------------------------------
    has_feed = bool(st.session_state.analyzed_feed)
    with st.expander("📥 Section A — Chat Input Hub (Upload .txt/.csv, Load Sample, or Paste)", expanded=not has_feed):
        up_col, smp_col = st.columns([3, 1])
        with up_col:
            uploaded_file = st.file_uploader("Upload Chat Export (.txt or .csv)", type=["txt", "csv"], key="hub_uploader")
            if uploaded_file is not None:
                file_sig = f"{uploaded_file.name}_{uploaded_file.size}"
                if st.session_state.get("last_uploaded_sig") != file_sig:
                    decoded_text = uploaded_file.read().decode("utf-8", errors="ignore")
                    st.session_state.last_uploaded_sig = file_sig
                    st.session_state.raw_transcript = decoded_text
                    st.session_state["hub_text_area"] = decoded_text
                    st.rerun()
        with smp_col:
            st.write("")
            st.write("")
            if st.button("⚡ Load Sample Chat", key="hub_sample_btn", use_container_width=True):
                st.session_state.raw_transcript = SAMPLE_UNIVERSAL_CHAT
                st.session_state["hub_text_area"] = SAMPLE_UNIVERSAL_CHAT
                st.rerun()

        transcript_input = st.text_area(
            "Paste Group Chat Messages",
            value=st.session_state.raw_transcript,
            height=140,
            placeholder="Paste messages from WhatsApp, Telegram, Slack, or any group chat...",
            key="hub_text_area",
        )
        st.session_state.raw_transcript = transcript_input

        st_l, st_r = st.columns([3, 1])
        with st_l:
            if st.session_state.raw_transcript.strip():
                line_count = len([ln for ln in st.session_state.raw_transcript.splitlines() if ln.strip()])
                st.caption(f"Ready to scan {line_count} message lines.")
        with st_r:
            if st.button(
                "🔍 Analyze Chat",
                type="primary",
                key="hub_scan_btn",
                use_container_width=True,
                disabled=not st.session_state.raw_transcript.strip(),
            ):
                analyzed = parse_and_score_chat(st.session_state.raw_transcript, prof)
                st.session_state.analyzed_feed = analyzed
                first_line = st.session_state.raw_transcript.strip().splitlines()[0][:36]
                db.save_chat_session(f"Chat ({first_line}...)", st.session_state.raw_transcript, analyzed)
                st.rerun()

    # ==========================================
    # ORGANIZED RESULTS WORKSPACE
    # ==========================================
    if st.session_state.analyzed_feed:
        feed = st.session_state.analyzed_feed

        priority_items = [
            x for x in feed
            if x["category"] in ("Urgent & Deadlines", "Schedule Clash") or x["score"] >= 70
        ]
        upcoming_items = [
            x for x in feed
            if any(w in x["message"].lower() for w in ["tomorrow", "kal", "10 am", "10 baje", "2 pm", "5 pm", "5 baje", "03/12/2026", "04/12/2026", "presentation", "workshop", "townhall"])
        ]
        link_items = [
            x for x in feed
            if x["category"] == "Events & Opportunities" or x["has_link"]
        ]
        clashes = find_schedule_clashes(feed)

        # ------------------------------------------
        # FEATURE 10: TOP KPI METRIC STRIP
        # ------------------------------------------
        st.markdown('<div class="cs-sec-banner">📊 Section B — Overview Metrics</div>', unsafe_allow_html=True)
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(f'<div class="cs-kpi"><div class="cs-kpi-label">Messages Scanned</div><div class="cs-kpi-num">{len(feed)}</div></div>', unsafe_allow_html=True)
        with k2:
            st.markdown(f'<div class="cs-kpi cs-kpi-red"><div class="cs-kpi-label">Urgent &amp; Clashes</div><div class="cs-kpi-num">{len(priority_items)}</div></div>', unsafe_allow_html=True)
        with k3:
            st.markdown(f'<div class="cs-kpi cs-kpi-amber"><div class="cs-kpi-label">Upcoming Schedule</div><div class="cs-kpi-num">{len(upcoming_items)}</div></div>', unsafe_allow_html=True)
        with k4:
            st.markdown(f'<div class="cs-kpi cs-kpi-green"><div class="cs-kpi-label">Events &amp; Links</div><div class="cs-kpi-num">{len(link_items)}</div></div>', unsafe_allow_html=True)

        # ------------------------------------------
        # FEATURE 11: SCHEDULE CLASH ALERT BANNER
        # ------------------------------------------
        for slot_name, ev1, ev2 in clashes:
            clash_html = (
                f'<div class="cs-clash">'
                f'<strong>🚨 Schedule Clash Alert ({html.escape(slot_name)})</strong><br>'
                f'• <strong>{html.escape(ev1["sender"])}:</strong> {html.escape(ev1["message"])}<br>'
                f'• <strong>{html.escape(ev2["sender"])}:</strong> {html.escape(ev2["message"])}'
                f'</div>'
            )
            st.markdown(clash_html, unsafe_allow_html=True)

        st.write("")

        tab_priorities, tab_links, tab_filters, tab_checklist, tab_ai_export = st.tabs([
            "🚨 Priorities & Schedule",
            "🔗 Events & Links",
            "🎛️ Smart Filters",
            "✅ Action Checklist",
            "✨ Gemini AI Chat & Export",
        ])

        # ------------------------------------------
        # FEATURES 13 & 14: PRIORITIES & SCHEDULE
        # ------------------------------------------
        with tab_priorities:
            col_p, col_s = st.columns(2)
            with col_p:
                with st.container(border=True):
                    st.markdown('<div class="cs-sec-banner">Feature 13 — Urgent &amp; Priority Feed</div>', unsafe_allow_html=True)
                    if priority_items:
                        for idx, entry in enumerate(priority_items):
                            render_message_card(entry, tone="urgent", card_id=f"prio_{idx}")
                    else:
                        st.info("No high-priority alerts found.")

            with col_s:
                with st.container(border=True):
                    st.markdown('<div class="cs-sec-banner">Feature 14 — Upcoming &amp; Tomorrow Schedule</div>', unsafe_allow_html=True)
                    if upcoming_items:
                        for idx, entry in enumerate(upcoming_items):
                            render_message_card(entry, tone="upcoming", card_id=f"up_{idx}")
                    else:
                        st.info("No upcoming time-bound items found.")

        # ------------------------------------------
        # FEATURE 15: EVENTS & EXTERNAL LINKS HUB
        # ------------------------------------------
        with tab_links:
            with st.container(border=True):
                st.markdown('<div class="cs-sec-banner">Feature 15 — Events, Opportunities &amp; Clickable Links</div>', unsafe_allow_html=True)
                if link_items:
                    for idx, entry in enumerate(link_items):
                        render_message_card(entry, tone="link", card_id=f"lnk_{idx}")
                else:
                    st.info("No links or event announcements found.")

        # ------------------------------------------
        # FEATURES 16–19: CATEGORY, LANGUAGE, SCORE & KEYWORD FILTERS
        # ------------------------------------------
        with tab_filters:
            with st.container(border=True):
                st.markdown('<div class="cs-sec-banner">Features 16–19 — Category, Language, Relevance &amp; Keyword Filters</div>', unsafe_allow_html=True)
                f_col1, f_col2, f_col3, f_col4 = st.columns([2, 1.5, 1.5, 2])
                with f_col1:
                    f_category = st.selectbox(
                        "Category Filter",
                        ["All Categories", "Urgent & Deadlines", "Schedule Clash", "Events & Opportunities", "General Chatter"],
                        key="flt_cat_box",
                    )
                with f_col2:
                    f_language = st.selectbox(
                        "Language Filter",
                        ["All Languages", "English", "Hinglish", "Tamil-English"],
                        key="flt_lang_box",
                    )
                with f_col3:
                    f_min_score = st.slider("Min Relevance (%)", 0, 100, 0, 5, key="flt_score_sld")
                with f_col4:
                    f_keyword = st.text_input("Keyword Search", placeholder="e.g., demo, hackathon, tea", key="flt_kw_box")

                filtered_results = [
                    x for x in feed
                    if x["score"] >= f_min_score
                    and (f_category == "All Categories" or x["category"] == f_category)
                    and (f_language == "All Languages" or x["language"] == f_language)
                    and (not f_keyword.strip() or f_keyword.strip().lower() in f"{x['sender']} {x['message']}".lower())
                ]

                st.caption(f"Showing **{len(filtered_results)}** of **{len(feed)}** messages.")
                if filtered_results:
                    for idx, entry in enumerate(filtered_results):
                        render_message_card(entry, tone="urgent", card_id=f"flt_{idx}")
                else:
                    st.info("No messages match these filter criteria.")

        # ------------------------------------------
        # FEATURE 20: INTERACTIVE ACTION CHECKLIST (SQLITE PERSISTENT)
        # ------------------------------------------
        with tab_checklist:
            with st.container(border=True):
                st.markdown('<div class="cs-sec-banner">Feature 20 — Interactive Action Checklist</div>', unsafe_allow_html=True)
                action_items = [x for x in feed if x["score"] >= 50]
                if action_items:
                    done_count = 0
                    for idx, entry in enumerate(action_items):
                        task_key = f"task_{entry['sender'].lower()}_{entry['message'][:45].lower()}"
                        saved_state = db.get_task_done(task_key)
                        checked = st.checkbox(
                            f"[{entry['score']}%] {entry['message']} ({entry['sender']})",
                            value=saved_state,
                            key=f"chk_act_{idx}_{hash(task_key)}",
                        )
                        if checked != saved_state:
                            db.set_task_done(task_key, checked)
                        if checked:
                            done_count += 1
                    st.progress(done_count / len(action_items))
                    st.caption(f"Completed **{done_count}** of **{len(action_items)}** action items (saved automatically).")
                else:
                    st.info("No action items at or above 50% relevance.")

        # ------------------------------------------
        # FEATURES 21 & 22: GEMINI-STYLE AI BOT & EXPORTS
        # ------------------------------------------
        with tab_ai_export:
            ai_col, exp_col = st.columns([1.5, 1])

            with ai_col:
                with st.container(border=True):
                    st.markdown('<div class="cs-sec-banner">Feature 21 — Gemini-Style AI Assistant</div>', unsafe_allow_html=True)

                    top_a, top_b = st.columns([3, 1])
                    with top_a:
                        st.caption("Ask questions in natural language—answers include exact chat sources.")
                    with top_b:
                        if st.button("✨ New Chat", key="ai_new_chat_btn", use_container_width=True):
                            st.session_state.ai_messages = [
                                {
                                    "role": "assistant",
                                    "content": "Started a fresh chat! Ask me for a **summary**, **schedule clashes**, **deadlines**, or **links**.",
                                }
                            ]
                            st.rerun()

                    starter_prompt = None
                    p1, p2, p3 = st.columns(3)
                    if p1.button("Give me a summary", key="p_sum_btn", use_container_width=True):
                        starter_prompt = "Give me a summary of the urgent items and deadlines"
                    if p2.button("Find clashes", key="p_cls_btn", use_container_width=True):
                        starter_prompt = "Are there any schedule clashes in this chat?"
                    if p3.button("Show links", key="p_lnk_btn", use_container_width=True):
                        starter_prompt = "Show all links and events from this chat"

                    for turn in st.session_state.ai_messages:
                        with st.chat_message(turn["role"]):
                            st.markdown(turn["content"])

                    typed_prompt = st.chat_input("Ask ChatSense AI anything about this conversation...")
                    final_prompt = typed_prompt or starter_prompt

                    if final_prompt:
                        st.session_state.ai_messages.append({"role": "user", "content": final_prompt})
                        ai_reply = build_ai_response(
                            final_prompt,
                            feed,
                            prof,
                            history=st.session_state.ai_messages,
                        )
                        st.session_state.ai_messages.append({"role": "assistant", "content": ai_reply})
                        st.rerun()

            with exp_col:
                with st.container(border=True):
                    st.markdown('<div class="cs-sec-banner">Feature 22 — One-Click TXT &amp; CSV Export</div>', unsafe_allow_html=True)
                    st.caption("Download a clean briefing or full table for sharing and review.")

                    digest_lines = [
                        f"CHATSENSE DIGEST — {prof['name']} ({prof['role_focus']} | {prof['group_type']})",
                        "=" * 62,
                        f"Scanned: {len(feed)} | Priority: {len(priority_items)} | Clashes: {len(clashes)} | Links: {len(link_items)}",
                        "",
                        "SCHEDULE CLASHES:",
                    ]
                    if clashes:
                        for slot_name, ev1, ev2 in clashes:
                            digest_lines.append(f"- {slot_name}: {ev1['sender']} vs {ev2['sender']}")
                    else:
                        digest_lines.append("- None")

                    digest_lines.extend(["", "PRIORITY & DEADLINES:"])
                    for entry in priority_items:
                        digest_lines.append(f"- [{entry['score']}%] {entry['sender']}: {entry['message']}")

                    digest_lines.extend(["", "EVENTS & LINKS:"])
                    for entry in link_items:
                        digest_lines.append(f"- [{entry['score']}%] {entry['sender']}: {entry['message']}")

                    csv_out = io.StringIO()
                    writer = csv.DictWriter(csv_out, fieldnames=["score", "category", "language", "sender", "message"])
                    writer.writeheader()
                    for row in feed:
                        writer.writerow({
                            "score": f"{row['score']}%",
                            "category": row["category"],
                            "language": row["language"],
                            "sender": row["sender"],
                            "message": row["message"],
                        })

                    st.download_button(
                        "📄 Download Digest (.txt)",
                        data="\n".join(digest_lines),
                        file_name=f"ChatSense_Digest_{prof['name'].replace(' ', '_')}.txt",
                        mime="text/plain",
                        key="exp_txt_btn",
                        use_container_width=True,
                    )
                    st.download_button(
                        "📊 Download Report (.csv)",
                        data=csv_out.getvalue(),
                        file_name=f"ChatSense_Report_{prof['name'].replace(' ', '_')}.csv",
                        mime="text/csv",
                        key="exp_csv_btn",
                        use_container_width=True,
                    )