import subprocess
import sys

def run_pas2c(src):
    return subprocess.run(
        [sys.executable, 'pas2c_stage09.py'],
        input=src,
        text=True,
        capture_output=True,
    )

# Z1: getchar() basic assignment
r1 = run_pas2c('program p; var c: integer; begin c := getchar(); writeln(c); end.')
assert r1.returncode == 0, r1.stderr
assert 'c = getchar();' in r1.stdout, r1.stdout
print('Z1 PASS: getchar() code generation (c = getchar();)')

# Z2: getchar() with argument rejected
r2 = run_pas2c('program p; var c: integer; begin c := getchar(1); end.')
assert r2.returncode != 0, 'Expected failure for getchar(1)'
assert "Argument count mismatch for 'getchar': expected 0, got 1" in r2.stderr, r2.stderr
print("Z2 PASS (Line 1: Argument count mismatch for 'getchar': expected 0, got 1)")

# Z3: getchar() in condition / while loop
r3 = run_pas2c('program p; var c: integer; begin c := getchar(); while c <> -1 do begin putchar(c); c := getchar(); end; end.')
assert r3.returncode == 0, r3.stderr
assert 'while ((c != -1))' in r3.stdout, r3.stdout
print('Z3 PASS: getchar() in while c <> -1 loop')

print('3/3 PASS')
