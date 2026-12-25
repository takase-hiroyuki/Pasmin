import pas2c_stage04 as p


def compile_src(src):
    toks = p.tokenize(src)
    ast = p.Parser(toks).parse_program()
    sym = p.pass1_collect_symbols(ast)
    return p.pass2_emit_c99(ast, sym)


def main():
    # V1-V5: 正常系
    src = (
        "program ctrl_demo;\n"
        "var a, i, sum: integer;\n"
        "begin\n"
        "  a := 5;\n"
        "  if a > 0 then a := a + 1;\n"
        "  if a = 6 then begin\n"
        "    sum := 0;\n"
        "  end else if a > 6 then begin\n"
        "    sum := 1;\n"
        "  end else begin\n"
        "    sum := 2;\n"
        "  end;\n"
        "  i := 0;\n"
        "  while i < 10 do begin\n"
        "    if (i mod 2) = 0 then sum := sum + i;\n"
        "    i := i + 1;\n"
        "  end;\n"
        "end.\n"
    )
    out = compile_src(src)

    assert 'if ((a > 0)) {' in out and 'a = (a + 1);' in out, out
    print('V1 PASS')

    assert 'if ((a == 6)) {' in out and '} else {' in out and 'sum = 2;' in out, out
    print('V2 PASS')

    assert '} else if ((a > 6)) {' in out, out
    print('V3 PASS')

    assert 'while ((i < 10)) {' in out and 'i = (i + 1);' in out, out
    print('V4 PASS')

    assert '        if ((((i % 2)) == 0)) {' in out, out
    print('V5 PASS')

    # V6-V10: 異常系
    for label, bad, expected_msg in [
        ('V6', "program p; var a: integer; begin if a > 0 a := 1; end.", "Expected KW, got ('IDENT', 'a', 1)"),
        ('V7', "program p; var a: integer; begin while a > 0 a := 1; end.", "Expected KW, got ('IDENT', 'a', 1)"),
        ('V8', "program p; var a: integer; begin a > 0 then a := 1; end.", "Expected ':=' or '(' after 'a', got ('>', '>', 1)"),
        ('V9', "program p; var a: integer; begin a > 0 do a := 1; end.", "Expected ':=' or '(' after 'a', got ('>', '>', 1)"),
        ('V10', "program p; var a: integer; begin else a := 1; end.", "Expected IDENT, got ('KW', 'else', 1)"),
    ]:
        try:
            compile_src(bad)
            print(f'{label} FAIL (no error)')
        except ValueError as e:
            assert expected_msg in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    main()