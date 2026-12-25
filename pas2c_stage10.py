import sys

# ==============================================================================
# 定数定義
# ==============================================================================
# Pascal の予約語一覧（小文字で比較する）
# Stage 08 で 'for', 'to', 'downto', 'repeat', 'until' を追加
KEYWORDS = {
    'program', 'var', 'integer', 'char', 'boolean', 'string',
    'array', 'of',
    'procedure', 'function',
    'begin', 'end', 'if', 'then', 'else', 'while', 'do',
    'for', 'to', 'downto', 'repeat', 'until',
    'and', 'or', 'not', 'div', 'mod', 'true', 'false',
}

# Pascal のスカラー型名を C99 の型名に変換するための対応表
TYPE_MAP = {
    'integer': 'int',
    'char': 'char',
    'boolean': 'bool',
}

# 組み込み手続き（未定義チェックから除外し、特別にコード生成する）
BUILTINS = {'write', 'writeln', 'putstr', 'gotoxy', 'putchar', 'getchar', 'readkey'}

# 固定長 string 型の最大バイト長（C99 では +1 して char s[256]; とする）
STRING_MAX_LEN = 255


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

        # { ... } 形式のコメントをスキップする（コメント内は非 ASCII も許容）
        elif ch == '{':
            i += 1
            while i < n and src[i] != '}':
                if src[i] == '\n':
                    line += 1
                i += 1
            if i >= n:
                raise ValueError(f"Line {line}: Unclosed comment '{{'")
            i += 1

        # (* ... *) 形式のコメントをスキップする（コメント内は非 ASCII も許容）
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
            if j < n and (src[j].isalpha() or src[j] == '_'):
                raise SyntaxError(f"Line {line}: Invalid integer literal")
            tokens.append(('INT', int(src[i:j]), line))
            i = j

        # シングルクォートで囲まれた文字または文字列リテラルを読み取る
        elif ch == "'":
            j = i + 1
            chars = []
            lit_line = line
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
                    # 非 ASCII 文字（全角文字など）が混入していたらエラーにする
                    if ord(src[j]) > 127:
                        raise ValueError(
                            f"Line {line}: Non-ASCII character is not supported in string/char literal"
                        )
                    if src[j] == '\n':
                        line += 1
                    chars.append(src[j])
                    j += 1
            s = ''.join(chars)
            # 1 文字だけなら文字リテラル (CHAR: 文字コード)、それ以外は文字列リテラル (STR)
            if len(s) == 1:
                tokens.append(('CHAR', ord(s), lit_line))
            else:
                tokens.append(('STR', s, lit_line))
            i = j

        # 2 文字からなる演算子・記号 (:=, <>, <=, >=, ..) を読み取る
        elif i + 1 < n and src[i:i + 2] in (':=', '<>', '<=', '>=', '..'):
            op = src[i:i + 2]
            tokens.append((op, op, line))
            i += 2

        # 上記以外の 1 文字記号 (+, -, *, ;, (, ), [, ], ., =, <, > など)
        else:
            tokens.append((ch, ch, line))
            i += 1

    # 末尾の番兵として EOF トークンを追加する
    tokens.append(('EOF', None, line))
    return tokens


