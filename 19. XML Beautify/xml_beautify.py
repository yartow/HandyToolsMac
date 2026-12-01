#!/usr/bin/env python3
"""Pretty-print the XML on the clipboard and write it to stdout.

Invoked from a Typinator inline shell script (see README.md). Problems are
reported as a "!! message" line with exit code 0, because on a non-zero exit
Typinator pastes its own script error instead of our output.

Only whitespace between tags is rewritten; all other source text is copied
verbatim. Elements that directly contain text are left exactly as they were,
because standard formatters can drop meaningful spaces inside them.
"""
import os
import re
import subprocess
import sys
from typing import List, Set
from xml.parsers import expat

# ----- CONFIG -----
INDENT = "  "
# ---------

DECLARATION_RE = re.compile(r"^<\?xml\s[^>]*\?>")
TOKEN_RE = re.compile(
    r"""
      <!--.*?-->
    | <!\[CDATA\[.*?\]\]>
    | <\?.*?\?>
    | <!DOCTYPE (?: "[^"]*" | '[^']*' | [^\[>"']
        | \[ (?: <!--.*?--> | "[^"]*" | '[^']*' | <(?!!--) | [^\]"'<] )* \] )* >
    | < (?: "[^"]*" | '[^']*' | [^>"'] )* >
    | [^<]+
    """,
    re.VERBOSE | re.DOTALL,
)
PRESERVE_RE = re.compile(r"""\sxml:space\s*=\s*(["'])preserve\1""")
XML_WHITESPACE = " \t\r\n"


def die(message: str) -> None:
    sys.stdout.buffer.write(f"!! {message}".encode("utf-8"))
    sys.exit(0)


def read_clipboard() -> str:
    # Typinator may start scripts without a locale, which makes pbpaste
    # mangle non-ASCII characters.
    env = {**os.environ, "LC_ALL": "en_US.UTF-8"}
    result = subprocess.run(["pbpaste"], capture_output=True, env=env, check=True)
    return result.stdout.decode("utf-8", errors="replace")


def validate(xml: str) -> None:
    try:
        expat.ParserCreate().Parse(xml, True)
    except expat.ExpatError as error:
        die(f"not valid XML: {error}")


def is_start_tag(token: str) -> bool:
    return token[0] == "<" and token[1] not in "/!?" and not token.endswith("/>")


def is_blank(token: str) -> bool:
    return not token.strip(XML_WHITESPACE)


def find_verbatim(tokens: List[str]) -> Set[int]:
    """Return the start-tag indices of elements that must not be reformatted."""
    verbatim: Set[int] = set()
    has_markup: Set[int] = set()
    stack: List[int] = []
    for i, token in enumerate(tokens):
        if token.startswith("</"):
            start = stack.pop()
            if start not in has_markup:
                verbatim.add(start)
            continue
        is_text = token[0] != "<" or token.startswith("<![CDATA[")
        if stack:
            if not is_text:
                has_markup.add(stack[-1])
            elif not is_blank(token):
                verbatim.add(stack[-1])
        if is_start_tag(token):
            stack.append(i)
            if PRESERVE_RE.search(token):
                verbatim.add(i)
    return verbatim


def beautify(xml: str) -> str:
    # The declaration is set aside and restored verbatim: it may name an
    # encoding (e.g. UTF-16) that no longer matches the clipboard text.
    match = DECLARATION_RE.match(xml)
    declaration = match.group(0) if match else ""
    body = xml[len(declaration):].lstrip(XML_WHITESPACE)
    validate(body)

    tokens = TOKEN_RE.findall(body)
    verbatim = find_verbatim(tokens)
    lines = [declaration] if declaration else []
    depth = 0
    raw: List[str] = []
    raw_depth = 0
    for i, token in enumerate(tokens):
        if raw:
            raw.append(token)
            if token.startswith("</"):
                raw_depth -= 1
            elif is_start_tag(token):
                raw_depth += 1
            if raw_depth == 0:
                lines.append(INDENT * depth + "".join(raw))
                raw = []
        elif i in verbatim:
            raw, raw_depth = [token], 1
        elif not is_blank(token):
            if token.startswith("</"):
                depth -= 1
            lines.append(INDENT * depth + token)
            if is_start_tag(token):
                depth += 1
    return "\n".join(lines)


def main() -> None:
    xml = read_clipboard().lstrip("\ufeff").strip(XML_WHITESPACE)
    if not xml:
        die("clipboard contains no text")
    sys.stdout.buffer.write(beautify(xml).encode("utf-8"))


if __name__ == "__main__":
    main()
