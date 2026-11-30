"""Boundary tests for operator-selected case and sample files."""

from pathlib import Path
import sys
import tempfile
import unittest
import os

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verify_case import (
    MAX_CASE_JSON_DEPTH,
    MAX_CASE_JSON_NODES,
    parse_document,
    read_bounded_file,
)


class BoundedCaseFileTests(unittest.TestCase):
    def test_file_reader_accepts_limit_and_rejects_limit_plus_one(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            path.write_bytes(b"1234")
            self.assertEqual(read_bounded_file(path, max_bytes=4), b"1234")
            path.write_bytes(b"12345")
            with self.assertRaisesRegex(ValueError, "exceeds 4 bytes"):
                read_bounded_file(path, max_bytes=4)

    def test_json_parser_rejects_excessive_nesting_as_boundary_error(self):
        def nested_object(depth):
            value = b"0"
            for _ in range(depth):
                value = b'{"x":' + value + b"}"
            return value

        parse_document(nested_object(MAX_CASE_JSON_DEPTH))
        with self.assertRaisesRegex(ValueError, "nesting depth"):
            parse_document(nested_object(MAX_CASE_JSON_DEPTH + 1))

    def test_json_parser_accepts_node_limit_and_rejects_limit_plus_one(self):
        def array_with_items(count):
            return b"[" + b"null," * (count - 1) + b"null]"

        parse_document(array_with_items(MAX_CASE_JSON_NODES - 1))
        with self.assertRaisesRegex(ValueError, "supported nesting depth or size"):
            parse_document(array_with_items(MAX_CASE_JSON_NODES))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO creation is unavailable")
    def test_file_reader_rejects_non_regular_files_without_blocking(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case-pipe"
            os.mkfifo(path)
            with self.assertRaisesRegex(ValueError, "regular file"):
                read_bounded_file(path)

if __name__ == "__main__":
    unittest.main()