# ==============================================================================
# 構文解析（Parser）
#   トークン列を再帰下降構文解析で AST（抽象構文木）に変換する
# ==============================================================================
class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def eat(self, kind=None, value=None):
        tok = self.tokens[self.pos]
        if kind is not None and tok[0] != kind:
            raise ValueError(f"Line {tok[2]}: Expected {kind}, got {tok}")
        if value is not None and tok[1] != value:
            raise ValueError(f"Line {tok[2]}: Expected '{value}', got {tok}")
        self.pos += 1
        return tok

    # 型指定を読み取る
    # - スカラー型: 'integer' | 'char' | 'boolean'
    # - 固定長文字列: 'string'
    # - 1次元配列: ('array', low, high, elem_type)
    def parse_type(self):
        tok = self.eat('KW')
        if tok[1] in TYPE_MAP:
            return tok[1]
        if tok[1] == 'string':
            return 'string'
        if tok[1] == 'array':
            self.eat('[')
            low_tok = self.eat('INT')
            self.eat('..')
            high_tok = self.eat('INT')
            self.eat(']')
            self.eat('KW', 'of')
            elem_tok = self.eat('KW')
            if elem_tok[1] not in TYPE_MAP:
                raise ValueError(
                    f"Line {elem_tok[2]}: Unsupported array element type '{elem_tok[1]}'"
                )
            if low_tok[1] > high_tok[1]:
                raise ValueError(
                    f"Line {low_tok[2]}: Array lower bound ({low_tok[1]}) > upper bound ({high_tok[1]})"
                )
            return ('array', low_tok[1], high_tok[1], elem_tok[1])
        raise ValueError(f"Line {tok[2]}: Unknown type '{tok[1]}'")

    # var 宣言部を読み取る（グローバル・ローカル共通）
    def parse_var_decls(self):
        var_decls = []
        if self.peek()[:2] == ('KW', 'var'):
            self.eat('KW', 'var')
            while self.peek()[0] == 'IDENT':
                first_tok = self.eat('IDENT')
                names = [first_tok[1]]
                while self.peek()[0] == ',':
                    self.eat(',')
                    names.append(self.eat('IDENT')[1])
                self.eat(':')
                vtype = self.parse_type()
                self.eat(';')
                for name in names:
                    var_decls.append((name, vtype, first_tok[2]))
        return var_decls

    # procedure / function の仮引数リストを読み取る（省略可）
    def parse_params(self):
        params = []
        if self.peek()[0] == '(':
            self.eat('(')
            if self.peek()[0] != ')':
                while True:
                    first_tok = self.eat('IDENT')
                    names = [first_tok[1]]
                    while self.peek()[0] == ',':
                        self.eat(',')
                        names.append(self.eat('IDENT')[1])
                    self.eat(':')
                    type_tok = self.eat('KW')
                    if type_tok[1] not in TYPE_MAP:
                        raise ValueError(f"Line {type_tok[2]}: Unknown type '{type_tok[1]}'")
                    for name in names:
                        params.append((name, type_tok[1], first_tok[2]))
                    if self.peek()[0] == ';':
                        self.eat(';')
                    else:
                        break
            self.eat(')')
        return params

    # procedure / function 定義 1 個を読み取る
    def parse_subroutine(self):
        kw_tok = self.eat('KW')
        kind = kw_tok[1]
        name_tok = self.eat('IDENT')
        name, line = name_tok[1], name_tok[2]

        params = self.parse_params()

        ret_type = None
        if kind == 'function':
            self.eat(':')
            ret_tok = self.eat('KW')
            if ret_tok[1] not in TYPE_MAP:
                raise ValueError(f"Line {ret_tok[2]}: Unknown return type '{ret_tok[1]}'")
            ret_type = ret_tok[1]

        self.eat(';')
        local_vars = self.parse_var_decls()
        body = self.parse_compound_stmt()
        self.eat(';')

        return {
            'kind': kind,
            'name': name,
            'params': params,
            'ret_type': ret_type,
            'vars': local_vars,
            'stmts': body[1],
            'line': line,
        }

    # プログラム全体
    def parse_program(self):
        self.eat('KW', 'program')
        prog_name = self.eat('IDENT')[1]
        if self.peek()[0] == '(':
            self.eat('(')
            while self.peek()[0] != ')':
                self.eat()
            self.eat(')')
        self.eat(';')

        var_decls = self.parse_var_decls()

        subroutines = []
        while self.peek()[:2] in (('KW', 'procedure'), ('KW', 'function')):
            subroutines.append(self.parse_subroutine())

        body = self.parse_compound_stmt()
        self.eat('.')
        return {
            'program': prog_name,
            'vars': var_decls,
            'subroutines': subroutines,
            'stmts': body[1],
        }

    # 複合文: begin 文; 文; ... end
    def parse_compound_stmt(self):
        self.eat('KW', 'begin')
        stmts = []
        while self.peek()[:2] != ('KW', 'end'):
            if self.peek()[0] == ';':
                self.eat(';')
                continue
            stmts.append(self.parse_stmt())
            if self.peek()[0] == ';':
                self.eat(';')
        self.eat('KW', 'end')
        return ('block', stmts)

    # --- 式のパース ---

    def parse_expr(self):
        left = self.parse_simple_expr()
        tok = self.peek()
        if tok[0] in ('=', '<>', '<', '<=', '>', '>='):
            op = self.eat()[0]
            right = self.parse_simple_expr()
            return ('binop', op, left, right, tok[2])
        return left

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
            # 関数呼び出し式: name(args...)
            if self.peek()[0] == '(':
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
                return ('call_expr', t[1], args, t[2])
            # 配列要素参照: name[index]
            if self.peek()[0] == '[':
                self.eat('[')
                idx = self.parse_expr()
                self.eat(']')
                return ('index', t[1], idx, t[2])
            return ('var', t[1], t[2])
        raise ValueError(f"Line {t[2]}: Unexpected token in expression: {t}")

    def parse_stmt(self):
        tok = self.peek()

        if tok[:2] == ('KW', 'begin'):
            return self.parse_compound_stmt()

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

        if tok[:2] == ('KW', 'while'):
            line = self.eat('KW', 'while')[2]
            cond = self.parse_expr()
            self.eat('KW', 'do')
            body = self.parse_stmt()
            return ('while', cond, body, line)

        if tok[:2] == ('KW', 'for'):
            line = self.eat('KW', 'for')[2]
            var_name = self.eat('IDENT')[1]
            self.eat(':=')
            start_expr = self.parse_expr()
            dir_tok = self.peek()
            if dir_tok[0] == 'KW' and dir_tok[1] in ('to', 'downto'):
                direction = self.eat('KW')[1]
            else:
                raise ValueError(f"Line {dir_tok[2]}: Expected 'to' or 'downto', got {dir_tok}")
            end_expr = self.parse_expr()
            self.eat('KW', 'do')
            body = self.parse_stmt()
            return ('for', var_name, start_expr, direction, end_expr, body, line)

        if tok[:2] == ('KW', 'repeat'):
            line = self.eat('KW', 'repeat')[2]
            stmts = []
            while self.peek()[:2] != ('KW', 'until'):
                if self.peek()[0] == 'EOF':
                    raise ValueError(f"Line {self.peek()[2]}: Expected 'until', got EOF")
                if self.peek()[0] == ';':
                    self.eat(';')
                    continue
                stmts.append(self.parse_stmt())
                if self.peek()[0] == ';':
                    self.eat(';')
            self.eat('KW', 'until')
            cond = self.parse_expr()
            return ('repeat', stmts, cond, line)

        tok = self.eat('IDENT')
        name, line = tok[1], tok[2]
        # 配列要素への代入: a[i] := expr
        if self.peek()[0] == '[':
            self.eat('[')
            idx = self.parse_expr()
            self.eat(']')
            self.eat(':=')
            expr = self.parse_expr()
            return ('assign_index', name, idx, expr, line)
        elif self.peek()[0] == ':=':
            self.eat(':=')
            expr = self.parse_expr()
            return ('assign', name, expr, line)
        elif self.peek()[0] == '(':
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
            return ('call', name, [], line)
        else:
            raise ValueError(f"Line {line}: Expected ':=', '[', or '(' after '{name}', got {self.peek()}")


