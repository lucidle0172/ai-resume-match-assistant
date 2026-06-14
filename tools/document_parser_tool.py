from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any


class DocumentParserTool:
    """Parse uploaded resume files into plain text for ResumeAgent."""

    SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".docx"}

    def parse_uploaded_file(self, uploaded_file: Any) -> str:
        filename = getattr(uploaded_file, "name", "")
        suffix = Path(filename).suffix.lower()
        if suffix not in self.SUPPORTED_EXTENSIONS:
            raise ValueError("暂不支持该文件格式，请上传 TXT、PDF 或 DOCX 简历文件。")

        file_bytes = self._read_file_bytes(uploaded_file)
        if not file_bytes:
            raise ValueError("上传的简历文件为空，请重新上传或改用手动粘贴文本。")

        if suffix == ".txt":
            return self.parse_txt(file_bytes)
        if suffix == ".pdf":
            return self.parse_pdf(file_bytes)
        if suffix == ".docx":
            return self.parse_docx(file_bytes)

        raise ValueError("暂不支持该文件格式，请上传 TXT、PDF 或 DOCX 简历文件。")

    def parse_txt(self, file_bytes: bytes) -> str:
        for encoding in ("utf-8", "gbk"):
            try:
                text = file_bytes.decode(encoding)
                return self._normalize_output(text)
            except UnicodeDecodeError:
                continue
        raise ValueError("TXT 文件编码无法识别，请保存为 UTF-8 或 GBK 后重新上传。")

    def parse_pdf(self, file_bytes: bytes) -> str:
        try:
            import fitz
        except ImportError as exc:
            raise ValueError("当前环境缺少 PyMuPDF，无法解析 PDF。请先安装 requirements.txt 中的依赖。") from exc

        try:
            with fitz.open(stream=file_bytes, filetype="pdf") as document:
                page_texts = [page.get_text("text") for page in document]
        except Exception as exc:
            raise ValueError("PDF 简历解析失败，请确认文件未加密且内容可复制。") from exc

        text = self._normalize_output("\n".join(page_texts))
        if not text:
            raise ValueError("PDF 中未提取到有效文本，请改用可复制文本版 PDF 或手动粘贴简历。")
        return text

    def parse_docx(self, file_bytes: bytes) -> str:
        try:
            from docx import Document
        except ImportError as exc:
            raise ValueError("当前环境缺少 python-docx，无法解析 DOCX。请先安装 requirements.txt 中的依赖。") from exc

        try:
            document = Document(BytesIO(file_bytes))
            paragraphs = [paragraph.text for paragraph in document.paragraphs]
            table_cells = [
                cell.text
                for table in document.tables
                for row in table.rows
                for cell in row.cells
            ]
        except Exception as exc:
            raise ValueError("DOCX 简历解析失败，请确认文件未损坏后重新上传。") from exc

        text = self._normalize_output("\n".join(paragraphs + table_cells))
        if not text:
            raise ValueError("DOCX 中未提取到有效文本，请改用手动粘贴简历。")
        return text

    def _read_file_bytes(self, uploaded_file: Any) -> bytes:
        if hasattr(uploaded_file, "getvalue"):
            return uploaded_file.getvalue()
        if hasattr(uploaded_file, "read"):
            return uploaded_file.read()
        raise ValueError("无法读取上传文件，请重新上传或改用手动粘贴文本。")

    def _normalize_output(self, text: str) -> str:
        return text.replace("\u3000", " ").strip()
