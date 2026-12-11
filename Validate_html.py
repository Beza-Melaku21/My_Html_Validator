import sys
VOID_TAGS = {"br", "hr", "img", "meta", "link", "input"}
class OpenTag:
    def __init__(self, name, line):
        self.name = name
        self.line = line
class TagStack:
    def __init__(self):
        self.items = []
    def push(self, item):
        self.items.append(item)
    def pop(self):
        if self.is_empty():
            raise IndexError("Cannot pop from an empty stack")
        return self.items.pop()
    def peek(self):
        if self.is_empty():
            raise IndexError("Cannot peek at an empty stack")
        return self.items[-1]
    def is_empty(self):
        return len(self.items) == 0

class Token:
    def __init__(self, kind, value, line):
        self.kind = kind    # "doctype", "comment", "open", "self_close", "close", "text"
        self.value = value
        self.line = line
class HtmlError(Exception):
    def __init__(self, line, message):
        super().__init__(f"Line {line}: {message}")
        self.line = line
        self.message = message
def is_name_start(ch):
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z")
def is_name_char(ch):
    return is_name_start(ch) or ("0" <= ch <= "9") or ch in ("-", ":")
def tokenize(source):
    # Normalize line endings so line numbers are consistent across OSes
    text = source.replace("\r\n", "\n").replace("\r", "\n")
    length = len(text)
    pos = 0
    line_num = 1
    tokens = []

    def move(steps=1):
        nonlocal pos, line_num
        piece = text[pos : pos + steps]
        for ch in piece:
            if ch == "\n":
                line_num += 1
        pos += steps
        return piece
    while pos < length:
        ch = text[pos]
        # Plain text until the next '<'
        if ch != "<":
            text_line = line_num
            chars = []
            while pos < length and text[pos] != "<":
                chars.append(move(1))
            tokens.append(Token("text", "".join(chars), text_line))
            continue

        start_line = line_num
        move(1)

        if pos >= length:
            raise HtmlError(start_line, "Unexpected end of file after '<'")
        if text.startswith("!--", pos):
            move(3)
            comment_chars = []
            closed = False
            while pos < length:
                if text.startswith("-->", pos):
                    move(3)
                    closed = True
                    break
                comment_chars.append(move(1))
            if not closed:
                raise HtmlError(start_line, "Unclosed comment")
            tokens.append(Token("comment", "".join(comment_chars), start_line))
            continue

        if length - pos >= 7 and text[pos : pos + 7].lower() == "doctype":
            dt_chars = []
            active_quote = None
            closed = False
            while pos < length:
                c = text[pos]
                if active_quote is not None:
                    dt_chars.append(move(1))
                    if c == active_quote:
                        active_quote = None
                else:
                    if c in ("'", '"'):
                        active_quote = c
                        dt_chars.append(move(1))
                    elif c == ">":
                        move(1)
                        closed = True
                        break
                    else:
                        dt_chars.append(move(1))
            if not closed:
                raise HtmlError(start_line, "Unclosed DOCTYPE declaration")
            if active_quote is not None:
                raise HtmlError(start_line, "Unclosed quote inside DOCTYPE")
            tokens.append(Token("doctype", "".join(dt_chars).strip(), start_line))
            continue

        if text[pos] == "!":
            raise HtmlError(start_line, "Malformed '<!' markup")
        if text[pos] == "/":
            move(1)
            if pos >= length or not is_name_start(text[pos]):
                raise HtmlError(start_line, "Malformed closing tag")
            name_chars = []
            while pos < length and is_name_char(text[pos]):
                name_chars.append(move(1))
            tag_name = "".join(name_chars).lower()
            while pos < length and text[pos].isspace():
                move(1)
            if pos >= length or text[pos] != ">":
                raise HtmlError(start_line, f"Malformed or unclosed closing tag </{tag_name}>")
            move(1)
            tokens.append(Token("close", tag_name, start_line))
            continue

        if not is_name_start(text[pos]):
            raise HtmlError(start_line, "Malformed tag or unescaped '<'")

        name_chars = []
        while pos < length and is_name_char(text[pos]):
            name_chars.append(move(1))
        tag_name = "".join(name_chars).lower()

        active_quote = None
        closed = False
        self_closing = False

        while pos < length:
            c = text[pos]
            if active_quote is not None:
                # Inside quotes: '>' does not close the tag
                move(1)
                if c == active_quote:
                    active_quote = None
            else:
                if c in ("'", '"'):
                    active_quote = c
                    move(1)
                elif c == ">":
                    move(1)
                    closed = True
                    break
                elif c == "/" and pos + 1 < length and text[pos + 1] == ">":
                    move(2)
                    closed = True
                    self_closing = True
                    break
                else:
                    move(1)

        if not closed:
            raise HtmlError(start_line, f"Unfinished opening tag <{tag_name}>")
        if active_quote is not None:
            raise HtmlError(start_line, f"Unclosed quote in <{tag_name}>")

        kind = "self_close" if self_closing else "open"
        tokens.append(Token(kind, tag_name, start_line))
    return tokens

