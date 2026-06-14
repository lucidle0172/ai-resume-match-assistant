from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from tools.document_parser_tool import DocumentParserTool


class DocumentParserToolTest(unittest.TestCase):
    def test_parse_txt_utf8(self) -> None:
        text = DocumentParserTool().parse_txt("姓名：张三\n技能：Python".encode("utf-8"))
        self.assertIn("张三", text)
        self.assertIn("Python", text)

    def test_parse_txt_gbk_fallback(self) -> None:
        text = DocumentParserTool().parse_txt("姓名：李四\n技能：数据分析".encode("gbk"))
        self.assertIn("李四", text)
        self.assertIn("数据分析", text)

    def test_pdf_and_docx_parser_methods_exist(self) -> None:
        tool = DocumentParserTool()
        self.assertTrue(callable(tool.parse_pdf))
        self.assertTrue(callable(tool.parse_docx))


if __name__ == "__main__":
    unittest.main()
