import sys


def tokenize(src):
    tokens = []
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        if ch.isspace():
            i += 1
        elif ch.isalpha() or ch == '_':
            j = i
            while j < n and (src[j].isalnum() or src[j] == '_'):
                j += 1
            tokens.append(('IDENT', src[i:j]))
            i = j
        elif ch.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            tokens.append(('INT', int(src[i:j])))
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
                    chars.append(src[j])
                    j += 1
            s = ''.join(chars)
            if len(s) == 1:
                tokens.append(('INT', ord(s)))
            else:
                tokens.append(('STR', s))
            i = j
        else:
            tokens.append((ch, ch))
            i += 1
    tokens.append(('EOF', None))
    return tokens


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def eat(self, kind=None):
        tok = self.tokens[self.pos]
        if kind is not None and tok[0] != kind and tok[1] != kind:
            raise ValueError(f"Expected {kind}, got {tok}")
        self.pos += 1
        return tok

    def parse_program(self):
        # Pass 1 / 2 の骨組み: まずは最小の program ... begin ... end. を変換
        self.eat('IDENT')  # program
        self.eat('IDENT')  # program name
        if self.peek()[0] == '(':
            self.eat('(')
            while self.peek()[0] != ')':
                self.eat()
            self.eat(')')
        self.eat(';')

        tok = self.eat('IDENT')
        if tok[1] != 'begin':
            raise ValueError(f"Expected begin, got {tok}")

        stmts = []
        while self.peek() != ('IDENT', 'end'):
            name = self.eat('IDENT')[1]
            self.eat('(')
            args = []
            if self.peek()[0] != ')':
                while True:
                    t = self.eat()
                    if t[0] == 'INT':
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

        self.eat('IDENT')  # end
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