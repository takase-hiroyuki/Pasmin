import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage07 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def main():
    # X1-X3: 正常系
    src = (
        "program arr_str_demo;\n"
        "var\n"
        "  a: array[0..9] of integer;\n"
        "  c: array[1..5] of char;\n"
        "  s: string;\n"
        "  i: integer;\n"
        "begin\n"
        "  i := 2;\n"
        "  a[i] := 42;\n"
        "  c[i] := 'A';\n"
        "  writeln(a[i]);\n"
        "  s := 'hello';\n"
        "  writeln(s);\n"
        "end.\n"
    )
    out = compile_src(src)

    assert 'static int a[10];' in out and 'static char c[5];' in out, out
    print('X1 PASS')

    assert 'a[(i - 0)] = 42;' in out and 'c[(i - 1)] = 65;' in out and 'printf("%d", a[(i - 0)]);' in out, out
    print('X2 PASS')

    assert 'static char s[256];' in out and 'snprintf(s, sizeof(s), "%s", "hello");' in out and 'fputs(s, stdout);' in out, out
    print('X3 PASS')

    # X4-X9: 異常系（X8/X9 はコンソールのエンコーディング影響を避けるため \uXXXX で記述）
    for label, bad, expected_msg in [
        ('X4', "program p; var a: array[5..2] of integer; begin end.", "Array lower bound (5) > upper bound (2)"),
        ('X5', "program p; var i: integer; begin i[0] := 1; end.", "Variable 'i' is not an array"),
        ('X6', "program p; var a: array[0..3] of integer; begin a := 1; end.", "Array variable 'a' requires an index"),
        ('X7', "program p; var s: string; begin s := 123; end.", "Type mismatch assigning 'integer' to string variable 's'"),
        ('X8', "program p; var s: string; begin s := '\u3042\u3044'; end.", "Non-ASCII character is not supported in string/char literal"),
        ('X9', "program p; var c: char; begin c := '\u6f22'; end.", "Non-ASCII character is not supported in string/char literal"),
    ]:
        try:
            compile_src(bad)
            print(f'{label} FAIL (no error)')
        except ValueError as e:
            assert expected_msg in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    main()