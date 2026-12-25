import subprocess
import sys
import tempfile
import os

PAS2C = "pas2c_stage10.py"

def run_pas2c(code):
    return subprocess.run(
        [sys.executable, PAS2C],
        input=code,
        text=True,
        capture_output=True,
    )

# Z1: readkey() の C99 変換と GCC コンパイル
z1 = """program z1;
var c: integer;
begin
    c := readkey();
    writeln(c);
end.
"""
r1 = run_pas2c(z1)
assert r1.returncode == 0, f"Z1 pas2c failed: {r1.stderr}"
assert "readkey()" in r1.stdout, "Z1 missing readkey() call"
with tempfile.TemporaryDirectory() as td:
    c_path = os.path.join(td, "z1.c")
    bin_path = os.path.join(td, "z1")
    with open(c_path, "w", encoding="utf-8") as f:
        f.write(r1.stdout)
    cc = subprocess.run(
        ["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-o", bin_path, c_path],
        text=True,
        capture_output=True,
    )
    assert cc.returncode == 0, f"Z1 cc failed: {cc.stderr}"
    print(f"Z1 OK (cc stderr: {cc.stderr!r})")

# Z2: readkey(1) の引数個数エラー検出
z2 = """program z2;
var c: integer;
begin
    c := readkey(1);
end.
"""
r2 = run_pas2c(z2)
assert r2.returncode != 0, "Z2 should fail"
assert "Argument count mismatch" in r2.stderr, f"Z2 unexpected stderr: {r2.stderr}"
print(f"Z2 OK ({r2.stderr.strip()})")

# Z3: while 条件内および分岐での readkey() 利用
z3 = """program z3;
var c: integer;
begin
    c := -1;
    while c <> 113 do
    begin
        c := readkey();
        if c <> -1 then
            writeln(c);
    end;
end.
"""
r3 = run_pas2c(z3)
assert r3.returncode == 0, f"Z3 pas2c failed: {r3.stderr}"
with tempfile.TemporaryDirectory() as td:
    c_path = os.path.join(td, "z3.c")
    bin_path = os.path.join(td, "z3")
    with open(c_path, "w", encoding="utf-8") as f:
        f.write(r3.stdout)
    cc = subprocess.run(
        ["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-o", bin_path, c_path],
        text=True,
        capture_output=True,
    )
    assert cc.returncode == 0, f"Z3 cc failed: {cc.stderr}"
    print(f"Z3 OK (cc stderr: {cc.stderr!r})")
