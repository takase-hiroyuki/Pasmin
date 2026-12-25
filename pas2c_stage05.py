import sys

# ==============================================================================
# 定数定義
# ==============================================================================
# Pascal の予約語一覧（小文字で比較する）
KEYWORDS = {
    'program', 'var', 'integer', 'char', 'boolean',
    'begin', 'end', 'if', 'then', 'else', 'while', 'do',
    'and', 'or', 'not', 'div', 'mod', 'true', 'false',
}

# Pascal の型名を C99 の型名に変換するための対応表
TYPE_MAP = {
    'integer': 'int',
    'char': 'char',
    'boolean': 'bool',
}


# ==============================================================================
# 字句解析（Lexer）
#   ソース文字列を先頭から走査し、(種別, 値, 行番号) のタプルのリストに分解する
# ==============================================================================
def tokenize(src):
    tokens = []
    i = 0
    n = len(src)
    line = 1  # エラー表示用の現在の行番号

    while i < n:
        ch = src[i]

        # 空白文字（スペース・タブ・改行）をスキップする。改行なら行番号を増やす
        if ch.isspace():
            if ch == '\n':
                line += 1
            i += 1

        # { ... } 形式のコメントをスキップする
        elif ch == '{':
            i += 1
            while i < n and src[i] != '}':
                if src[i] == '\n':
                    line += 1
                i += 1
            if i >= n:
                raise ValueError(f"Line {line}: Unclosed comment '{{'")
            i += 1

        # (* ... *) 形式のコメントをスキップする
        elif ch == '(' and i + 1 < n and src[i + 1] == '*':
            i += 2
            while i + 1 < n and not (src[i] == '*' and src[i + 1] == ')'):
                if src[i] == '\n':
                    line += 1
                i += 1
            if i + 1 >= n:
                raise ValueError(f"Line {line}: Unclosed comment '(*'")
            i += 2

        # 英字または '_' で始まる単語を読み取る（予約語か識別子かを判定する）
        elif ch.isalpha() or ch == '_':
            j = i
            while j < n and (src[j].isalnum() or src[j] == '_'):
                j += 1
            word = src[i:j]
            low = word.lower()
            # 予約語は大文字小文字を区別せず KW として登録する
            if low in KEYWORDS:
                tokens.append(('KW', low, line))
            else:
                tokens.append(('IDENT', word, line))
            i = j

        # 数字の連続を整数リテラル (INT) として読み取る
        elif ch.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            tokens.append(('INT', int(src[i:j]), line))
            i = j

        # シングルクォートで囲まれた文字または文字列リテラルを読み取る
        elif ch == "'":
            j = i + 1
            chars = []
            while j < n:
                if src[j] == "'":
                    # '' はエスケープされたシングルクォート 1 文字として扱う
                    if j + 1 < n and src[j + 1] == "'":
                        chars.append("'")
                        j += 2
                    else:
                        j += 1
                        break
                else:
                    if src[j] == '\n':
                        line += 1
                    chars.append(src[j])
                    j += 1
            s = ''.join(chars)
            # 1 文字だけなら文字リテラル (CHAR: 文字コード)、それ以外は文字列リテラル (STR)
            if len(s) == 1:
                tokens.append(('CHAR', ord(s), line))
            else:
                tokens.append(('STR', s, line))
            i = j

        # 2 文字からなる演算子・記号 (:=, <>, <=, >=) を読み取る
        elif i + 1 < n and src[i:i + 2] in (':=', '<>', '<=', '>='):
            op = src[i:i + 2]
            tokens.append((op, op, line))
            i += 2

        # 上記以外の 1 文字記号 (+, -, *, ;, (, ), ., =, <, > など) をそのままトークンにする
        else:
            tokens.append((ch, ch, line))
            i += 1

    # 末尾の番兵として EOF トークンを追加する
    tokens.append(('EOF', None, line))
    return tokens


