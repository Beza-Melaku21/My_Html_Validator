HTML Tag & Structure Validator

A command-line HTML validator written in Python for Data Structures and Algorithms. It reads a UTF-8 `.html` file, tokenizes the source character by character while tracking 1-based line numbers, and uses a custom last-in, first-out stack (`push`, `pop`, `peek`, `is_empty`) to verify tag nesting and document structure.

Features

CLI & UTF-8 File Handling: Accepts a single `.html` file path as a command-line argument and reports clear errors for missing arguments, non-`.html` paths, unreadable files, or invalid UTF-8 encoding.
Custom Character Tokenizer: Scans source text manually without HTML parser libraries or regexes, tracking line numbers starting at `1` and preserving `>` inside single- or double-quoted attribute/doctype values (such as `<p title="3 > 2">`).
Custom Stack ADT: Implements `push`, `pop`, `peek`, and `is_empty` storing each open tag's lowercase name and opening line number.

Assignment Rule Enforcement:
  * Case-insensitive tag names and `<!DOCTYPE html>` declaration.
  * One `<!DOCTYPE html>` before a single `<html>` root element.
  * `<head>` followed by `<body>` as the only direct element children of `<html>` (with comments and whitespace allowed around the root and between children).
  * Text allowed inside elements in `<head>` or `<body>`, and directly inside `<body>`.
  * Void elements (`br`, `hr`, `img`, `meta`, `link`, `input`) allowed with `>` or `/>` and forbidden from having closing tags; non-void elements forbidden from using `/>`.
  * Clear first-error reporting with line numbers, including opening line numbers for unclosed tags.

Usage
Run the script from the terminal with a path to an `.html` file:

```bash
python validate_html.py path/to/file.html
```
Example Output
Valid input:
```text
Valid HTML
```
Invalid input (mismatched closing tag):
```text
Line 8: Expected </em>, found </p>
```
Invalid input (unclosed tag at end of file):
```text
Line 5: Unclosed <div> tag
```

Quick Test Cases
You can test edge cases with small sample files:

Valid document:`<!DOCTYPE html>` followed by `<html>`, `<head><title>Test</title></head>`, and `<body><p title="3 > 2">Hello &lt;world&gt;</p><br></body>`, with comments before/after `<html>` or between `<head>` and `<body>`.
Case insensitivity: `<!doctype html>`, `<HTML>`, `<HEAD>`, `<BODY>`, `<DIV>...</DIV>`.
Void elements: `<img src="a.png">`, `<hr/>`, `<input type="text">`.
Error cases: Missing doctype, `<p>` directly inside `<html>`, `<body>` before `<head>`, `</em>` when `</p>` is expected, unclosed tags at EOF, unclosed quotes or comments, and missing/non-UTF-8 files.

Notes & Scope
* Designed around the assignment rules: literal `<` in text should be escaped as `&lt;`, and `<script>` or `<style>` blocks are treated as regular elements rather than special raw-text contexts.