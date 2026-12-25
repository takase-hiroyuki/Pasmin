import sys

KEYWORDS = {
    'program', 'var', 'integer', 'char', 'boolean',
    'begin', 'end', 'if', 'then', 'else', 'while', 'do',
    'and', 'or', 'not', 'div', 'mod', 'true', 'false',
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
        # Pass 1 / 2 の骨組み: まずは最小の program ... begin ... end. を変換
        self.eat('KW', 'program')
        self.eat('IDENT')  # program name
        if self.peek()[0] == '(':
            self.eat('(')
            while self.peek()[0] != ')':
                self.eat()
            self.eat(')')
        self.eat(';')

        self.eat('KW', 'begin')

        stmts = []
        while self.peek()[:2] != ('KW', 'end'):
            name = self.eat('IDENT')[1]
            self.eat('(')
            args = []
            if self.peek()[0] != ')':
                while True:
                    t = self.eat()
                    if t[0] in ('INT', 'CHAR'):
                        args.append(str(t[1]))
                    elif t[0] == 'STR':
                        esc = t[1].replace('\\', '\\\\').replace('"', '\\"')
                        args.append(f'"{esc}"')
                    else:
                        args.append(str(t[1]))
                    if self.peek()[0] == ',':
                        self.eat(',')
                    else:
                        break
            self.eat(')')
            self.eat(';')

            if name == 'putstr':
                stmts.append(f'    fputs({args[0]}, stdout);')
            else:
                stmts.append(f'    {name}({", ".join(args)});')

        self.eat('KW', 'end')
        self.eat('.')
        return stmts


def emit_c99(stmts):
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
    lines.extend(stmts)
    lines.append('    return 0;')
    lines.append('}')
    return '\n'.join(lines) + '\n'


def main():
    src = sys.stdin.read()
    tokens = tokenize(src)
    stmts = Parser(tokens).parse_program()
    sys.stdout.write(emit_c99(stmts))


if __name__ == '__main__':
    main()