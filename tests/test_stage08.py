import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage08 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def main():
    # Y1-Y3: 正常系
    src = (
        "program loop_demo;\n"
        "var\n"
        "  i: integer;\n"
        "  sum: integer;\n"
        "begin\n"
        "  sum := 0;\n"
        "  for i := 1 to 5 do\n"
        "    sum := sum + i;\n"
        "  for i := 5 downto 1 do\n"
        "    writeln(i);\n"
        "  repeat\n"
        "    sum := sum - 1;\n"
        "  until sum <= 0;\n"
        "end.\n"
    )
    out = compile_src(src)

    assert "for (i = 1; i <= 5; i++) {" in out, out
    print("Y1 PASS")

    assert "for (i = 5; i >= 1; i--) {" in out, out
    print("Y2 PASS")

    assert "do {" in out and "} while (!((sum <= 0)));" in out, out
    print("Y3 PASS")

    # Y4-Y10: 異常系（片方のキーワード欠落・型違い）
    for label, bad, expected_msg in [
        ("Y4", "program p; var i: integer; begin for i := 1 5 do i := i + 1; end.", "Expected 'to' or 'downto'"),
        ("Y5", "program p; var i: integer; begin for i := 1 to 5 i := i + 1; end.", "Expected KW, got ('IDENT', 'i'"),
        ("Y6", "program p; var i: integer; begin i := 1 to 5; end.", "Expected IDENT, got ('KW', 'to', 1)"),
        ("Y7", "program p; var i: integer; begin i := 5 downto 1; end.", "Expected IDENT, got ('KW', 'downto', 1)"),
        ("Y8", "program p; var i: integer; begin repeat i := i + 1; end.", "Expected IDENT, got ('KW', 'end', 1)"),
        ("Y9", "program p; var i: integer; begin i := i + 1; until i > 5; end.", "Expected IDENT, got ('KW', 'until', 1)"),
        ("Y10", "program p; var c: char; begin for c := 1 to 5 do c := 'A'; end.", "For loop variable 'c' must be integer"),
    ]:
        try:
            compile_src(bad)
            print(f"{label} FAIL (no error)")
        except ValueError as e:
            assert expected_msg in str(e), f"{label} FAIL: {e}"
            print(f"{label} PASS ({e})")


if __name__ == "__main__":
    main()
