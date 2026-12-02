import streamlit as st
import re
import io
from collections import Counter
from docx import Document
from pypdf import PdfReader

st.set_page_config(
    page_title="Academic Writing Self-Check",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Academic Writing Self-Check 2.0")
st.caption("Your free English academic writing review assistant.")

st.info(
    "This tool reviews writing quality. "
    "It does not calculate AI percentages or predict Turnitin results."
)

# -------------------------
# FILE READING
# -------------------------

def read_file(file):
    if file is None:
        return ""

    if file.name.lower().endswith(".docx"):
        doc = Document(io.BytesIO(file.getvalue()))
        return "\n\n".join(
            p.text for p in doc.paragraphs if p.text.strip()
        )

    if file.name.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file.getvalue()))
        return "\n\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    return ""


# -------------------------
# TEXT ANALYSIS
# -------------------------

def get_words(text):
    return re.findall(r"\b[A-Za-z']+\b", text)


def get_sentences(text):
    return [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", text.strip())
        if s.strip()
    ]


def count_syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())

    if not word:
        return 0

    count = 0
    previous = False

    for char in word:
        current = char in "aeiouy"

        if current and not previous:
            count += 1

        previous = current

    if word.endswith("e") and count > 1:
        count -= 1

    return max(count, 1)


def readability(words, sentences):
    if not words or not sentences:
        return 0

    syllables = sum(count_syllables(w) for w in words)

    score = (
        206.835
        - 1.015 * len(words) / len(sentences)
        - 84.6 * syllables / len(words)
    )

    return round(score, 1)


# -------------------------
# INPUT
# -------------------------

tab1, tab2 = st.tabs([
    "📄 Upload Document",
    "📝 Paste Text"
])

with tab1:
    uploaded_file = st.file_uploader(
        "Upload your academic paper",
        type=["docx", "pdf"]
    )

with tab2:
    pasted_text = st.text_area(
        "Paste your English writing",
        height=250
    )

file_text = ""

if uploaded_file is not None:
    try:
        file_text = read_file(uploaded_file)
    except Exception as e:
        st.error(f"Could not read the file: {e}")

if file_text and pasted_text.strip():
    st.caption("Both inputs found. The uploaded file will be analyzed.")

text = file_text if file_text else pasted_text

# -------------------------
# MAIN BUTTON
# -------------------------