# ==============================================================================
# 構文解析（Parser）
#   トークン列を再帰下降構文解析で AST（抽象構文木: タプルと辞書の木）に変換する
# ==============================================================================
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0  # 現在見ているトークンのインデックス

    # 現在のトークンを消費せずに返す
    def peek(self):
        return self.tokens[self.pos]

    # 現在のトークンが期待した種別(kind)・値(value)と一致するか確認し、1つ進める
    def eat(self, kind=None, value=None):
        tok = self.tokens[self.pos]
        if kind is not None and tok[0] != kind:
            raise ValueError(f"Line {tok[2]}: Expected {kind}, got {tok}")
        if value is not None and tok[1] != value:
            raise ValueError(f"Line {tok[2]}: Expected '{value}', got {tok}")
        self.pos += 1
        return tok

    # プログラム全体: program 名前 (引数...)?; var宣言?; begin ... end.
    def parse_program(self):
        self.eat('KW', 'program')
        prog_name = self.eat('IDENT')[1]
        # program foo(input, output); のように括弧付きヘッダがある場合は読み飛ばす
        if self.peek()[0] == '(':
            self.eat('(')
            while self.peek()[0] != ')':
                self.eat()
            self.eat(')')
        self.eat(';')

        # var 宣言部があれば、変数名リストと型を読み取って var_decls に集める
        var_decls = []
        if self.peek()[:2] == ('KW', 'var'):
            self.eat('KW', 'var')
            while self.peek()[0] == 'IDENT':
                names = [self.eat('IDENT')[1]]
                while self.peek()[0] == ',':
                    self.eat(',')
                    names.append(self.eat('IDENT')[1])
                self.eat(':')
                type_tok = self.eat('KW')
                if type_tok[1] not in TYPE_MAP:
                    raise ValueError(f"Line {type_tok[2]}: Unknown type '{type_tok[1]}'")
                self.eat(';')
                for name in names:
                    var_decls.append((name, type_tok[1], type_tok[2]))

        # 本文の複合文 begin ... end と末尾のピリオド '.' をパースする
        body = self.parse_compound_stmt()
        self.eat('.')
        return {'program': prog_name, 'vars': var_decls, 'stmts': body[1]}

    # 複合文: begin 文; 文; ... end
    def parse_compound_stmt(self):
        self.eat('KW', 'begin')
        stmts = []
        while self.peek()[:2] != ('KW', 'end'):
            # 空文（連続する ';'）は読み飛ばす
            if self.peek()[0] == ';':
                self.eat(';')
                continue
            stmts.append(self.parse_stmt())
            if self.peek()[0] == ';':
                self.eat(';')
        self.eat('KW', 'end')
        return ('block', stmts)

    # --- 式のパース（Pascal の演算子優先順位に従い、弱い順に呼び出す） ---

    # 比較演算 (=, <>, <, <=, >, >=) をパースする（優先度: 低）
    def parse_expr(self):
        left = self.parse_simple_expr()
        tok = self.peek()
        if tok[0] in ('=', '<>', '<', '<=', '>', '>='):
            op = self.eat()[0]
            right = self.parse_simple_expr()
            return ('binop', op, left, right, tok[2])
        return left

    # 加減算と論理和 (+, -, or) をパースする（優先度: 中）
    def parse_simple_expr(self):
        left = self.parse_term()
        while True:
            tok = self.peek()
            if tok[0] in ('+', '-'):
                op = self.eat()[0]
                right = self.parse_term()
                left = ('binop', op, left, right, tok[2])
            elif tok[0] == 'KW' and tok[1] == 'or':
                op = self.eat()[1]
                right = self.parse_term()
                left = ('binop', op, left, right, tok[2])
            else:
                break
        return left

    # 乗除算・剰余と論理積 (*, div, mod, and) をパースする（優先度: 高）
    def parse_term(self):
        left = self.parse_factor()
        while True:
            tok = self.peek()
            if tok[0] == '*':
                op = self.eat()[0]
                right = self.parse_factor()
                left = ('binop', op, left, right, tok[2])
            elif tok[0] == 'KW' and tok[1] in ('div', 'mod', 'and'):
                op = self.eat()[1]
                right = self.parse_factor()
                left = ('binop', op, left, right, tok[2])
            else:
                break
        return left

    # 最小単位の要素（括弧式、単項演算子、リテラル、変数）をパースする（優先度: 最高）
    def parse_factor(self):
        tok = self.peek()
        if tok[0] == '(':
            self.eat('(')
            expr = self.parse_expr()
            self.eat(')')
            return ('paren', expr)
        if tok[0] == 'KW' and tok[1] == 'not':
            self.eat('KW', 'not')
            return ('unop', 'not', self.parse_factor(), tok[2])
        if tok[0] in ('+', '-'):
            op = self.eat()[0]
            return ('unop', op, self.parse_factor(), tok[2])
        t = self.eat()
        if t[0] == 'INT':
            return ('int', t[1])
        if t[0] == 'CHAR':
            return ('char', t[1])
        if t[0] == 'STR':
            return ('str', t[1])
        if t[0] == 'KW' and t[1] in ('true', 'false'):
            return ('bool', t[1])
        if t[0] == 'IDENT':
            return ('var', t[1], t[2])
        raise ValueError(f"Line {t[2]}: Unexpected token in expression: {t}")

    # 1つの文（begin..end, if..then..else, while..do, 代入文, 手続き呼び出し）をパースする
    def parse_stmt(self):
        tok = self.peek()

        # 複合文
        if tok[:2] == ('KW', 'begin'):
            return self.parse_compound_stmt()

        # if 条件 then 文 (else 文)?
        if tok[:2] == ('KW', 'if'):
            line = self.eat('KW', 'if')[2]
            cond = self.parse_expr()
            self.eat('KW', 'then')
            then_stmt = self.parse_stmt()
            else_stmt = None
            if self.peek()[:2] == ('KW', 'else'):
                self.eat('KW', 'else')
                else_stmt = self.parse_stmt()
            return ('if', cond, then_stmt, else_stmt, line)

        # while 条件 do 文
        if tok[:2] == ('KW', 'while'):
            line = self.eat('KW', 'while')[2]
            cond = self.parse_expr()
            self.eat('KW', 'do')
            body = self.parse_stmt()
            return ('while', cond, body, line)

        # それ以外は識別子から始まる「代入文」または「手続き呼び出し」
        tok = self.eat('IDENT')
        name, line = tok[1], tok[2]
        if self.peek()[0] == ':=':
            # 変数 := 式
            self.eat(':=')
            expr = self.parse_expr()
            return ('assign', name, expr, line)
        elif self.peek()[0] == '(':
            # 手続き名(引数1, 引数2, ...)
            self.eat('(')
            args = []
            if self.peek()[0] != ')':
                while True:
                    args.append(self.parse_expr())
                    if self.peek()[0] == ',':
                        self.eat(',')
                    else:
                        break
            self.eat(')')
            return ('call', name, args, line)
        elif name.lower() == 'writeln':
            # 引数なし・括弧なしの writeln; を引数空の呼び出しとして扱う
            return ('call', name, [], line)
        else:
            raise ValueError(f"Line {line}: Expected ':=' or '(' after '{name}', got {self.peek()}")


