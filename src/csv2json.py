'''Convert header-row CSV files into JSON arrays.

The module keeps the conversion path small: read the CSV with the standard
library, validate the header and row widths, then serialize the resulting
records with json.dumps. It is intended for exported log tables where values
are already text and no type inference is wanted.
'''

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Optional, Sequence


class ConversionError(ValueError):
    '''Raised when the CSV input cannot be converted safely.'''


def _headers_from_row(row: Sequence[str]) -> list[str]:
    '''Return validated header names from the first CSV row.'''
    headers = [cell.strip() for cell in row]
    if not headers:
        raise ConversionError('CSV file has no header row')
    if any(not name for name in headers):
        raise ConversionError('CSV header contains an empty column name')
    seen = set()
    duplicates = []
    for name in headers:
        if name in seen:
            duplicates.append(name)
        seen.add(name)
    if duplicates:
        unique = sorted(set(duplicates))
        raise ConversionError('duplicate header(s): ' + ', '.join(unique))
    return headers


def read_rows(
    path: Path,
    delimiter: str = ',',
    encoding: str = 'utf-8',
) -> list[dict[str, str]]:
    '''Read a CSV file and return one dictionary per non-blank row.

    The first row supplies the keys. Every data row must have exactly the same
    number of fields as that header. Values are preserved as strings.
    '''
    if len(delimiter) != 1:
        raise ConversionError('--delimiter must be exactly one character')
    try:
        with path.open('r', encoding=encoding, newline='') as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            try:
                header_row = next(reader)
            except StopIteration:
                raise ConversionError('CSV file is empty') from None
            headers = _headers_from_row(header_row)
            rows: list[dict[str, str]] = []
            for line_number, row in enumerate(reader, start=2):
                if not row or all(cell == '' for cell in row):
                    continue
                if len(row) != len(headers):
                    raise ConversionError(
                        f'line {line_number}: expected {len(headers)} fields, '
                        f'found {len(row)}'
                    )
                rows.append(dict(zip(headers, row)))
            return rows
    except UnicodeDecodeError as exc:
        raise ConversionError(f'could not decode {path} as {encoding}') from exc
    except csv.Error as exc:
        raise ConversionError(f'invalid CSV in {path}: {exc}') from exc


def rows_to_json(rows: Sequence[dict[str, str]], indent: int = 2) -> str:
    '''Serialize rows as a newline-terminated JSON array.'''
    if indent < 0:
        raise ConversionError('--indent must be zero or greater')
    return json.dumps(rows, ensure_ascii=False, indent=indent) + '\n'


def write_json(
    rows: Sequence[dict[str, str]],
    output_path: Optional[Path],
    indent: int = 2,
) -> None:
    '''Write JSON to a file, or to standard output when no path is supplied.'''
    text = rows_to_json(rows, indent=indent)
    if output_path is None or str(output_path) == '-':
        sys.stdout.write(text)
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding='utf-8')


def build_parser() -> argparse.ArgumentParser:
    '''Create the command-line parser.'''
    parser = argparse.ArgumentParser(
        prog='csv2json',
        description='Convert a header-row CSV file into a JSON array.',
    )
    parser.add_argument('input', type=Path, help='source CSV file')
    parser.add_argument(
        '--out',
        type=Path,
        default=None,
        help='destination JSON file; omit for standard output',
    )
    parser.add_argument(
        '--indent',
        type=int,
        default=2,
        help='JSON indentation spaces; 0 produces compact output',
    )
    parser.add_argument(
        '--delimiter',
        default=',',
        help='single-character CSV field separator',
    )
    parser.add_argument(
        '--encoding',
        default='utf-8',
        help='text encoding used to read the CSV file',
    )
    return parser


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    '''Parse command-line arguments.'''
    return build_parser().parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    '''Run the converter and return a process exit code.'''
    args = parse_args(argv)
    try:
        rows = read_rows(args.input, args.delimiter, args.encoding)
        write_json(rows, args.out, args.indent)
    except (ConversionError, OSError) as exc:
        print(f'csv2json: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
