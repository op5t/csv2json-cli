import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from src.csv2json import ConversionError, main, read_rows, rows_to_json, write_json


class CsvToJsonTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def write_csv(self, text, name='input.csv'):
        path = self.root / name
        path.write_text(text, encoding='utf-8')
        return path

    def test_reads_header_and_rows(self):
        path = self.write_csv('timestamp,level\n2024-06-01T08:00:00Z,INFO\n')
        self.assertEqual(
            read_rows(path),
            [{'timestamp': '2024-06-01T08:00:00Z', 'level': 'INFO'}],
        )

    def test_strips_header_whitespace(self):
        path = self.write_csv(' timestamp , level \n1,2\n')
        self.assertEqual(read_rows(path), [{'timestamp': '1', 'level': '2'}])

    def test_rejects_duplicate_headers(self):
        path = self.write_csv('id,id\n1,2\n')
        with self.assertRaisesRegex(ConversionError, 'duplicate header'):
            read_rows(path)

    def test_duplicate_header_error_names_column(self):
        path = self.write_csv('id,id\n1,2\n')
        with self.assertRaisesRegex(ConversionError, 'id'):
            read_rows(path)

    def test_rejects_empty_header(self):
        path = self.write_csv('id,\n1,2\n')
        with self.assertRaisesRegex(ConversionError, 'empty column'):
            read_rows(path)

    def test_rejects_short_row(self):
        path = self.write_csv('id,message\n1\n')
        with self.assertRaisesRegex(ConversionError, 'line 2'):
            read_rows(path)

    def test_skips_blank_rows(self):
        path = self.write_csv('id,message\n1,ok\n,\n2,done\n')
        self.assertEqual(
            read_rows(path),
            [{'id': '1', 'message': 'ok'}, {'id': '2', 'message': 'done'}],
        )

    def test_supports_semicolon_delimiter(self):
        path = self.write_csv('id;message\n1;ok\n')
        self.assertEqual(read_rows(path, delimiter=';'), [{'id': '1', 'message': 'ok'}])

    def test_rejects_multi_character_delimiter(self):
        path = self.write_csv('id,message\n1,ok\n')
        with self.assertRaisesRegex(ConversionError, 'one character'):
            read_rows(path, delimiter='::')

    def test_serializes_compact_json(self):
        text = rows_to_json([{'id': '1'}], indent=0)
        self.assertEqual(json.loads(text), [{'id': '1'}])
        self.assertTrue(text.endswith('\n'))

    def test_write_json_to_stdout(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            write_json([{'id': '1'}], None, indent=0)
        self.assertEqual(json.loads(buffer.getvalue()), [{'id': '1'}])

    def test_main_writes_output_file(self):
        source = self.write_csv('id,message\n1,ok\n')
        target = self.root / 'rows.json'
        self.assertEqual(main([str(source), '--out', str(target)]), 0)
        self.assertEqual(
            json.loads(target.read_text(encoding='utf-8')),
            [{'id': '1', 'message': 'ok'}],
        )

    def test_main_reports_missing_file(self):
        missing = self.root / 'missing.csv'
        self.assertEqual(main([str(missing)]), 1)
