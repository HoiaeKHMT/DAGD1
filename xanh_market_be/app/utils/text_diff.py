import difflib
import Levenshtein


def calculate_edit_distance(text1: str, text2: str) -> int:
    """Tính khoảng cách Levenshtein giữa hai chuỗi văn bản."""
    if text1 == text2:
        return 0
    return Levenshtein.distance(text1, text2)


def calculate_edit_ratio(original_text: str, edited_text: str) -> float:
    """
    Tính tỷ lệ chỉnh sửa (Edit Burden / Edit Ratio).
    Công thức chuẩn hóa: edit_distance / max(len(original), len(edited)).
    Giá trị trả về nằm trong đoạn [0.0, 1.0].
    """
    if original_text == edited_text:
        return 0.0

    distance = calculate_edit_distance(original_text, edited_text)
    max_len = max(len(original_text), len(edited_text))
    if max_len == 0:
        return 0.0

    return round(distance / max_len, 4)


def generate_diff_text(original_text: str, edited_text: str) -> str:
    """Tạo line-by-line unified diff dạng text."""
    orig_lines = original_text.splitlines(keepends=True)
    edited_lines = edited_text.splitlines(keepends=True)
    diff = difflib.unified_diff(
        orig_lines,
        edited_lines,
        fromfile="Original AI Draft",
        tofile="Human Edited Version",
    )
    return "".join(diff)


def generate_diff_html(original_text: str, edited_text: str) -> str:
    """Tạo bảng so sánh trực quan Diff dạng HTML table cho Frontend."""
    orig_lines = original_text.splitlines()
    edited_lines = edited_text.splitlines()
    differ = difflib.HtmlDiff(wrapcolumn=80)
    return differ.make_table(
        orig_lines,
        edited_lines,
        fromdesc="Bản gốc AI (Version 1)",
        todesc="Bản chỉnh sửa của Operator",
        context=True,
        numlines=3,
    )