# ==============================================================================
# Pass 1: シンボル収集（2階層スコープ: グローバル / ローカル）
# ==============================================================================
def pass1_collect_symbols(ast):
    global_vars = {}
    for name, vtype, line in ast['vars']:
        if name in global_vars:
            raise ValueError(f"Line {line}: Duplicate variable declaration '{name}'")
        global_vars[name] = vtype

    subroutines = {}
    for sub in ast['subroutines']:
        sname = sub['name']
        sline = sub['line']
        if sname in subroutines:
            raise ValueError(f"Line {sline}: Duplicate subroutine declaration '{sname}'")

        locals_tab = {}
        for pname, ptype, pline in sub['params']:
            if pname in locals_tab:
                raise ValueError(f"Line {pline}: Duplicate parameter declaration '{pname}' in '{sname}'")
            locals_tab[pname] = ptype
        for vname, vtype, vline in sub['vars']:
            if vname in locals_tab:
                raise ValueError(f"Line {vline}: Duplicate variable declaration '{vname}' in '{sname}'")
            locals_tab[vname] = vtype

        subroutines[sname] = {
            'kind': sub['kind'],
            'params': sub['params'],
            'ret_type': sub['ret_type'],
            'locals': locals_tab,
        }

    return {'globals': global_vars, 'subroutines': subroutines}


