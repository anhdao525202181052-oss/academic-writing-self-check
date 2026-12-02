import streamlit as st
import re
from collections import Counter

# Page settings
st.set_page_config(
    page_title="Academic Writing Self-Check",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Academic Writing Self-Check")
st.caption("A free tool to review your English academic writing.")

st.info(
    "This tool checks writing quality indicators only. "
    "It cannot detect AI authorship or predict Turnitin AI scores."
)

# Text input
text = st.text_area(
    "Paste your English academic writing:",
    height=300,
    placeholder="Paste your essay, thesis, or research paper here..."
)


# Text processing
def split_sentences(content):
    return [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", content.strip())
        if s.strip()
    ]


def get_words(content):
    return re.findall(r"\b[A-Za-z']+\b", content)


def count_syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())

    if not word:
        return 0

    count = 0
    previous_vowel = False

    for char in word:
        is_vowel = char in "aeiouy"

        if is_vowel and not previous_vowel:
            count += 1

        previous_vowel = is_vowel

    if word.endswith("e") and count > 1:
        count -= 1

    return max(count, 1)


def readability_score(words, sentences):
    if not words or not sentences:
        return 0

    syllables = sum(count_syllables(w) for w in words)

    score = (
        206.835
        - 1.015 * (len(words) / len(sentences))
        - 84.6 * (syllables / len(words))
    )

    return round(score, 1)


# Main analysis
if st.button("🔍 Check My Writing", type="primary"):

    if not text.strip():
        st.warning("Please paste your writing first.")

    else:
        words = get_words(text)
        sentences = split_sentences(text)

        paragraphs = [
            p.strip()
            for p in re.split(r"\n\s*\n", text)
            if p.strip()
        ]

        word_count = len(words)
        sentence_count = len(sentences)
        paragraph_count = len(paragraphs)

        avg_length = (
            round(word_count / sentence_count, 1)
            if sentence_count else 0
        )

        score = readability_score(words, sentences)

        # Overview
        st.divider()
        st.header("📊 Writing Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Words", word_count)
        col2.metric("Sentences", sentence_count)
        col3.metric("Paragraphs", paragraph_count)
        col4.metric("Avg. Words/Sentence", avg_length)

        # Readability
        st.divider()
        st.header("📖 Readability Analysis")

        st.metric("Flesch Reading Ease", score)

        if score >= 60:
            st.success(
                "Your writing is relatively easy to read."
            )
        elif score >= 30:
            st.warning(
                "Your writing is fairly complex. "
                "Consider reviewing long sentences."
            )
        else:
            st.warning(
                "Your writing may be difficult to read. "
                "This is common in academic writing, "
                "but clarity is still important."
            )

        st.caption(
            "Readability is not an AI detection score. "
            "Academic texts often receive lower readability scores."
        )

        # Sentence review
        st.divider()
        st.header("🔎 Sentences to Review")

        flagged = []

        vague_phrases = [
            "it is important to note",
            "it should be noted",
            "in today's world",
            "plays a crucial role",
            "it is worth noting",
            "a wide range of",
            "various aspects",
            "in conclusion"
        ]

        for i, sentence in enumerate(sentences, start=1):

            sentence_words = get_words(sentence)
            reasons = []

            if len(sentence_words) > 30:
                reasons.append(
                    "Long sentence: more than 30 words."
                )

            if len(sentence_words) < 5:
                reasons.append(
                    "Short sentence: check whether the idea is complete."
                )

            for phrase in vague_phrases:
                if phrase in sentence.lower():
                    reasons.append(
                        f"Generic phrase found: '{phrase}'"
                    )

            if reasons:
                flagged.append((i, sentence, reasons))

        st.write(
            f"Sentences recommended for review: **{len(flagged)}**"
        )

        if not flagged:
            st.success(
                "No obvious sentence-level issues were found."
            )

        else:
            for number, sentence, reasons in flagged:

                with st.expander(
                    f"Sentence {number}: Review recommended"
                ):
                    st.write(sentence)

                    for reason in reasons:
                        st.write(f"• {reason}")

                    st.caption(
                        "Review the sentence for clarity and accuracy. "
                        "A flagged sentence is not evidence of AI writing."
                    )

        # Repeated words
        st.divider()
        st.header("🔁 Repeated Words")

        stop_words = {
            "the", "a", "an", "and", "or", "but",
            "of", "to", "in", "on", "for", "with",
            "is", "are", "was", "were", "be",
            "this", "that", "these", "those",
            "as", "by", "from", "at", "it",
            "its", "can", "may", "has", "have",
            "had", "been", "not", "which", "their"
        }

        clean_words = [
            w.lower()
            for w in words
            if w.lower() not in stop_words
            and len(w) > 3
        ]

        common_words = Counter(clean_words).most_common(10)

        if common_words:
            for word, count in common_words:
                st.write(f"**{word}**: {count} times")
        else:
            st.write("Not enough words to analyze repetition.")

        st.caption(
            "Repeated technical terms may be necessary in academic writing."
        )

        # Citation check
        st.divider()
        st.header("📚 Citation Reminder")

        citation_patterns = [
            r"\([A-Z][A-Za-z\-]+(?: et al\.)?,?\s+\d{4}[a-z]?\)",
            r"\[[0-9]+\]"
        ]

        citation_count = sum(
            len(re.findall(pattern, text))
            for pattern in citation_patterns
        )

        st.write(
            f"Possible in-text citations detected: **{citation_count}**"
        )

        if word_count > 300 and citation_count == 0:
            st.warning(
                "No common citation patterns were detected. "
                "Please check whether your sources are properly cited."
            )

        st.caption(
            "This is a basic pattern check, not a full citation audit. "
            "Some valid citation formats may not be detected."
        )

        # Final checklist
        st.divider()
        st.header("✅ Final Academic Writing Checklist")

        st.checkbox(
            "I understand the main argument of my writing."
        )

        st.checkbox(
            "I can explain the evidence and research methods."
        )

        st.checkbox(
            "The wording accurately reflects my own reasoning."
        )

        st.checkbox(
            "I have checked the original sources."
        )

        st.checkbox(
            "I have reviewed grammar, clarity, and citations."
        )

        st.success(
            "Writing review completed. "
            "Please use these results to review your work."
        )

        st.caption(
            "Academic Writing Self-Check | "
            "Free writing review tool | "
            "Not affiliated with Turnitin"
        )
