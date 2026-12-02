import streamlit as st
import re
from collections import Counter

st.set_page_config(
    page_title="Academic Writing Self-Check",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Academic Writing Self-Check")
st.caption(
    "Review your English academic writing before submission."
)

st.info(
    "⚠️ This tool does not reproduce or predict Turnitin's AI score. "
    "It only provides writing-review indicators to help you review your own work."
)

text = st.text_area(
    "Paste your English academic writing here:",
    height=350,
    placeholder="Paste your essay, report, thesis section, or paper here..."
)

def split_sentences(content):
    return [
        s.strip()
        for s in re.split(r'(?<=[.!?])\s+', content.strip())
        if s.strip()
    ]

def count_syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())

    if not word:
        return 0

    vowels = "aeiouy"
    count = 0
    previous_vowel = False

    for char in word:
        is_vowel = char in vowels
        if is_vowel and not previous_vowel:
            count += 1
        previous_vowel = is_vowel

    if word.endswith("e") and count > 1:
        count -= 1

    return max(count, 1)

def readability_score(words, sentences):
    if not words or not sentences:
        return 0

    syllables = sum(count_syllables(word) for word in words)

    score = (
        206.835
        - 1.015 * (len(words) / len(sentences))
        - 84.6 * (syllables / len(words))
    )

    return round(score, 1)

if st.button("🔍 Check my writing", type="primary"):

    if not text.strip():
        st.warning("Please paste some English writing first.")

    else:
        words = re.findall(r"\b[A-Za-z']+\b", text)
        sentences = split_sentences(text)
        paragraphs = [
            p.strip()
        