# ==============================================================================
# Pass 2: C99 コード生成
# ==============================================================================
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

UNOP_MAP = {
    '+': '+',
    '-': '-',
    'not': '!',
}


def is_array_type(vtype):
    return isinstance(vtype, tuple) and vtype[0] == 'array'


# 変数宣言 1 行を C99 の宣言文字列に変換する
def format_var_decl(name, vtype, static=False):
    prefix = 'static ' if static else ''
    if vtype == 'string':
        return f'{prefix}char {name}[{STRING_MAX_LEN + 1}];'
    if is_array_type(vtype):
        _, low, high, elem = vtype
        size = high - low + 1
        return f'{prefix}{TYPE_MAP[elem]} {name}[{size}];'
    return f'{prefix}{TYPE_MAP[vtype]} {name};'


def lookup_var(name, line, sym, local_vars=None):
    if local_vars is not None and name in local_vars:
        return local_vars[name]
    if name in sym['globals']:
        return sym['globals'][name]
    raise ValueError(f"Line {line}: Undeclared variable '{name}'")


def check_subroutine_call(name, args, line, sym):
    low = name.lower()
    if low in BUILTINS:
        return None
    if name not in sym['subroutines']:
        raise ValueError(f"Line {line}: Undefined subroutine '{name}'")
    info = sym['subroutines'][name]
    expected = len(info['params'])
    if len(args) != expected:
        raise ValueError(
            f"Line {line}: Argument count mismatch for '{name}': expected {expected}, got {len(args)}"
        )
    return info


def infer_expr_type(expr, sym, local_vars=None):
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
        vtype = lookup_var(expr[1], expr[2], sym, local_vars)
        if is_array_type(vtype):
            raise ValueError(f"Line {expr[2]}: Array variable '{expr[1]}' requires an index")
        return vtype
    if kind == 'index':
        _, name, _, line = expr
        vtype = lookup_var(name, line, sym, local_vars)
        if not is_array_type(vtype):
            raise ValueError(f"Line {line}: Variable '{name}' is not an array")
        return vtype[3]
    if kind == 'call_expr':
        _, name, args, line = expr
        if name.lower() in ('getchar', 'readkey'):
            if len(args) != 0:
                raise ValueError(f"Line {line}: Argument count mismatch for '{name}': expected 0, got {len(args)}")
            return 'integer'
        info = check_subroutine_call(name, args, line, sym)
        if info is None or info['kind'] != 'function':
            raise ValueError(f"Line {line}: '{name}' is not a function")
        return info['ret_type']
    if kind == 'paren':
        return infer_expr_type(expr[1], sym, local_vars)
    if kind == 'unop':
        _, op, operand, _ = expr
        if op == 'not':
            return 'boolean'
        return infer_expr_type(operand, sym, local_vars)
    if kind == 'binop':
        _, op, _, _, _ = expr
        if op in ('=', '<>', '<', '<=', '>', '>=', 'and', 'or'):
            return 'boolean'
        return 'integer'
    raise ValueError(f"Unknown expr node: {expr}")


