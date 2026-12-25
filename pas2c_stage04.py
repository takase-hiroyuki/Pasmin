import sys

KEYWORDS = {
    'program', 'var', 'integer', 'char', 'boolean',
    'begin', 'end', 'if', 'then', 'else', 'while', 'do',
    'and', 'or', 'not', 'div', 'mod', 'true', 'false',
}

TYPE_MAP = {
    'integer': 'int',
    'char': 'char',
    'boolean': 'bool',
}


def tokenize(src):
    tokens = []
    i = 0
    n = len(src)
    line = 1
    while i < n:
        ch = src[i]
        if ch.isspace():
            if ch == '\n':
                line += 1
            i += 1
        elif ch == '{':
            i += 1
            while i < n and src[i] != '}':
                if src[i] == '\n':
                    line += 1
                i += 1
            if i >= n:
                raise ValueError(f"Line {line}: Unclosed comment '{{'")
            i += 1
        elif ch == '(' and i + 1 < n and src[i + 1] == '*':
            i += 2
            while i + 1 < n and not (src[i] == '*' and src[i + 1] == ')'):
                if src[i] == '\n':
                    line += 1
                i += 1
            if i + 1 >= n:
                raise ValueError(f"Line {line}: Unclosed comment '(*'")
            i += 2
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
        elif ch.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            tokens.append(('INT', int(src[i:j]), line))
            i = j
        elif ch == "'":
            j = i + 1
            chars = []
            while j < n:
                if src[j] == "'":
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
            if len(s) == 1:
                tokens.append(('CHAR', ord(s), line))
            else:
                tokens.append(('STR', s, line))
            i = j
        elif i + 1 < n and src[i:i + 2] in (':=', '<>', '<=', '>='):
            op = src[i:i + 2]
            tokens.append((op, op, line))
            i += 2
        else:
            tokens.append((ch, ch, line))
            i += 1
    tokens.append(('EOF', None, line))
    return tokens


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

    def parse_program(self):
        self.eat('KW', 'program')
        prog_name = self.eat('IDENT')[1]
        if self.peek()[0] == '(':
            self.eat('(')
            while self.peek()[0] != ')':
                self.eat()
            self.eat(')')
        self.eat(';')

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

        body = self.parse_compound_stmt()
        self.eat('.')
        return {'program': prog_name, 'vars': var_decls, 'stmts': body[1]}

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

    # --- 式のパース（Pascal の優先順位準拠） ---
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

        tok = self.eat('IDENT')
        name, line = tok[1], tok[2]
        if self.peek()[0] == ':=':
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
        else:
            raise ValueError(f"Line {line}: Expected ':=' or '(' after '{name}', got {self.peek()}")


def pass1_collect_symbols(ast):
    symtab = {}
    for name, ptype, line in ast['vars']:
        if name in symtab:
            raise ValueError(f"Line {line}: Duplicate variable declaration '{name}'")
        symtab[name] = ptype
    return symtab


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


def emit_expr(expr, symtab):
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


def emit_stmt(stmt, symtab, indent=1):
    pad = '    ' * indent
    kind = stmt[0]
    if kind == 'assign':
        _, name, expr, line = stmt
        if name not in symtab:
            raise ValueError(f"Line {line}: Undeclared variable '{name}'")
        val = emit_expr(expr, symtab)
        return [f'{pad}{name} = {val};']
    if kind == 'call':
        _, name, args, _ = stmt
        c_args = [emit_expr(a, symtab) for a in args]
        if name == 'putstr':
            return [f'{pad}fputs({c_args[0]}, stdout);']
        return [f'{pad}{name}({", ".join(c_args)});']
    if kind == 'block':
        lines = [f'{pad}{{']
        for s in stmt[1]:
            lines.extend(emit_stmt(s, symtab, indent + 1))
        lines.append(f'{pad}}}')
        return lines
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
    for name, ptype, _ in ast['vars']:
        lines.append(f'    {TYPE_MAP[ptype]} {name};')
    for stmt in ast['stmts']:
        lines.extend(emit_stmt(stmt, symtab, indent=1))
    lines.append('    return 0;')
    lines.append('}')
    return '\n'.join(lines) + '\n'


def main():
    src = sys.stdin.read()
    tokens = tokenize(src)
    ast = Parser(tokens).parse_program()
    symtab = pass1_collect_symbols(ast)
    sys.stdout.write(pass2_emit_c99(ast, symtab))


if __name__ == '__main__':
    main()