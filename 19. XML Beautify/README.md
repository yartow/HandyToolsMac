# XML Beautify

Replaces selected text with a pretty-printed version of the XML on the clipboard, using a Typinator abbreviation. Needs only `/usr/bin/python3`.

## Typinator setup (repeat only if the set is not synced)

1. In Typinator, add a new item to a set (for example `shell`).
2. Abbreviation: `;xmlb`
3. Expansion type: **Plain Text**
4. Expansion:

```text
{/Shell
/usr/bin/python3 "$HOME/Documents/GitHub/HandyToolsMac/19. XML Beautify/xml_beautify.py"
}
```

The repo must be at this path on every Mac that uses the abbreviation.

## Usage

1. Copy the XML (`Cmd+C`).
2. In the field you want to overwrite, press `Cmd+A`.
3. Type `;xmlb`.

The script formats the **clipboard**, not the selection. The first character typed replaces the selection, so the XML must be copied beforehand.

If the clipboard is not valid XML, a `!! ...` message is inserted instead. Press `Cmd+Z` to get the previous text back.

Only whitespace between tags changes. An element that directly contains text or CDATA, or has `xml:space="preserve"`, is copied unchanged together with everything inside it. In an element holding only tags, spaces between those tags are treated as formatting.

The indent width is `INDENT` in `xml_beautify.py`.