if st.button("🔍 Analyze My Writing", type="primary"):

    if not text.strip():
        st.warning("Please upload a file or paste some text.")

    else:
        words = get_words(text)
        sentences = get_sentences(text)

        paragraphs = [
            p.strip()
            for p in re.split(r"\n\s*\n", text)
            if p.strip()
        ]

        if not words:
            st.warning("No English words were detected.")
            st.stop()

        word_count = len(words)
        sentence_count = len(sentences)
        paragraph_count = len(paragraphs)

        avg_length = (
            round(word_count / sentence_count, 1)
            if sentence_count else 0
        )

        score = readability(words, sentences)

        report = []

        # OVERVIEW
        st.divider()
        st.header("📊 Writing Overview")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Words", word_count)
        c2.metric("Sentences", sentence_count)
        c3.metric("Paragraphs", paragraph_count)
        c4.metric("Avg. Words/Sentence", avg_length)

        report.append("ACADEMIC WRITING SELF-CHECK REPORT")
        report.append(f"Words: {word_count}")
        report.append(f"Sentences: {sentence_count}")
        report.append(f"Paragraphs: {paragraph_count}")
        report.append(f"Average sentence length: {avg_length}")

        # READABILITY
        st.divider()
        st.header("📖 Readability")

        st.metric("Flesch Reading Ease", score)

        if score >= 60:
            st.success("Relatively easy to read.")
        elif score >= 30:
            st.warning("Fairly complex writing.")
        else:
            st.warning(
                "Difficult to read. Academic writing can naturally "
                "be complex, but clarity is important."
            )

        st.caption(
            "Readability is not an AI detection score."
        )

        report.append(f"Readability score: {score}")

        # SENTENCE ANALYSIS
        st.divider()
        st.header("🔎 Sentence Review")

        vague_phrases = {
            "it is important to note":
                "Explain the specific point directly.",
            "plays a crucial role":
                "Describe the actual role or effect.",
            "in today's world":
                "Provide relevant context instead.",
            "a wide range of":
                "Specify the categories where possible.",
            "various aspects":
                "Name the specific aspects.",
            "it should be noted":
                "State the finding directly.",
            "it is worth noting":
                "Explain why the finding matters."
        }

        flagged = []

        for i, sentence in enumerate(sentences, 1):
            sentence_words = get_words(sentence)
            reasons = []

            if len(sentence_words) > 30:
                reasons.append(
                    "Long sentence. Check whether it contains "
                    "multiple ideas that could be separated."
                )

            if len(sentence_words) < 5:
                reasons.append(
                    "Short sentence. Check whether the idea is complete."
                )

            for phrase, suggestion in vague_phrases.items():
                if phrase in sentence.lower():
                    reasons.append(
                        f"Phrase: '{phrase}'. {suggestion}"
                    )

            if reasons:
                flagged.append((i, sentence, reasons))

        st.write(
            f"Sentences to review: **{len(flagged)}**"
        )

        report.append("\nSENTENCE REVIEW")

        if not flagged:
            st.success("No obvious sentence-level issues detected.")
            report.append("No obvious sentence-level issues detected.")

        for number, sentence, reasons in flagged:
            with st.expander(f"Sentence {number}"):
                st.write(sentence)

                for reason in reasons:
                    st.info(reason)

            report.append(f"\nSentence {number}: {sentence}")

            for reason in reasons:
                report.append(f"- {reason}")

        st.caption(
            "These flags indicate possible writing issues, "
            "not evidence that a sentence was generated by AI."
        )

        # REPETITION
        st.divider()
        st.header("🔁 Repeated Words")

        stop_words = {
            "the", "and", "for", "with", "this",
            "that", "from", "have", "been",
            "were", "which", "their", "they",
            "will", "would", "could", "should",
            "into", "about", "there", "these"
        }

        clean_words = [
            w.lower()
            for w in words
            if len(w) > 3
            and w.lower() not in stop_words
        ]

        common = Counter(clean_words).most_common(10)

        for word, count in common:
            st.write(f"**{word}**: {count}")

        report.append("\nFREQUENT WORDS")

        for word, count in common:
            report.append(f"{word}: {count}")

        st.caption(
            "Repeated research terms may be necessary. "
            "Do not replace technical terms just to avoid repetition."
        )

        # CITATIONS
        st.divider()
        st.header("📚 Citation Review")

        citation_patterns = [
            r"\([A-Z][A-Za-z\-]+(?: et al\.)?,?\s+\d{4}[a-z]?\)",
            r"\[\d+\]"
        ]

        citation_count = sum(
            len(re.findall(pattern, text))
            for pattern in citation_patterns
        )

        st.metric("Possible Citations", citation_count)

        if word_count > 300 and citation_count == 0:
            st.warning(
                "No common citation patterns detected. "
                "Please verify your references."
            )

        st.caption(
            "This is a basic citation check. "
            "It cannot verify whether references are authentic."
        )

        report.append(
            f"\nPossible citations detected: {citation_count}"
        )

        # FINAL CHECKLIST
        st.divider()
        st.header("✅ Academic Writing Checklist")

        st.checkbox("I understand every main argument.")
        st.checkbox("I can explain my research methods.")
        st.checkbox("I verified my sources.")
        st.checkbox("The writing reflects my own reasoning.")
        st.checkbox("I reviewed grammar and clarity.")

        # DOWNLOAD
        st.divider()
        st.header("📥 Download Report")

        report.append(
            "\nDisclaimer: This report does not determine "
            "AI authorship or predict Turnitin results."
        )

        report_text = "\n".join(report)

        st.download_button(
            label="📥 Download Analysis Report",
            data=report_text.encode("utf-8"),
            file_name="academic_writing_report.txt",
            mime="text/plain"
        )

        st.success("Writing analysis completed!")
