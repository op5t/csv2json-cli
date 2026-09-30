# csv2json-cli

`csv2json-cli` converts a CSV file with a header row into a JSON array. It is a small, dependency-free utility for turning exported log tables into records that other tools can read.

## Quick start

```sh
python -m src.csv2json log-archive.csv --out rows.json
```

The command reads `log-archive.csv`, uses the first row as object keys, and writes a pretty-printed JSON array to `rows.json`. If `--out` is omitted, the JSON is written to standard output.

## Input format

- The first row must contain unique, non-empty header names.
- Each following row must have the same number of fields as the header.
- Blank rows are skipped.
- Values are kept as strings; the converter does not infer numbers or booleans.

## Flags

| Flag | Default | Description |
| --- | --- | --- |
| `input` | required | Path to the source CSV file. |
| `--out PATH` | standard output | Destination for the JSON array. Use `-` for standard output. |
| `--indent N` | `2` | Spaces used for JSON indentation. Use `0` for compact output. |
| `--delimiter CHAR` | `,` | Single-character field separator, such as `;` or a tab. |
| `--encoding NAME` | `utf-8` | Text encoding used to read the CSV file. |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Conversion completed. |
| `1` | The input could not be read or converted. |

## Example

Input:

```csv
timestamp,level,message
2024-06-01T08:00:00Z,INFO,archive opened
2024-06-01T08:02:10Z,WARN,index missing
```

Command:

```sh
python -m src.csv2json sample.csv --indent 0
```

Output:

```json
[{"timestamp": "2024-06-01T08:00:00Z", "level": "INFO", "message": "archive opened"}, {"timestamp": "2024-06-01T08:02:10Z", "level": "WARN", "message": "index missing"}]
```

## Tests

```sh
python -m unittest discover -s tests -v
```

The tests use temporary files and cover header validation, row mismatch errors, delimiter selection, and output formatting.