# ==============================================================================
# Pass 1: シンボル収集
#   var 宣言された変数名と型を辞書 symtab に集め、重複宣言を検出する
# ==============================================================================
def pass1_collect_symbols(ast):
    symtab = {}
    for name, ptype, line in ast['vars']:
        if name in symtab:
            raise ValueError(f"Line {line}: Duplicate variable declaration '{name}'")
        symtab[name] = ptype
    return symtab


# ==============================================================================
# Pass 2: C99 コード生成
# ==============================================================================
# Pascal の二項演算子を C99 の演算子に変換する対応表
BINOP_MAP = {
    '+': '+',
    '-': '-',
    '*': '*',
    'div': '/',
    'mod': '%',
    '=': '==',
    '<>': '!=',
    '<': '<',
    '<=': '<=',
    '>': '>',
    '>=': '>=',
    'and': '&&',
    'or': '||',
}

# Pascal の単項演算子を C99 の演算子に変換する対応表
UNOP_MAP = {
    '+': '+',
    '-': '-',
    'not': '!',
}


# 式の AST ノードから、その式の Pascal 上の型（integer / char / boolean / string）を推定する
# write / writeln で printf("%d") や putchar() などの出力関数を選ぶために使う
def infer_expr_type(expr, symtab):
    kind = expr[0]
    if kind == 'int':
        return 'integer'
    if kind == 'char':
        return 'char'
    if kind == 'bool':
        return 'boolean'
    if kind == 'str':
        return 'string'
    if kind == 'var':
        name, line = expr[1], expr[2]
        if name not in symtab:
            raise ValueError(f"Line {line}: Undeclared variable '{name}'")
        return symtab[name]
    if kind == 'paren':
        return infer_expr_type(expr[1], symtab)
    if kind == 'unop':
        _, op, operand, _ = expr
        if op == 'not':
            return 'boolean'
        return infer_expr_type(operand, symtab)
    if kind == 'binop':
        _, op, _, _, _ = expr
        # 比較演算・論理演算の結果は常に boolean、算術演算は integer とする
        if op in ('=', '<>', '<', '<=', '>', '>=', 'and', 'or'):
            return 'boolean'
        return 'integer'
    raise ValueError(f"Unknown expr node: {expr}")


