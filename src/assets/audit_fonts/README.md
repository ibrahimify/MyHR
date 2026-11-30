# Audit PDF fonts

Bundled SIL Open Font License faces; each file has its upstream license beside it.
`provenance.json` records immutable upstream revisions, source and shipped SHA-256
checksums. Noto Sans covers Latin, Greek and Cyrillic; Amiri supplies Arabic and
presentation forms; Noto Sans CJK SC supplies Chinese, Japanese and Korean glyphs.
The CJK variable face was instantiated at weight 400 with fontTools 4.66.1.
No font download or operating-system font installation is needed at runtime.

PDF layout uses Arabic Reshaper and the Unicode bidi algorithm for visual text.
PDF copy/paste can contain Arabic presentation forms and reader-dependent bidi
ordering. CSV is the canonical Unicode interchange format. Unsupported glyphs
and invisible controls are represented explicitly as `[U+XXXX]`, never silent
replacement squares. Regional CJK glyph shapes use the SC face.
