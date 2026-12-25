import os
import sys

# リポジトリルート（親ディレクトリ）をインポートパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pas2c_stage01 as p


def run_tests():
    # S1-S6: 正常系
    src = (
        '{comment 1}\n'
        '(* multi\nline *)\n'
        'VAR var1 _foo := 123;\n'
        'if x <> 0 then y <= 1 >= 2;\n'
        'program integer char boolean begin end else while do and or not div mod true false\n'
        "'A' '''' 'hello' 'it''s'\n"
    )
    toks = p.tokenize(src)

    # S1: コメント除外・行番号
    assert ('KW', 'var', 4) in toks, f'S1/S2 failed: {toks}'
    print('S1 PASS')

    # S2: 全19キーワード
    expected_kws = {
        'program', 'var', 'integer', 'char', 'boolean',
        'begin', 'end', 'if', 'then', 'else', 'while', 'do',
        'and', 'or', 'not', 'div', 'mod', 'true', 'false',
    }
    actual_kws = {t[1] for t in toks if t[0] == 'KW'}
    assert expected_kws == actual_kws, f'S2 failed: diff={expected_kws ^ actual_kws}'
    print('S2 PASS')

    # S3: 識別子
    assert ('IDENT', 'var1', 4) in toks and ('IDENT', '_foo', 4) in toks, f'S3 failed: {toks}'
    print('S3 PASS')

    # S4: CHARリテラル
    assert ('CHAR', 65, 7) in toks and ('CHAR', 39, 7) in toks, f'S4 failed: {toks}'
    print('S4 PASS')

    # S5: STRリテラル
    assert ('STR', 'hello', 7) in toks and ('STR', "it's", 7) in toks, f'S5 failed: {toks}'
    print('S5 PASS')

    # S6: 2文字演算子・整数・1文字記号
    assert (':=', ':=', 4) in toks and ('INT', 123, 4) in toks
    assert ('<>', '<>', 5) in toks and ('<=', '<=', 5) in toks and ('>=', '>=', 5) in toks
    assert (';', ';', 4) in toks and (';', ';', 5) in toks
    print('S6 PASS')

    # S7-S8: 異常系（未閉鎖コメント）
    for label, bad, msg in [
        ('S7', 'line1\n{unclosed', "Unclosed comment '{'"),
        ('S8', 'line1\n(*unclosed', "Unclosed comment '(*'"),
    ]:
        try:
            p.tokenize(bad)
            raise AssertionError(f'{label} FAIL (no error)')
        except ValueError as e:
            assert msg in str(e) and 'Line 2' in str(e), f'{label} FAIL: {e}'
            print(f'{label} PASS ({e})')


if __name__ == '__main__':
    run_tests()