# 式の AST ノードを C99 の式文字列に変換する
def emit_expr(expr, symtab):
    kind = expr[0]
    if kind in ('int', 'char'):
        return str(expr[1])
    if kind == 'bool':
        return expr[1]
    if kind == 'str':
        # C の文字列リテラル内で安全に使えるよう \ と " をエスケープする
        esc = expr[1].replace('\\', '\\\\').replace('"', '\\"')
        return f'"{esc}"'
    if kind == 'var':
        name, line = expr[1], expr[2]
        if name not in symtab:
            raise ValueError(f"Line {line}: Undeclared variable '{name}'")
        return name
    if kind == 'paren':
        return f'({emit_expr(expr[1], symtab)})'
    if kind == 'unop':
        _, op, operand, _ = expr
        return f'{UNOP_MAP[op]}{emit_expr(operand, symtab)}'
    if kind == 'binop':
        _, op, left, right, _ = expr
        return f'({emit_expr(left, symtab)} {BINOP_MAP[op]} {emit_expr(right, symtab)})'
    raise ValueError(f"Unknown expr node: {expr}")


# write / writeln の各引数について、推定した型に応じた C99 の出力文を生成する
def emit_write_calls(args, newline, symtab, pad):
    lines = []
    for arg in args:
        t = infer_expr_type(arg, symtab)
        val = emit_expr(arg, symtab)
        if t == 'string':
            lines.append(f'{pad}fputs({val}, stdout);')
        elif t == 'integer':
            lines.append(f'{pad}printf("%d", {val});')
        elif t == 'char':
            lines.append(f'{pad}putchar({val});')
        elif t == 'boolean':
            lines.append(f'{pad}fputs(({val}) ? "TRUE" : "FALSE", stdout);')
        else:
            raise ValueError(f"Unsupported type for write/writeln: {t}")
    # writeln の場合だけ末尾に改行出力を追加する
    if newline:
        lines.append(f'{pad}putchar(\'\\n\');')
    return lines


