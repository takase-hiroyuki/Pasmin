import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage02 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def run_tests():
    # T1-T4: 正常系
    src = (
        "program demo(input, output);\n"
        "var a, b: integer; c: char; f: boolean;\n"
        "begin\n"
        "  a := 10;\n"
        "  b := a;\n"
        "  c := 'A';\n"
        "  f := true;\n"
        "  gotoxy(a, b);\n"
        "  putchar(c);\n"
        "  putstr('he\"llo\\world');\n"
        "end.\n"
    )
    out = compile_src(src)

    assert 'int a;' in out and 'int b;' in out and 'char c;' in out and 'bool f;' in out, out
    print('T1 PASS')

    assert 'a = 10;' in out and 'b = a;' in out and 'c = 65;' in out and 'f = true;' in out, out
    print('T2 PASS')

    assert 'gotoxy(a, b);' in out and 'putchar(c);' in out, out
    print('T3 PASS')

    assert 'fputs("he\\"llo\\\\world", stdout);' in out, out
    print('T4 PASS')

    # T5-T7: 異常系
    for label, bad, expected_msg in [
        ('T5', "program p; var x: integer; x: char; begin end.", "Duplicate variable declaration 'x'"),
        ('T6', "program p; var x: integer; begin y := 1; end.", "Undeclared variable 'y'"),
        ('T7', "program p; var x: real; begin end.", "Expected KW"),
    ]:
        try:
            compile_src(bad)
            raise AssertionError(f'{label} FAIL (no error)')
        except ValueError as e:
            assert expected_msg in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    run_tests()