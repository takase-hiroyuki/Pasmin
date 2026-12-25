import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage06 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def main():
    # W1-W4: 正常系
    src = (
        "program sub_demo;\n"
        "var g, res: integer;\n"
        "procedure sep;\n"
        "begin\n"
        "  writeln('---');\n"
        "end;\n"
        "procedure greet(n: integer);\n"
        "begin\n"
        "  writeln('n=', n + g);\n"
        "end;\n"
        "function add1(x: integer): integer;\n"
        "var y: integer;\n"
        "begin\n"
        "  y := x + 1;\n"
        "  add1 := y;\n"
        "end;\n"
        "begin\n"
        "  g := 5;\n"
        "  sep();\n"
        "  greet(3);\n"
        "  res := add1(10);\n"
        "  writeln(add1(res));\n"
        "end.\n"
    )
    out = compile_src(src)

    assert 'static void sep(void) {' in out and 'static void greet(int n) {' in out, out
    print('W1 PASS')

    assert 'static int add1(int x) {' in out and 'int _ret;' in out and 'int y;' in out and '_ret = y;' in out and 'return _ret;' in out, out
    print('W2 PASS')

    assert 'res = add1(10);' in out and 'printf("%d", add1(res));' in out, out
    print('W3 PASS')

    assert 'static int g;' in out and 'printf("%d", (n + g));' in out, out
    print('W4 PASS')

    # W5-W8: 異常系
    for label, bad, expected_msg in [
        ('W5', "program p; procedure foo; begin end; procedure foo; begin end; begin end.", "Duplicate subroutine declaration 'foo'"),
        ('W6', "program p; procedure foo(x: integer); var x: integer; begin end; begin end.", "Duplicate variable declaration 'x' in 'foo'"),
        ('W7', "program p; begin unknown(1); end.", "Undefined subroutine 'unknown'"),
        ('W8', "program p; function add1(x: integer): integer; begin add1 := x; end; begin writeln(add1(1, 2)); end.", "Argument count mismatch for 'add1': expected 1, got 2"),
    ]:
        try:
            compile_src(bad)
            print(f'{label} FAIL (no error)')
        except ValueError as e:
            assert expected_msg in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    main()