def validate(tokens):
    stack = TagStack()

    has_doctype = False
    doctype_line = None
    has_html = False
    html_done = False
    has_head = False
    head_done = False
    has_body = False

    for tok in tokens:
        if tok.kind == "comment":
            continue

        if tok.kind == "doctype":
            if has_doctype:
                raise HtmlError(tok.line, "Duplicate <!DOCTYPE html>")
            if has_html:
                raise HtmlError(tok.line, "<!DOCTYPE html> must come before <html>")
            cleaned = " ".join(tok.value.split()).lower()
            if cleaned != "doctype html":
                raise HtmlError(tok.line, f"Expected <!DOCTYPE html>, found <{tok.value}>")
            has_doctype = True
            doctype_line = tok.line
            continue

        if not has_doctype:
            raise HtmlError(tok.line, "Missing <!DOCTYPE html> before document content")

        if tok.kind == "text":
            # Ignore whitespace-only text (indentation, blank lines, spacing)
            if tok.value.strip() == "":
                continue
            if not has_html or html_done:
                raise HtmlError(tok.line, "Text is not allowed outside <html>")
            if stack.is_empty():
                raise HtmlError(tok.line, "Text is not allowed directly inside <html>")
            top_tag = stack.peek()
            if top_tag.name == "html":
                raise HtmlError(tok.line, "Text is not allowed directly inside <html>")
            if top_tag.name == "head":
                raise HtmlError(tok.line, "Text is not allowed directly inside <head>")
            continue

        if tok.kind in ("open", "self_close"):
            name = tok.value
            used_slash_close = tok.kind == "self_close"

            if name in VOID_TAGS:
                if not has_html or html_done or stack.is_empty():
                    raise HtmlError(tok.line, f"Void element <{name}> placed outside a valid element")
                if stack.peek().name == "html":
                    raise HtmlError(tok.line, f"Void element <{name}> cannot be a direct child of <html>")
                continue

            if used_slash_close:
                raise HtmlError(tok.line, f"Non-void tag <{name}/> cannot use self-closing syntax")

            if name == "html":
                if has_html:
                    raise HtmlError(tok.line, "Only one <html> element is allowed")
                if not stack.is_empty():
                    raise HtmlError(tok.line, "<html> must be the root element")
                has_html = True
                stack.push(OpenTag("html", tok.line))
                continue

            if not has_html or html_done:
                raise HtmlError(tok.line, f"<{name}> is not allowed outside <html>")

            if name == "head":
                if stack.is_empty() or stack.peek().name != "html":
                    raise HtmlError(tok.line, "<head> must be a direct child of <html>")
                if has_head:
                    raise HtmlError(tok.line, "Duplicate <head> element")
                has_head = True
                stack.push(OpenTag("head", tok.line))
                continue

            if name == "body":
                if stack.is_empty() or stack.peek().name != "html":
                    raise HtmlError(tok.line, "<body> must be a direct child of <html>")
                if not has_head or not head_done:
                    raise HtmlError(tok.line, "<body> must come after <head> closes")
                if has_body:
                    raise HtmlError(tok.line, "Duplicate <body> element")
                has_body = True
                stack.push(OpenTag("body", tok.line))
                continue

            if stack.peek().name == "html":
                raise HtmlError(tok.line, f"<{name}> cannot be a direct child of <html>")
            stack.push(OpenTag(name, tok.line))
            continue

        if tok.kind == "close":
            name = tok.value
            if name in VOID_TAGS:
                raise HtmlError(tok.line, f"Void element <{name}> cannot have a closing tag")
            if stack.is_empty():
                raise HtmlError(tok.line, f"Unexpected closing tag </{name}>")
            top_tag = stack.peek()
            if top_tag.name != name:
                raise HtmlError(tok.line, f"Expected </{top_tag.name}>, found </{name}>")
            closed = stack.pop()
            if closed.name == "head":
                head_done = True
            elif closed.name == "html":
                html_done = True

    if not stack.is_empty():
        leftover = stack.pop()
        raise HtmlError(leftover.line, f"Unclosed <{leftover.name}> tag")

    if doctype_line is None:
        raise HtmlError(1, "Missing <!DOCTYPE html>")
    if not has_html:
        raise HtmlError(doctype_line, "Missing <html> root element")
    if not has_head:
        raise HtmlError(doctype_line, "Missing <head> element")
    if not has_body:
        raise HtmlError(doctype_line, "Missing <body> element")

def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_html.py <file.html>", file=sys.stderr)
        return 1
    path = sys.argv[1]
    if not path.lower().endswith(".html"):
        print(f"Error: Expected a .html file, got '{path}'.", file=sys.stderr)
        return 1
    try:
        with open(path, "r", encoding="utf-8") as file:
            content = file.read()
    except OSError as err:
        print(f"Error reading '{path}': {err}", file=sys.stderr)
        return 1
    except UnicodeDecodeError as err:
        print(f"Error: '{path}' is not valid UTF-8: {err}", file=sys.stderr)
        return 1
    try:
        tokens = tokenize(content)
        validate(tokens)
    except HtmlError as err:
        print(str(err))
        return 1
    print("Valid HTML")
    return 0
if __name__ == "__main__":
    sys.exit(main())