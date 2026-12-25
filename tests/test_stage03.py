import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage03 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def run_tests():
    # U1-U5: 正常系
    src = (
        "program expr_demo;\n"
        "var a, b, x: integer; f, g: boolean;\n"
        "begin\n"
        "  a := 1 + 2 * 3;\n"
        "  b := (a div 2) + (a mod 2);\n"
        "  x := (a + b) * -2;\n"
        "  f := (a = b) or (a <> b) and (a < b);\n"
        "  g := not f;\n"
        "  gotoxy(a + 1, b * 2);\n"
        "end.\n"
    )
    out = compile_src(src)

    assert 'a = (1 + (2 * 3));' in out and 'b = (((a / 2)) + ((a % 2)));' in out, out
    print('U1 PASS')

    assert 'x = (((a + b)) * -2);' in out and 'g = !f;' in out, out
    print('U2 PASS')

    assert '==' in out and '!=' in out and '<' in out, out
    print('U3 PASS')

    assert '||' in out and '&&' in out, out
    print('U4 PASS')

    assert 'gotoxy((a + 1), (b * 2));' in out, out
    print('U5 PASS')

    # U6-U7: 異常系
    for label, bad, expected_msg in [
        ('U6', "program p; var a: integer; begin a := 1 + z; end.", "Undeclared variable 'z'"),
        ('U7', "program p; var a: integer; begin a := (1 + 2; end.", "Expected )"),
    ]:
        try:
            compile_src(bad)
            raise AssertionError(f'{label} FAIL (no error)')
        except ValueError as e:
            assert expected_msg in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    run_tests()