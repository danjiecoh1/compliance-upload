import streamlit as st

st.title("🎈 My new app")
st.write(
    "Let's start building! For help and inspiration, head over to [docs.streamlit.io](https://docs.streamlit.io/)."
)
# compliance_checker.py
"""
Streamlit compliance highlighter:
- Upload a .txt or paste text
- Rule-based regex + keyword highlight
- Optional embeddings-based semantic matching (commented/instructions included)
"""

import streamlit as st
import re
import json
from collections import defaultdict
import html
import uuid

# Optional: spaCy for sentence splitting (fast)
try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None

# Optional: for embeddings (example shows how to call OpenAI)
# pip install openai
# import openai

# ---------- Configuration ----------
CATEGORIES = {
    "PII": {
        "color": "#ffd54f",
        "keywords": [
            r"\bssn\b", r"social security number", r"\bpassport number\b",
            r"\bdate of birth\b", r"\bemail\b", r"\bphone\b", r"\baddress\b"
        ],
        "examples": ["social security number", "DOB", "email address"]
    },
    "GDPR / Data Privacy": {
        "color": "#ff8a80",
        "keywords": [
            r"\bpersonal data\b", r"\bdata subject\b", r"\bdata controller\b",
            r"\bconsent\b", r"\bright to be forgotten\b", r"\bdata retention\b"
        ],
        "examples": ["consent", "right to erasure", "data controller"]
    },
    "PHI / HIPAA": {
        "color": "#80d8ff",
        "keywords": [
            r"\bprotected health information\b", r"\bmedical record\b", r"\bPHI\b"
        ],
        "examples": ["medical record", "PHI"]
    },
    "AML / KYC": {
        "color": "#c5e1a5",
        "keywords": [
            r"\bknow your customer\b", r"\bKYC\b", r"\banti-?money-?laundering\b",
            r"\bsanction(s)?\b"
        ],
        "examples": ["KYC", "sanctions screening"]
    },
    "Export Controls": {
        "color": "#e1bee7",
        "keywords": [
            r"\bexport\b", r"\bbureau of industry and security\b", r"\bEAR\b", r"\bITAR\b"
        ],
        "examples": ["ITAR", "EAR", "export license"]
    },
    "Contract Terms (Indemnity/Liability)": {
        "color": "#b2ebf2",
        "keywords": [
            r"\bindemnif", r"\bliabilit", r"\bwarrant", r"\blimit(ed)? (liability|liabilities)\b"
        ],
        "examples": ["indemnify", "limit liability"]
    }
}

# Semantic concept prompts (for embeddings) - short descriptors
SEMANTIC_CONCEPTS = {
    "PII": "mentions personal identifying information such as social security number, passport, email, phone, or address",
    "GDPR / Data Privacy": "mentions personal data, data subject rights, consent, data controller, or retention",
    "PHI / HIPAA": "mentions protected health information, medical records, or healthcare identifiers",
    "AML / KYC": "mentions Know Your Customer, AML, sanctions or suspicious activity reporting",
    "Export Controls": "mentions export controls, EAR, ITAR, or licensing for restricted technology",
    "Contract Terms (Indemnity/Liability)": "mentions indemnity, liability, warranties, or limitation of liability"
}

# ---------- Helper functions ----------
def split_to_sentences(text):
    if nlp:
        doc = nlp(text)
        return [sent.text.strip() for sent in doc.sents]
    else:
        # fallback naive split
        return [s.strip() for s in re.split(r'(?<=[\.\?\!])\s+', text) if s.strip()]

def run_rule_based(sentences):
    results = []
    for i, s in enumerate(sentences):
        s_low = s.lower()
        matches = []
        for cat, cfg in CATEGORIES.items():
            for patt in cfg["keywords"]:
                try:
                    if re.search(patt, s_low, flags=re.IGNORECASE):
                        matches.append(cat)
                        break
                except re.error:
                    # ignore bad regex
                    continue
        if matches:
            results.append({"index": i, "text": s, "categories": matches, "source": "rule"})
    return results

# Placeholder for embeddings similarity
def embedding_match(sentences, threshold=0.78):
    """
    Example placeholder: compute embedding similarity sentence <-> concept.
    To enable: replace with real embedding calls (OpenAI, Cohere, etc.),
    compute cosine similarity and append matches when similarity > threshold.
    """
    # Pseudocode / instructions (DO NOT run):
    # 1) Call embedding API for each sentence and each concept prompt.
    # 2) Compute cosine similarity.
    # 3) If sim > threshold => match.
    matches = []
    # Not implemented locally (no external calls in this script).
    return matches

def merge_results(rule_hits, semantic_hits):
    merged = { (h["index"], h["text"]) : dict(h) for h in rule_hits }
    # integrate semantic hits
    for h in semantic_hits:
        key = (h["index"], h["text"])
        if key in merged:
            merged[key]["categories"] = list(set(merged[key]["categories"] + h.get("categories", [])))
            merged[key]["source"] += ",sem"
        else:
            merged[key] = dict(h)
    return list(merged.values())

