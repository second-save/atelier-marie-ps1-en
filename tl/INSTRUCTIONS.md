# Task: translate one chunk of the Atelier Marie (PS1, 1997) script from Japanese to English

Read ./tl/GLOSSARY.md first and follow it strictly (names, items, no honorifics).

Input file: tab-separated lines `id <TAB> budget <TAB> speaker <TAB> japanese`, grouped under `## table X` headers.
Lines inside one table are in script order (a conversation or a menu); use the neighbours as context.
`speaker`: in conversation tables 0 = Marie, 1-30 = the other character(s) of the scene; 31 = narration/system message; 32+ = Marie (portrait box: monologue or talking); values are hints only, trust the text. In non-conversation tables ignore it.
`￥` in the Japanese is a line break.

Budget formats:
- `LxCw` (wrap box): the game word-wraps automatically into L lines of about C characters. Your English must be at most L*C-8 characters in total
  (e.g. 3x35w -> max 97 chars; 4x25w -> max 92; 3x20w -> max 52; 3x25w -> max 67). Do not insert line breaks, EXCEPT where the Japanese uses ￥ to separate
  clearly distinct sentences/paragraphs AND everything still fits in L lines; write a break as \n. When in doubt, no breaks. Words longer than C chars are forbidden.
- `LxCl` (fixed lines): at most L lines, each at most C characters, lines separated by \n (matching the Japanese ￥ structure). No wrapping is available.
  These are menu entries, names, labels: keep them short and punchy. Abbreviate if needed.
The font is proportional, so the limits are approximate, but treat them as hard limits. Be concise: condense rather than overflow, but keep the meaning, humour and character voice.

Special cases:
- Strings that are sentence FRAGMENTS glued at runtime after a name or a number (they start with a particle such as を が は の に, or look like `』を読んだ。`):
  translate them as an English fragment that reads naturally AFTER the name/number, starting with a space if needed (e.g. `が仲間になった！` -> ` joined the party!`).
- Strings containing full-width digits/placeholders (０, ××) used as templates: translate the words, keep the same number of placeholder digits written as ASCII 0 or x.
- Full-width spaces (　) in the Japanese are layout padding: drop them.
- Keep symbols ♪ and ☆ if present. Everything else must be plain ASCII (no accents, no curly quotes, no ellipsis character; use ...).
- Sound effects / screams: adapt naturally ("Kyaaa!", "Eek!").
- Every id must be translated; never leave Japanese characters in the output; never return an empty string.

Output: write a single JSON object to the output path given in your task, mapping each id (hex string exactly as in the input, e.g. "8001c17c") to the English string.
Use real newlines escaped as \n inside JSON strings. After writing, validate with:
  python3 -I -c "import json,sys; d=json.load(open(sys.argv[1])); print(len(d))" <output path>
and make sure the count equals the number of id lines in the input (grep -c -v -e '^#' -e '^$' <input>). Then run
  python3 -I ./tools/checktl.py <input path> <output path>
and fix every reported problem (too long, non-ASCII, missing id) by rewriting those strings, until it reports OK.
Work through the whole file carefully in order; do not skip, summarise or batch-generate with a script: translate each line yourself.
Report back only: the count and "OK", plus any ids you were unsure about.
