# Python Automation Task Script

Simple Python CLI tool for:

- Automatic file renaming
- Basic web scraping
- Automatic CSV data processing

The script is implemented in a single file: `automation_tools.py`.

## Requirements

- Python 3.9+ (recommended)
- No third-party dependencies (standard library only)

## Quick Start

Run the help command:

```bash
python3 automation_tools.py --help
```

You will see 3 available subcommands:

- `rename`
- `scrape`
- `process`

## 1) Automatic File Rename

Rename files in a target directory with a consistent naming pattern.

### Command

```bash
python3 automation_tools.py rename --dir <TARGET_DIR> [options]
```

### Options

- `--dir` (required): target folder containing files
- `--prefix`: new file prefix (default: `file`)
- `--start`: starting number (default: `1`)
- `--ext`: filter by extension, e.g. `jpg` or `.jpg`
- `--dry-run`: preview rename result without changing files

### Example

```bash
# Preview first
python3 automation_tools.py rename --dir ./photos --prefix image --ext jpg --start 1 --dry-run

# Apply rename
python3 automation_tools.py rename --dir ./photos --prefix image --ext jpg --start 1
```

## 2) Basic Web Scraping

Scrape a web page and extract:

- page title
- headings (`h1` to `h3`)
- links (`href` from `<a>`)

### Command

```bash
python3 automation_tools.py scrape --url <URL> [options]
```

### Options

- `--url` (required): page URL to scrape
- `--output`: output JSON file path (if omitted, result is printed to terminal)
- `--limit-links`: maximum number of links saved (default: `20`)

### Example

```bash
python3 automation_tools.py scrape --url "https://example.com" --output scraped_result.json --limit-links 10
```

## 3) Automatic CSV Data Processing

Process CSV data with these operations:

- trim spaces on selected columns
- convert selected columns to lowercase
- remove duplicate rows based on one key column

### Command

```bash
python3 automation_tools.py process --input <INPUT_CSV> --output <OUTPUT_CSV> [options]
```

### Options

- `--input` (required): input CSV file
- `--output` (required): output CSV file
- `--strip-columns`: comma-separated column names to trim (e.g. `name,email`)
- `--lowercase-columns`: comma-separated column names to lowercase (e.g. `email,city`)
- `--dedup-key`: column name used for deduplication (e.g. `email`)

### Example

```bash
python3 automation_tools.py process \
  --input raw_data.csv \
  --output clean_data.csv \
  --strip-columns "name,email" \
  --lowercase-columns "email,city" \
  --dedup-key "email"
```

## Full Help Per Command

```bash
python3 automation_tools.py rename --help
python3 automation_tools.py scrape --help
python3 automation_tools.py process --help
```

## Notes

- The tool keeps original file extensions during rename.
- For scraping, some websites may block automated requests.
- For CSV processing, the input file must have a valid header row.