def emit_expr(expr, sym, local_vars=None):
    kind = expr[0]
    if kind in ('int', 'char'):
        return str(expr[1])
    if kind == 'bool':
        return expr[1]
    if kind == 'str':
        esc = expr[1].replace('\\', '\\\\').replace('"', '\\"')
        return f'"{esc}"'
    if kind == 'var':
        name, line = expr[1], expr[2]
        vtype = lookup_var(name, line, sym, local_vars)
        if is_array_type(vtype):
            raise ValueError(f"Line {line}: Array variable '{name}' requires an index")
        return name
    if kind == 'index':
        _, name, idx_expr, line = expr
        vtype = lookup_var(name, line, sym, local_vars)
        if not is_array_type(vtype):
            raise ValueError(f"Line {line}: Variable '{name}' is not an array")
        low = vtype[1]
        idx_c = emit_expr(idx_expr, sym, local_vars)
        return f'{name}[({idx_c} - {low})]'
    if kind == 'call_expr':
        _, name, args, line = expr
        if name.lower() == 'getchar':
            if len(args) != 0:
                raise ValueError(f"Line {line}: Argument count mismatch for '{name}': expected 0, got {len(args)}")
            return 'getchar()'
        if name.lower() == 'readkey':
            if len(args) != 0:
                raise ValueError(f"Line {line}: Argument count mismatch for '{name}': expected 0, got {len(args)}")
            return 'readkey()'
        info = check_subroutine_call(name, args, line, sym)
        if info is None or info['kind'] != 'function':
            raise ValueError(f"Line {line}: '{name}' is not a function")
        c_args = [emit_expr(a, sym, local_vars) for a in args]
        return f'{name}({", ".join(c_args)})'
    if kind == 'paren':
        return f'({emit_expr(expr[1], sym, local_vars)})'
    if kind == 'unop':
        _, op, operand, _ = expr
        return f'{UNOP_MAP[op]}{emit_expr(operand, sym, local_vars)}'
    if kind == 'binop':
        _, op, left, right, _ = expr
        return f'({emit_expr(left, sym, local_vars)} {BINOP_MAP[op]} {emit_expr(right, sym, local_vars)})'
    raise ValueError(f"Unknown expr node: {expr}")


def emit_write_calls(args, newline, sym, pad, local_vars=None):
    lines = []
    for arg in args:
        t = infer_expr_type(arg, sym, local_vars)
        val = emit_expr(arg, sym, local_vars)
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
    if newline:
        lines.append(f'{pad}putchar(\'\\n\');')
    return lines


