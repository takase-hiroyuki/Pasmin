import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage05 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def main():
    # V1-V4: 正常系
    src = (
        "program io_demo;\n"
        "var n: integer; ch: char; ok: boolean;\n"
        "begin\n"
        "  n := 42;\n"
        "  ch := 'A';\n"
        "  ok := true;\n"
        "  write('val=', n, ch, ok);\n"
        "  writeln('done', n);\n"
        "  writeln;\n"
        "  writeln();\n"
        "  writeln(n + 1, n > 0);\n"
        "end.\n"
    )
    out = compile_src(src)

    assert (
        'fputs("val=", stdout);' in out
        and 'printf("%d", n);' in out
        and 'putchar(ch);' in out
        and 'fputs((ok) ? "TRUE" : "FALSE", stdout);' in out
    ), out
    print('V1 PASS')

    assert 'fputs("done", stdout);' in out and "putchar('\\n');" in out, out
    print('V2 PASS')

    assert out.count("putchar('\\n');") == 4, out
    print('V3 PASS')

    assert 'printf("%d", (n + 1));' in out and 'fputs(((n > 0)) ? "TRUE" : "FALSE", stdout);' in out, out
    print('V4 PASS')

    # V5-V6: 異常系
    for label, bad, expected_msg in [
        ('V5', "program p; begin write(); end.", "write requires at least 1 argument"),
        ('V6', "program p; begin writeln(x); end.", "Undeclared variable 'x'"),
    ]:
        try:
            compile_src(bad)
            print(f'{label} FAIL (no error)')
        except ValueError as e:
            assert expected_msg in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    main()