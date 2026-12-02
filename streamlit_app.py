import streamlit as st
import re
import io
from collections import Counter
from docx import Document
from pypdf import PdfReader

st.set_page_config(
    page_title="Academic Writing Self-Check 3.0",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Academic Writing Self-Check 3.0")
st.caption("Trợ lý rà soát bài viết học thuật tiếng Anh miễn phí")

st.info(
    "Công cụ hỗ trợ kiểm tra chất lượng bài viết. "
    "Không xác định tác giả là AI hay con người "
    "và không dự đoán phần trăm AI của Turnitin."
)

HEADINGS = {
    "abstract", "introduction", "background",
    "literature review", "methodology", "methods",
    "results", "discussion", "conclusion",
    "references", "keywords"
}

GENERIC_PHRASES = {
    "it is important to note": "State the main point directly.",
    "plays a crucial role": "Explain the specific role or effect.",
    "in today's world": "Provide a specific context.",
    "a wide range of": "Specify the categories or examples.",
    "various aspects": "Name the aspects being discussed.",
    "it should be noted": "State the finding directly.",
    "it is worth noting": "Explain why this finding matters."
}

STOP_WORDS = {
    "the", "and", "for", "with", "this", "that",
    "from", "have", "been", "were", "which",
    "their", "they", "will", "would", "could",
    "should", "into", "about", "there", "these",
    "are", "was", "has", "not", "but", "you"
}


def read_document(file):
    data = io.BytesIO(file.getvalue())

    if file.name.lower().endswith(".docx"):
        doc = Document(data)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return "\n\n".join(parts)

    reader = PdfReader(data)
    return "\n\n".join(
        page.extract_text() or "" for page in reader.pages
    )


def get_words(text):
    return re.findall(r"\b[A-Za-z]+(?:'[A-Za-z]+)?\b", text)


def get_sentences(text):
    lines = text.splitlines()
    content = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        normalized = re.sub(r"^\d+(\.\d+)*\s*", "", line)
        normalized = normalized.rstrip(".:").strip().lower()

        if normalized in HEADINGS:
            continue

        content.append(line)

    combined = " ".join(content)

    return [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", combined)
        if s.strip()
    ]


def count_syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 0

    groups = re.findall(r"[aeiouy]+", word)
    count = len(groups)

    if word.endswith("e") and count > 1:
        count -= 1

    return max(count, 1)


def readability(words, sentences):
    if not words or not sentences:
        return None

    syllables = sum(count_syllables(w) for w in words)

    return round(
        206.835
        - 1.015 * len(words) / len(sentences)
        - 84.6 * syllables / len(words),
        1
    )


def analyze_sentences(sentences):
    flagged = []

    for index, sentence in enumerate(sentences, 1):
        words = get_words(sentence)
        suggestions = []

        if len(words) > 30:
            suggestions.append(
                "Câu dài hơn 30 từ. Hãy kiểm tra xem "
                "có thể tách các ý riêng biệt không."
            )

        if len(words) < 5:
            suggestions.append(
                "Câu khá ngắn. Kiểm tra xem ý đã đầy đủ chưa."
            )

        for phrase, suggestion in GENERIC_PHRASES.items():
            if phrase in sentence.lower():
                suggestions.append(
                    f"Cụm từ cần xem lại: '{phrase}'. "
                    f"Gợi ý tiếng Anh: {suggestion}"
                )

        if suggestions:
            flagged.append((index, sentence, suggestions))

    return flagged


def find_citations(text):
    patterns = [
        r"\([A-Z][A-Za-z-]+(?: et al\.)?,?\s+\d{4}[a-z]?\)",
        r"\[\d+(?:\s*[-,]\s*\d+)*\]"
    ]
    return sum(len(re.findall(p, text)) for p in patterns)


tab1, tab2 = st.tabs(["📄 Tải tài liệu", "✍️ Dán văn bản"])

with tab1:
    uploaded = st.file_uploader(
        "Chọn bài viết Word hoặc PDF",
        type=["docx", "pdf"]
    )

with tab2:
    pasted = st.text_area(
        "Dán nội dung tiếng Anh",
        height=250,
        placeholder="Paste your English academic writing here..."
    )

text = pasted.strip()

if uploaded is not None:
    try:
        text = read_document(uploaded)
        st.caption(f"Đang sử dụng tài liệu: {uploaded.name}")
    except Exception as error:
        st.error(f"Không đọc được tài liệu: {error}")
        st.stop()

if st.button("🔍 Phân tích bài viết", type="primary"):

    if not text.strip():
        st.warning("Bà cần tải file hoặc dán văn bản trước nha.")
        st.stop()

    words = get_words(text)
    sentences = get_sentences(text)

    if not words:
        st.warning("Không tìm thấy nội dung tiếng Anh để phân tích.")
        st.stop()

    paragraphs = [
        p.strip()
        for p in re.split(r"\n\s*\n", text)
        if p.strip()
    ]

    average = (
        round(len(words) / len(sentences), 1)
        if sentences else 0
    )

    score = readability(words, sentences)
    flagged = analyze_sentences(sentences)
    citations = find_citations(text)

    report = ["BÁO CÁO KIỂM TRA BÀI VIẾT HỌC THUẬT", ""]

    st.divider()
    st.header("📊 Tổng quan bài viết")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Số từ", len(words))
    c2.metric("Số câu", len(sentences))
    c3.metric("Số đoạn", len(paragraphs))
    c4.metric("Từ trung bình/câu", average)

    report.extend([
        f"Số từ: {len(words)}",
        f"Số câu: {len(sentences)}",
        f"Số đoạn: {len(paragraphs)}",
        f"Trung bình từ/câu: {average}"
    ])

    st.divider()
    st.header("📖 Độ dễ đọc")

    if score is not None:
        st.metric("Flesch Reading Ease", score)
        report.append(f"Điểm dễ đọc: {score}")

        if score >= 60:
            st.success("Văn bản tương đối dễ đọc.")
        elif score >= 30:
            st.warning("Văn bản khá phức tạp.")
        else:
            st.warning(
                "Văn bản khó đọc theo công thức Flesch. "
                "Điều này khá thường gặp ở bài nghiên cứu."
            )

    st.caption(
        "Điểm dễ đọc chỉ mang tính tham khảo. "
        "Cách đếm âm tiết hiện tại là ước lượng."
    )

    st.divider()
    st.header("🔎 Các câu cần xem lại")

    st.write(f"Phát hiện **{len(flagged)} câu** cần rà soát.")

    report.append("\nCÁC CÂU CẦN RÀ SOÁT")

    if not flagged:
        st.success("Chưa phát hiện vấn đề theo các quy tắc hiện tại.")

    for number, sentence, suggestions in flagged:
        with st.expander(f"Câu {number}"):
            st.write(sentence)

            for suggestion in suggestions:
                st.info(suggestion)

        report.append(f"\nCâu {number}: {sentence}")
        report.extend(f"- {s}" for s in suggestions)

    st.caption(
        "Câu được đánh dấu không có nghĩa là câu do AI tạo ra."
    )

    st.divider()
    st.header("🔁 Từ xuất hiện nhiều")

    filtered = [
        w.lower()
        for w in words
        if len(w) > 3 and w.lower() not in STOP_WORDS
    ]

    frequent = Counter(filtered).most_common(10)

    report.append("\nTỪ XUẤT HIỆN NHIỀU")

    for word, count in frequent:
        st.write(f"**{word}**: {count} lần")
        report.append(f"{word}: {count}")

    st.caption(
        "Thuật ngữ chuyên môn có thể cần lặp lại để đảm bảo chính xác."
    )

    st.divider()
    st.header("📚 Kiểm tra trích dẫn")

    st.metric("Trích dẫn có thể nhận diện", citations)

    if len(words) > 300 and citations == 0:
        st.warning(
            "Chưa nhận diện được trích dẫn theo các mẫu phổ biến. "
            "Hãy tự kiểm tra lại tài liệu tham khảo."
        )

    st.caption(
        "Công cụ chưa kiểm tra được tính chính xác "
        "hoặc sự tồn tại của nguồn trích dẫn."
    )

    report.append(f"\nTrích dẫn nhận diện được: {citations}")

    st.divider()
    st.header("✅ Tự kiểm tra trước khi nộp")

    st.checkbox("Tôi hiểu nội dung và lập luận trong bài.")
    st.checkbox("Tôi có thể giải thích phương pháp nghiên cứu.")
    st.checkbox("Tôi đã kiểm tra các nguồn tài liệu.")
    st.checkbox("Bài viết phản ánh đúng suy nghĩ của tôi.")
    st.checkbox("Tôi đã kiểm tra ngữ pháp và cách diễn đạt.")

    st.divider()
    st.header("📥 Tải báo cáo")

    report.extend([
        "",
        "LƯU Ý:",
        "Công cụ không xác định tác giả AI hay con người.",
        "Kết quả không tương đương với Turnitin."
    ])

    st.download_button(
        "📥 Tải báo cáo TXT",
        data="\n".join(report).encode("utf-8"),
        file_name="bao_cao_kiem_tra_bai_viet.txt",
        mime="text/plain"
    )

    st.success("✅ Đã hoàn tất phân tích!")