# 文の AST ノードを C99 の行リストに変換する（indent はインデントの深さ）
def emit_stmt(stmt, symtab, indent=1):
    pad = '    ' * indent
    kind = stmt[0]

    # 代入文
    if kind == 'assign':
        _, name, expr, line = stmt
        if name not in symtab:
            raise ValueError(f"Line {line}: Undeclared variable '{name}'")
        val = emit_expr(expr, symtab)
        return [f'{pad}{name} = {val};']

    # 手続き呼び出し（putstr / write / writeln は組み込みとして特別扱い）
    if kind == 'call':
        _, name, args, line = stmt
        low = name.lower()
        if low == 'putstr':
            c_args = [emit_expr(a, symtab) for a in args]
            return [f'{pad}fputs({c_args[0]}, stdout);']
        if low == 'write':
            if not args:
                raise ValueError(f"Line {line}: write requires at least 1 argument")
            return emit_write_calls(args, False, symtab, pad)
        if low == 'writeln':
            return emit_write_calls(args, True, symtab, pad)
        c_args = [emit_expr(a, symtab) for a in args]
        return [f'{pad}{name}({", ".join(c_args)});']

    # 複合文 begin ... end -> { ... }
    if kind == 'block':
        lines = [f'{pad}{{']
        for s in stmt[1]:
            lines.extend(emit_stmt(s, symtab, indent + 1))
        lines.append(f'{pad}}}')
        return lines

    # if 文（else if は '} else if (...) {' の形で連結する）
    if kind == 'if':
        _, cond, then_stmt, else_stmt, _ = stmt
        lines = [f'{pad}if ({emit_expr(cond, symtab)}) {{']
        if then_stmt[0] == 'block':
            for s in then_stmt[1]:
                lines.extend(emit_stmt(s, symtab, indent + 1))
        else:
            lines.extend(emit_stmt(then_stmt, symtab, indent + 1))
        if else_stmt is not None:
            if else_stmt[0] == 'if':
                sub = emit_stmt(else_stmt, symtab, indent)
                lines.append(f'{pad}}} else {sub[0].lstrip()}')
                lines.extend(sub[1:])
            else:
                lines.append(f'{pad}}} else {{')
                if else_stmt[0] == 'block':
                    for s in else_stmt[1]:
                        lines.extend(emit_stmt(s, symtab, indent + 1))
                else:
                    lines.extend(emit_stmt(else_stmt, symtab, indent + 1))
                lines.append(f'{pad}}}')
        else:
            lines.append(f'{pad}}}')
        return lines

    # while 文
    if kind == 'while':
        _, cond, body, _ = stmt
        lines = [f'{pad}while ({emit_expr(cond, symtab)}) {{']
        if body[0] == 'block':
            for s in body[1]:
                lines.extend(emit_stmt(s, symtab, indent + 1))
        else:
            lines.extend(emit_stmt(body, symtab, indent + 1))
        lines.append(f'{pad}}}')
        return lines

    raise ValueError(f"Unknown stmt node: {stmt}")


# プログラム全体の C99 ソース文字列を生成する
def pass2_emit_c99(ast, symtab):
    lines = [
        '#include <stdio.h>',
        '#include <stdbool.h>',
        '',
        'static void gotoxy(int x, int y) {',
        '    printf("\\x1b[%d;%dH", y + 1, x + 1);',
        '}',
        '',
        'int main(void) {',
    ]
    # var で宣言されたローカル変数を C99 の型宣言として出力する
    for name, ptype, _ in ast['vars']:
        lines.append(f'    {TYPE_MAP[ptype]} {name};')
    # 本文の各文を順に出力する
    for stmt in ast['stmts']:
        lines.extend(emit_stmt(stmt, symtab, indent=1))
    lines.append('    return 0;')
    lines.append('}')
    return '\n'.join(lines) + '\n'


# エントリポイント: 標準入力から Pascal ソースを読み、C99 ソースを標準出力へ書く
def main():
    src = sys.stdin.read()
    tokens = tokenize(src)
    ast = Parser(tokens).parse_program()
    symtab = pass1_collect_symbols(ast)
    sys.stdout.write(pass2_emit_c99(ast, symtab))


if __name__ == '__main__':
    main()