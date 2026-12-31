"""Reviewed Script productions for ECMA-262 edition 17, relative to test/language/.

A positive has only a filename. A negative also specifies the last source
fragment to repair, its replacement and the byte offset of the diagnostic
relative to that fragment. The repair is a separate local control.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    fragment: str = ""
    repair: str = ""
    offset: int = 0

    def twin(self, source):
        fragment = self.fragment.encode()
        if not fragment or fragment == self.repair.encode():
            raise ValueError(f"invalid control for {self.name}")
        start = source.rindex(fragment)
        if not 0 <= self.offset < len(fragment):
            raise ValueError(f"diagnostic outside fragment for {self.name}")
        fixed = source[:start] + self.repair.encode() + source[start + len(fragment):]
        return start + self.offset, fixed


@dataclass(frozen=True)
class Production:
    section: str
    directory: str
    features: tuple[str, ...]
    cases: tuple[Case, ...]


LEXICAL = (
    Production("12.2", "white-space", ("u180e",), (
        Case("between-space"),
        Case("mongolian-vowel-separator", "\u180e", " "),
    )),
    Production("12.3", "line-terminators", (), (
        Case("S7.3_A7_T1"),
        Case("invalid-comment-single-ls", "??? (invalid)", "// valid"),
        Case("invalid-comment-single-ps", "??? (invalid)", "// valid"),
        Case("invalid-string-cr", "'\r'", r"'\r'"),
        Case("invalid-string-lf", "'\n'", r"'\n'"),
    )),
    Production("12.4", "comments", (), (
        Case("S7.4_A2_T1"),
        Case("S7.4_A4_T2"),
        Case("S7.4_A2_T2", "/*CHECK#1/", "/*CHECK#1*/"),
    )),
    Production("12.5", "comments/hashbang", ("hashbang",), (
        Case("not-empty"),
        Case("line-terminator-carriage-return"),
        Case("line-terminator-line-separator"),
        Case("line-terminator-paragraph-separator"),
        Case("preceding-empty-statement", ";#!\n", "#!\n", 1),
        Case("preceding-whitespace", " #!\n", "#!\n", 1),
        Case("preceding-hashbang", "#!\n#!", "#!\n//", 3),
    )),
    Production("12.7", "identifiers", ("numeric-separator-literal",), (
        Case("other_id_start"),
        Case("other_id_start-escaped"),
        Case("part-zwj-zwnj-escaped"),
        Case("start-zwj-escaped", r"\u200D", r"x\u200D"),
        Case("start-zwnj-escaped", r"\u200C", r"x\u200C"),
        Case("unicode-escape-nls-err", r"\u{00_76}", r"\u{0076}"),
        Case("val-if", "if = 123", "iff = 123"),
        Case("val-if-via-escape-hex4", r"\u0069\u0066", r"\u0069\u0066f"),
    )),
    Production("12.8", "punctuators", (), (
        Case("S7.7_A1"),
        Case("S7.7_A2_T1", r"\u007B\u007D", "{}"),
        Case("S7.7_A2_T4", r"\u003B", ";"),
        Case("S7.7_A2_T7", r"\u002B", "+"),
    )),
    Production("12.9.3", "literals/numeric", (), (
        Case("binary"),
        Case("octal"),
        Case("legacy-octal-integer"),
        Case("non-octal-decimal-integer"),
        Case("binary-invalid-digit", "0b2", "0b1", 2),
        Case("binary-invalid-truncated", "0b;", "0b0;", 2),
        Case("octal-invalid-digit", "0o8", "0o7", 2),
        Case("octal-invalid-truncated", "0o;", "0o0;", 2),
        Case("legacy-octal-integer-strict", "00;", "0;"),
        Case("non-octal-decimal-integer-strict", "08;", "8;"),
    )),
    Production("12.9.3", "literals/numeric/numeric-separators", ("numeric-separator-literal",), (
        Case("numeric-separator-literal-bil-bd-nsl-bd"),
        Case("numeric-separator-literal-dds-nsl-dd"),
        Case("numeric-separator-literal-bil-bd-nsl-bd-err", "0b_1", "0b1", 2),
        Case("numeric-separator-literal-bil-nsl-bd-dunder-err", "0b0__0", "0b0_0", 3),
        Case("numeric-separator-literal-dds-nsl-err", "10_", "10", 2),
        Case("numeric-separator-literal-dil-dot-dds-nsl-ep-dd-err", "10.0_e1", "10.0e1", 4),
    )),
    Production("12.9.3", "literals/bigint/numeric-separators", ("BigInt", "numeric-separator-literal"), (
        Case("numeric-separator-literal-bil-bd-nsl-bd"),
        Case("numeric-separator-literal-bil-bd-nsl-bd-err", "0b_1n", "0b1n", 2),
    )),
    Production("12.9.4", "literals/string", (), (
        Case("S7.8.4_A4.1_T1"),
        Case("S7.8.4_A6.1_T1"),
        Case("S7.8.4_A1.1_T1", '"""', '""', 2),
        Case("legacy-non-octal-escape-sequence-8-non-strict"),
        Case("legacy-non-octal-escape-sequence-8-strict", r"\8", "8"),
        Case("legacy-non-octal-escape-sequence-8-strict-explicit-pragma", r"\8", "8"),
    )),
    Production("12.9.6", "expressions/template-literal", (), (
        Case("literal-expr-primitive"),
        Case("literal-expr-member-expr"),
        Case("division-after-no-substitution-template"),
        Case("invalid-hexidecimal-character-escape-sequence-truncated-1", r"\x0", r"\x00"),
        Case("invalid-legacy-octal-escape-sequence-8", r"\8", "8"),
        Case("invalid-unicode-escape-sequence-8", r"\u{10FFFFF}", r"\u{10FFFF}"),
    )),
    Production("12.10", "asi", (), (
        Case("S7.9.2_A1_T2"),
        Case("S7.9.2_A1_T4"),
        Case("S7.9_A6.1_T1"),
        Case("S7.9.2_A1_T1", "1 2", "1\n2", 2),
        Case("S7.9.2_A1_T3", "b\n)", "b\n;);", 2),
        Case("S7.9_A4", "throw\n  1", "throw 1", 8),
    )),
)