def emit_stmt(stmt, sym, indent=1, local_vars=None, current_func_name=None):
    pad = '    ' * indent
    kind = stmt[0]

    # 配列要素への代入: a[i] := expr -> a[(i - low)] = expr;
    if kind == 'assign_index':
        _, name, idx_expr, expr, line = stmt
        vtype = lookup_var(name, line, sym, local_vars)
        if not is_array_type(vtype):
            raise ValueError(f"Line {line}: Variable '{name}' is not an array")
        low = vtype[1]
        idx_c = emit_expr(idx_expr, sym, local_vars)
        val_c = emit_expr(expr, sym, local_vars)
        return [f'{pad}{name}[({idx_c} - {low})] = {val_c};']

    # 代入文
    if kind == 'assign':
        _, name, expr, line = stmt
        if current_func_name is not None and name == current_func_name:
            val = emit_expr(expr, sym, local_vars)
            return [f'{pad}_ret = {val};']
        vtype = lookup_var(name, line, sym, local_vars)
        if is_array_type(vtype):
            raise ValueError(f"Line {line}: Array variable '{name}' requires an index")
        if vtype == 'string':
            rhs_type = infer_expr_type(expr, sym, local_vars)
            if rhs_type != 'string':
                raise ValueError(
                    f"Line {line}: Type mismatch assigning '{rhs_type}' to string variable '{name}'"
                )
            val = emit_expr(expr, sym, local_vars)
            return [f'{pad}snprintf({name}, sizeof({name}), "%s", {val});']
        val = emit_expr(expr, sym, local_vars)
        return [f'{pad}{name} = {val};']

    if kind == 'call':
        _, name, args, line = stmt
        low = name.lower()
        if low == 'putstr':
            c_args = [emit_expr(a, sym, local_vars) for a in args]
            return [f'{pad}fputs({c_args[0]}, stdout);']
        if low == 'write':
            if not args:
                raise ValueError(f"Line {line}: write requires at least 1 argument")
            return emit_write_calls(args, False, sym, pad, local_vars)
        if low == 'writeln':
            return emit_write_calls(args, True, sym, pad, local_vars)
        check_subroutine_call(name, args, line, sym)
        c_args = [emit_expr(a, sym, local_vars) for a in args]
        return [f'{pad}{name}({", ".join(c_args)});']

    if kind == 'block':
        lines = [f'{pad}{{']
        for s in stmt[1]:
            lines.extend(emit_stmt(s, sym, indent + 1, local_vars, current_func_name))
        lines.append(f'{pad}}}')
        return lines

    if kind == 'if':
        _, cond, then_stmt, else_stmt, _ = stmt
        lines = [f'{pad}if ({emit_expr(cond, sym, local_vars)}) {{']
        if then_stmt[0] == 'block':
            for s in then_stmt[1]:
                lines.extend(emit_stmt(s, sym, indent + 1, local_vars, current_func_name))
        else:
            lines.extend(emit_stmt(then_stmt, sym, indent + 1, local_vars, current_func_name))
        if else_stmt is not None:
            if else_stmt[0] == 'if':
                sub = emit_stmt(else_stmt, sym, indent, local_vars, current_func_name)
                lines.append(f'{pad}}} else {sub[0].lstrip()}')
                lines.extend(sub[1:])
            else:
                lines.append(f'{pad}}} else {{')
                if else_stmt[0] == 'block':
                    for s in else_stmt[1]:
                        lines.extend(emit_stmt(s, sym, indent + 1, local_vars, current_func_name))
                else:
                    lines.extend(emit_stmt(else_stmt, sym, indent + 1, local_vars, current_func_name))
                lines.append(f'{pad}}}')
        else:
            lines.append(f'{pad}}}')
        return lines

    if kind == 'while':
        _, cond, body, _ = stmt
        lines = [f'{pad}while ({emit_expr(cond, sym, local_vars)}) {{']
        if body[0] == 'block':
            for s in body[1]:
                lines.extend(emit_stmt(s, sym, indent + 1, local_vars, current_func_name))
        else:
            lines.extend(emit_stmt(body, sym, indent + 1, local_vars, current_func_name))
        lines.append(f'{pad}}}')
        return lines

    if kind == 'for':
        _, var_name, start_expr, direction, end_expr, body, line = stmt
        vtype = lookup_var(var_name, line, sym, local_vars)
        if vtype != 'integer':
            raise ValueError(f"Line {line}: For loop variable '{var_name}' must be integer")
        start_c = emit_expr(start_expr, sym, local_vars)
        end_c = emit_expr(end_expr, sym, local_vars)
        op = '<=' if direction == 'to' else '>='
        step = '++' if direction == 'to' else '--'
        lines = [f'{pad}for ({var_name} = {start_c}; {var_name} {op} {end_c}; {var_name}{step}) {{']
        if body[0] == 'block':
            for s in body[1]:
                lines.extend(emit_stmt(s, sym, indent + 1, local_vars, current_func_name))
        else:
            lines.extend(emit_stmt(body, sym, indent + 1, local_vars, current_func_name))
        lines.append(f'{pad}}}')
        return lines

    if kind == 'repeat':
        _, stmts, cond, _ = stmt
        lines = [f'{pad}do {{']
        for s in stmts:
            lines.extend(emit_stmt(s, sym, indent + 1, local_vars, current_func_name))
        lines.append(f'{pad}}} while (!({emit_expr(cond, sym, local_vars)}));')
        return lines

    raise ValueError(f"Unknown stmt node: {stmt}")