def build_annotated_html(text, sentences, matches):
    """
    Wrap matched sentences in <span class='highlight cat-...'>...</span>
    Provide legend and jump links.
    """
    # Map sentence index to categories
    idx_to_cats = {m["index"]: m["categories"] for m in matches}
    pieces = []
    for idx, sent in enumerate(sentences):
        safe = html.escape(sent)
        if idx in idx_to_cats:
            cats = idx_to_cats[idx]
            # choose primary color (first category)
            primary = cats[0]
            color = CATEGORIES[primary]["color"]
            cat_list = " | ".join(cats)
            span_id = f"hit-{idx}-{uuid.uuid4().hex[:6]}"
            pieces.append(f"<span id='{span_id}' class='highlight' style='background:{color};' title='{cat_list}'>{safe}</span>")
        else:
            pieces.append(safe)
    content = " ".join(pieces)
    # build legend
    legend_items = []
    for cat, cfg in CATEGORIES.items():
        legend_items.append(f"<li><span style='display:inline-block;width:14px;height:14px;background:{cfg['color']};margin-right:6px;border-radius:2px;'></span>{cat}</li>")
    legend_html = "<ul>" + "".join(legend_items) + "</ul>"

    html_page = f"""
    <html>
    <head>
      <meta charset='utf-8'>
      <style>
        body {{ font-family: Arial, sans-serif; padding: 20px; line-height: 1.45; }}
        .legend {{ position: fixed; right: 20px; top: 20px; background: #fff; border: 1px solid #ddd; padding: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); max-width: 220px; }}
        .highlight {{ padding: 0.05em 0.15em; border-radius: 3px; }}
      </style>
    </head>
    <body>
      <div class='legend'><h4>Matches</h4>{legend_html}</div>
      <div class='document'>{content}</div>
    </body>
    </html>
    """
    return html_page

# ---------- Streamlit UI ----------
st.set_page_config(page_title="Compliance Highlighter", layout="wide")
st.title("Compliance Verbiage Highlighter — quick prototype")
st.markdown("Upload a text file or paste text. The app finds rule-based keyword matches and (optionally) semantic matches using embeddings.")

with st.sidebar:
    st.header("Options")
    use_semantic = st.checkbox("Enable semantic matching (requires embeddings API)", value=False)
    semantic_threshold = st.slider("Semantic threshold (if enabled)", 0.5, 0.95, 0.78)
    st.markdown("Categories scanned:")
    for cat in CATEGORIES:
        st.write(f"- {cat}")

# Input area
uploaded = st.file_uploader("Upload .txt or paste text", type=["txt"])
text_input = st.text_area("Or paste text here", height=300)

text = ""
if uploaded:
    raw = uploaded.read()
    try:
        text = raw.decode("utf-8")
    except Exception:
        text = str(raw)

if text_input and not text:
    text = text_input

if not text:
    st.info("Paste or upload text to begin.")
    st.stop()

# Processing
sentences = split_to_sentences(text)
rule_hits = run_rule_based(sentences)

semantic_hits = []
if use_semantic:
    st.info("Running semantic matching... (you must configure embeddings in code)")
    # Here you should call the embedding provider
    # Example using OpenAI embeddings (pseudocode):
    #   from openai import OpenAI
    #   client = OpenAI(api_key=...)
    #   sentence_embs = client.embeddings.create(input=sentences, model="text-embedding-3-small")...
    # Then calculate cosine similarity vs. concept embeddings for SEMANTIC_CONCEPTS
    # For demo, we do not call external APIs.
    semantic_hits = embedding_match(sentences, threshold=semantic_threshold)

all_matches = merge_results(rule_hits, semantic_hits)

# Show summary
counts = defaultdict(int)
for m in all_matches:
    for c in m["categories"]:
        counts[c] += 1

col1, col2 = st.columns([3,1])
with col1:
    st.subheader("Annotated document")
    annotated = build_annotated_html(text, sentences, all_matches)
    st.components.v1.html(annotated, height=700, scrolling=True)

with col2:
    st.subheader("Summary")
    if counts:
        for cat, c in sorted(counts.items(), key=lambda x:-x[1]):
            st.write(f"- **{cat}** — {c} hit(s)")

    else:
        st.write("No matches found by rule-based scanner.")

    st.markdown("---")
    if st.button("Download annotated HTML"):
        st.download_button("Download HTML", annotated, file_name="annotated_document.html", mime="text/html")

    if st.button("Export matches JSON"):
        st.download_button("Download JSON", json.dumps(all_matches, indent=2), file_name="matches.json", mime="application/json")

st.markdown("### Notes")
st.markdown("""
- This prototype uses **rule-based** regex/keyword matching by default (fast & transparent).
- To catch **paraphrases**, enable embeddings and connect an embeddings API (OpenAI/Cohere/local model). Compute cosine similarity between sentence embeddings and concept prompts.
- Add domain-specific regex and negative rules to reduce false positives.
""")
