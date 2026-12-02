import streamlit as st
import re
import io
from collections import Counter
from docx import Document
from pypdf import PdfReader

st.set_page_config(
    page_title="Academic Writing Assistant 4.0",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Academic Writing Assistant 4.0")
st.caption("AI Detection thử nghiệm & Academic Writing Review")

st.warning(
    "AI Detection chỉ mang tính thử nghiệm. "
    "Kết quả không phải phần trăm AI của Turnitin "
    "và không chứng minh văn bản do AI hay con người viết."
)

MODEL_NAME = "openai-community/roberta-base-openai-detector"

HEADINGS = {
    "abstract", "introduction", "literature review",
    "methodology", "methods", "results",
    "discussion", "conclusion", "references",
    "keywords", "background"
}

SUGGESTIONS = {
    "it is important to note that": (
        "State the main point directly."
    ),
    "in today's world": (
        "Provide a specific research context."
    ),
    "plays a crucial role": (
        "Explain the specific effect or contribution."
    ),
    "a wide range of": (
        "Name the categories or examples."
    ),
    "various aspects": (
        "Identify the specific aspects being discussed."
    ),
    "it is worth noting that": (
        "Explain the finding directly and why it matters."
    ),
    "in order to": (
        "Consider using 'to' if the meaning stays the same."
    )
}


def read_file(file):
    data = io.BytesIO(file.getvalue())

    if file.name.lower().endswith(".docx"):
        doc = Document(data)

        parts = [
            p.text for p in doc.paragraphs
            if p.text.strip()
        ]

        for table in doc.tables:
            for row in table.rows:
                parts.append(
                    " | ".join(cell.text for cell in row.cells)
                )

        return "\n\n".join(parts)

    reader = PdfReader(data)

    return "\n\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def get_words(text):
    return re.findall(
        r"\b[A-Za-z]+(?:'[A-Za-z]+)?\b",
        text
    )


def get_sentences(text):
    lines = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        heading = re.sub(
            r"^\d+(?:\.\d+)*\s*",
            "",
            line
        ).rstrip(".:").lower()

        if heading in HEADINGS:
            continue

        lines.append(line)

    combined = " ".join(lines)

    return [
        s.strip()
        for s in re.split(
            r"(?<=[.!?])\s+",
            combined
        )
        if s.strip()
    ]


def get_paragraphs(text):
    blocks = re.split(r"\n\s*\n", text)

    return [
        p.strip()
        for p in blocks
        if len(get_words(p)) >= 25
    ]


def review_sentence(sentence):
    issues = []
    words = get_words(sentence)

    if len(words) > 30:
        issues.append(
            "Câu dài hơn 30 từ. Kiểm tra xem có thể "
            "chia thành hai ý rõ ràng hơn không."
        )

    if len(words) < 5:
        issues.append(
            "Câu ngắn. Kiểm tra xem ý đã đầy đủ chưa."
        )

    for phrase, suggestion in SUGGESTIONS.items():
        if phrase in sentence.lower():
            issues.append(
                f"'{phrase}' → {suggestion}"
            )

    return issues


@st.cache_resource(show_spinner=False)
def load_detector():
    from transformers import pipeline

    return pipeline(
        "text-classification",
        model=MODEL_NAME,
        device=-1
    )


def detect_ai(text):
    detector = load_detector()

    result = detector(
        text,
        truncation=True,
        max_length=512,
        top_k=None
    )

    if result and isinstance(result[0], list):
        result = result[0]

    return {
        item["label"].lower(): float(item["score"])
        for item in result
    }


def get_ai_score(scores):
    for label in ("fake", "label_1"):
        if label in scores:
            return scores[label]

    return None


tab1, tab2 = st.tabs([
    "📄 Upload tài liệu",
    "✍️ Dán văn bản"
])

with tab1:
    uploaded = st.file_uploader(
        "Tải bài viết Word/PDF",
        type=["docx", "pdf"]
    )

with tab2:
    pasted = st.text_area(
        "Dán bài viết tiếng Anh",
        height=250
    )

text = pasted.strip()

if uploaded is not None:
    try:
        text = read_file(uploaded)
        st.caption(f"Tài liệu: {uploaded.name}")
    except Exception as error:
        st.error(f"Lỗi đọc file: {error}")
        st.stop()

if st.button("🚀 Phân tích bài viết", type="primary"):

    if not text.strip():
        st.warning("Vui lòng nhập văn bản trước.")
        st.stop()

    words = get_words(text)
    sentences = get_sentences(text)
    paragraphs = get_paragraphs(text)

    if not words:
        st.warning("Không tìm thấy từ tiếng Anh.")
        st.stop()

    report = ["ACADEMIC WRITING ASSISTANT REPORT", ""]

    st.divider()
    st.header("📊 Tổng quan")

    c1, c2, c3 = st.columns(3)

    c1.metric("Số từ", len(words))
    c2.metric("Số câu", len(sentences))
    c3.metric("Đoạn đủ dài", len(paragraphs))

    report.append(f"Words: {len(words)}")
    report.append(f"Sentences: {len(sentences)}")

    # AI DETECTION
    st.divider()
    st.header("🤖 AI Detection (Experimental)")

    st.info(
        "Model được huấn luyện với văn bản GPT-2. "
        "Điểm số là xác suất phân loại nội bộ của model, "
        "không phải tỷ lệ nội dung do AI tạo ra."
    )

    if len(words) < 50:
        st.warning(
            "Văn bản quá ngắn để kiểm tra có ý nghĩa."
        )

    else:
        try:
            with st.spinner("Đang tải và chạy AI model..."):
                sample = text[:12000]
                scores = detect_ai(sample)
                ai_score = get_ai_score(scores)

            if ai_score is not None:
                st.metric(
                    "Model score: GPT-2-like",
                    f"{ai_score * 100:.1f}%"
                )

                st.progress(
                    min(max(ai_score, 0.0), 1.0)
                )

                report.append(
                    f"Experimental model score: "
                    f"{ai_score * 100:.1f}%"
                )

                st.caption(
                    "Không được diễn giải điểm này "
                    "thành % AI của toàn bài."
                )

            else:
                st.warning(
                    "Không xác định được nhãn Fake "
                    "trong kết quả model."
                )
                st.json(scores)

        except Exception as error:
            st.error(
                "AI model chưa chạy được trên máy chủ. "
                "Các chức năng rà soát khác vẫn hoạt động."
            )
            st.caption(str(error))

    # PARAGRAPH REVIEW
    st.divider()
    st.header("🔍 Kiểm tra từng đoạn")

    if not paragraphs:
        st.info("Chưa có đoạn văn đủ dài để phân tích.")

    else:
        st.caption(
            "Mỗi đoạn cần ít nhất 50 từ để chạy model. "
            "Không dùng kết quả để kết luận về tác giả."
        )

        if st.checkbox("Chạy AI model cho từng đoạn"):
            try:
                with st.spinner("Đang phân tích từng đoạn..."):
                    for i, paragraph in enumerate(
                        paragraphs[:10], 1
                    ):
                        if len(get_words(paragraph)) < 50:
                            continue

                        scores = detect_ai(paragraph)
                        score = get_ai_score(scores)

                        with st.expander(f"Đoạn {i}"):
                            st.write(paragraph)

                            if score is not None:
                                st.write(
                                    "GPT-2-like model score: "
                                    f"{score * 100:.1f}%"
                                )

            except Exception as error:
                st.warning(
                    "Không thể phân tích từng đoạn."
                )
                st.caption(str(error))

    # WRITING ASSISTANT
    st.divider()
    st.header("✍️ Writing Assistant")

    st.write(
        "Các gợi ý bên dưới giúp bà tự chỉnh "
        "câu văn rõ ràng và chính xác hơn."
    )

    flagged = []

    for i, sentence in enumerate(sentences, 1):
        issues = review_sentence(sentence)

        if issues:
            flagged.append((i, sentence, issues))

    st.metric("Câu cần xem lại", len(flagged))

    report.append("\nWRITING REVIEW")

    if not flagged:
        st.success(
            "Chưa phát hiện vấn đề theo các quy tắc hiện tại."
        )

    for number, sentence, issues in flagged:
        with st.expander(f"Câu {number}"):
            st.write("**Original sentence:**")
            st.write(sentence)

            st.write("**Suggestions:**")

            for issue in issues:
                st.info(issue)

            st.text_area(
                "Your revised sentence:",
                value=sentence,
                key=f"revision_{number}"
            )

        report.append(f"\nSentence {number}: {sentence}")
        report.extend(f"- {issue}" for issue in issues)

    # WORD REPETITION
    st.divider()
    st.header("🔁 Từ xuất hiện nhiều")

    stop_words = {
        "the", "and", "for", "with", "this",
        "that", "from", "have", "been",
        "were", "which", "their", "they",
        "will", "would", "could", "should",
        "into", "about", "there", "these"
    }

    frequent = Counter(
        word.lower()
        for word in words
        if len(word) > 3
        and word.lower() not in stop_words
    ).most_common(10)

    for word, count in frequent:
        st.write(f"**{word}**: {count} lần")

    st.caption(
        "Không cần thay các thuật ngữ chuyên môn "
        "chỉ vì chúng xuất hiện nhiều lần."
    )

    # CITATIONS
    st.divider()
    st.header("📚 Kiểm tra trích dẫn")

    citation_patterns = [
        r"\([A-Z][A-Za-z-]+(?: et al\.)?,?\s+\d{4}[a-z]?\)",
        r"\[\d+(?:\s*[-,]\s*\d+)*\]"
    ]

    citations = sum(
        len(re.findall(pattern, text))
        for pattern in citation_patterns
    )

    st.metric("Trích dẫn nhận diện được", citations)

    st.caption(
        "Đây chỉ là kiểm tra mẫu trích dẫn, "
        "không xác minh nguồn có thật hay không."
    )

    # DOWNLOAD
    st.divider()
    st.header("📥 Xuất báo cáo")

    report.extend([
        "",
        "DISCLAIMER:",
        "AI detection is experimental.",
        "Scores do not predict Turnitin results.",
        "A flagged sentence is not proof of AI authorship."
    ])

    st.download_button(
        "📥 Tải báo cáo",
        data="\n".join(report).encode("utf-8"),
        file_name="academic_writing_report.txt",
        mime="text/plain"
    )

    st.success("✅ Phân tích hoàn tất!")