def emit_subroutine(sub, sym):
    name = sub['name']
    kind = sub['kind']
    ret_c = 'void' if kind == 'procedure' else TYPE_MAP[sub['ret_type']]
    params_c = ', '.join(f'{TYPE_MAP[pt]} {pn}' for pn, pt, _ in sub['params'])
    if not params_c:
        params_c = 'void'

    lines = [f'static {ret_c} {name}({params_c}) {{']
    local_vars = sym['subroutines'][name]['locals']
    current_func_name = name if kind == 'function' else None

    if kind == 'function':
        lines.append(f'    {ret_c} _ret;')

    for vname, vtype, _ in sub['vars']:
        lines.append(f'    {format_var_decl(vname, vtype, static=False)}')

    for stmt in sub['stmts']:
        lines.extend(emit_stmt(stmt, sym, indent=1, local_vars=local_vars, current_func_name=current_func_name))

    if kind == 'function':
        lines.append('    return _ret;')

    lines.append('}')
    lines.append('')
    return lines


def pass2_emit_c99(ast, sym):
    lines = [
        '#include <stdio.h>',
        '#include <stdbool.h>',
        '#include <stdlib.h>',
        '#include <unistd.h>',
        '#include <termios.h>',
        '#include <fcntl.h>',
        '',
        'static struct termios _orig_termios;',
        'static int _raw_mode_enabled = 0;',
        'static void _disable_raw_mode(void) {',
        '    if (_raw_mode_enabled) {',
        '        tcsetattr(STDIN_FILENO, TCSAFLUSH, &_orig_termios);',
        '        _raw_mode_enabled = 0;',
        '    }',
        '}',
        'static void _enable_raw_mode(void) {',
        '    if (_raw_mode_enabled || !isatty(STDIN_FILENO)) return;',
        '    if (tcgetattr(STDIN_FILENO, &_orig_termios) == -1) return;',
        '    atexit(_disable_raw_mode);',
        '    struct termios raw = _orig_termios;',
        '    raw.c_lflag &= ~(ICANON | ECHO);',
        '    raw.c_cc[VMIN] = 0;',
        '    raw.c_cc[VTIME] = 0;',
        '    if (tcsetattr(STDIN_FILENO, TCSAFLUSH, &raw) == 0) {',
        '        _raw_mode_enabled = 1;',
        '    }',
        '}',
        'static int readkey(void) {',
        '    _enable_raw_mode();',
        '    unsigned char ch = 0;',
        '    ssize_t n = read(STDIN_FILENO, &ch, 1);',
        '    return (n == 1) ? (int)ch : -1;',
        '}',
        'static void gotoxy(int x, int y) {',
        '    printf("\\x1b[%d;%dH", y + 1, x + 1);',
        '}',
        '',
    ]

    for name, vtype, _ in ast['vars']:
        lines.append(format_var_decl(name, vtype, static=True))
    if ast['vars']:
        lines.append('')

    for sub in ast['subroutines']:
        ret_c = TYPE_MAP[sub['ret_type']] if sub['kind'] == 'function' else 'void'
        params_c = ', '.join(f'{TYPE_MAP[pt]} {pn}' for pn, pt, _ in sub['params']) or 'void'
        lines.append(f'static {ret_c} {sub["name"]}({params_c});')
    if ast['subroutines']:
        lines.append('')

    for sub in ast['subroutines']:
        lines.extend(emit_subroutine(sub, sym))

    lines.append('int main(void) {')
    for stmt in ast['stmts']:
        lines.extend(emit_stmt(stmt, sym, indent=1, local_vars=None, current_func_name=None))
    lines.append('    return 0;')
    lines.append('}')
    return '\n'.join(lines) + '\n'


def main():
    src = sys.stdin.read()
    tokens = tokenize(src)
    ast = Parser(tokens).parse_program()
    sym = pass1_collect_symbols(ast)
    sys.stdout.write(pass2_emit_c99(ast, sym))


if __name__ == '__main__':
    main()