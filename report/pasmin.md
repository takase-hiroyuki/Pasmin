# 自己記述型 Pascal 風最小言語「Pasmin」トランスパイラの設計と段階的実装（中間報告）

- **プロジェクト名**: Pasmin (`pas2c` トランスパイラ)
- **報告日**: 2026年12月25日
- **対象範囲**: Stage 00 〜 Stage 07（基本構文・制御構造・基本入出力・手続き／関数・配列／文字列・非 ASCII 検出）
- **開発環境**: Windows 11 / Python 3 / MSYS2 UCRT64 (`gcc 16.2.0`, `-std=c99 -Wall -Wextra`)

---

## 要旨（Abstract）

本レポートは、標準 Pascal の最小サブセットである自己記述型言語 **Pasmin** から標準 **C99** へのトランスパイラ（`pas2c`）の設計および段階的実装（Stage 00〜Stage 07）についてまとめた中間報告である。本プロジェクトの最終目標は、Pasmin 自身で記述したコンパイラを自身でコンパイルできる「セルフホスティング（自己記述）」の成立にある。

その前段階として、Python 3（標準ライブラリのみ）を用いたブートストラップ用実装（Stage 0 系）を 8 つの小段階（`pas2c_stage00.py` 〜 `pas2c_stage07.py`）に分割して構築した。字句解析器（Lexer）、再帰下降構文解析器（Parser）、2 パス設計（Pass 1: シンボル収集 / Pass 2: C99 コード生成）を順次整備し、制御構造（`if`/`while`）、基本入出力（`write`/`writeln`）、2 階層スコープを持つ `procedure`/`function`、下限オフセット補正を備えた 1 次元配列（`array`）、固定長文字列（`string`）、およびリテラル内非 ASCII 文字の厳格なエラー検出を実装した。各段階において単体テスト・CLI 異常系テスト・`gcc` による C99 コンパイルおよび実行確認を行い、計 55 件のテスト項目すべてに合格（PASS）した。

---

## 1. 背景と目的

### 1.1 研究・開発の背景
プログラミング言語処理系（コンパイラ）の内部構造を深く理解するための有効なアプローチの一つが、**自己記述コンパイラ（Self-hosting compiler）**の構築である。しかし、最初から x86-64 や ARM64 の機械語・アセンブリを直接出力すると、ターゲットアーキテクチャ依存のレジスタ割り当てや ABI の実装に多大なコストがかかり、またマルチプラットフォーム対応が困難になる。

### 1.2 目的と基本方針
本プロジェクトでは、**標準 C99** を中間・出力言語として固定する **トランスパイラ（Source-to-Source Compiler）** 方式を採用する。各環境の成熟した C コンパイラ（`gcc` / `clang`）に機械語生成と最適化を委ねることで、処理系本体の規模を小さく保ちながら高い移植性を実現する。

対象環境および候補環境は以下の通りである。
- macOS（M2 MacBook Air）
- Fedora Asahi Remix
- Porteus Linux
- Raspberry Pi OS
- Windows 11（MSYS2 UCRT64 `gcc 16.2.0`：現在の主検証環境）

最終的には、500〜1,200 行程度の Pasmin ソースコードで `pas2c` 自身を記述し、Python 製の Stage 0 コンパイラを経由してブートストラップを成立させることを目的とする。

---

## 2. システムアーキテクチャと設計方針

### 2.1 2 パス設計（Pass 1 / Pass 2）
Pascal では通常、相互再帰や前方参照を扱うために `forward` 宣言を必要とする。しかし言語仕様と記述量を簡潔に保つため、本トランスパイラでは **2 パス設計** を採用した。

1. **字句解析（Lexer: `tokenize`）**: ソース文字列を走査し、`(種別, 値, 行番号)` のタプル列に変換する。行番号を保持することで、後段でのエラー箇所特定を容易にしている。
2. **構文解析（Parser: `Parser`）**: 再帰下降構文解析により、トークン列を抽象構文木（AST）に変換する。
3. **Pass 1（`pass1_collect_symbols`）**: AST を走査し、グローバル変数・サブルーチン（`procedure`/`function`）・ローカル変数・仮引数のシンボルテーブルを構築する。ここで重複宣言などの静的チェックを行う。
4. **Pass 2（`pass2_emit_c99`）**: AST とシンボルテーブルを用いて型推論・未定義参照チェック・引数個数チェックを行いながら、標準 C99 コードを出力する。

### 2.2 初期方針（README）からの段階的拡張
プロジェクト開始時の `README.md` では、`string` 型を持たず `putstr('...')` と `integer` 配列で最小構成を組む方針としていた。しかし開発を進める中で、より自然な Pascal コードの記述と教育・実用上の分かりやすさを重視し、Stage 05 以降で以下の拡張を行った。

- `write` / `writeln` の追加（複数引数および型に応じた出力関数の自動選択）
- `procedure` / `function` 定義と呼び出しの 2 階層スコープ対応
- 1 次元 `array`（`integer` / `char` / `boolean`）および固定長 `string`（255 バイト）の最小サポート
- 非 ASCII 文字（全角文字など）のリテラル混入に対する明示的なエラー検出

---

## 3. 段階的実装の経過（Stage 00 〜 Stage 07）

本プロジェクトでは、一度に全機能を実装するのではなく、動作と検証を積み重ねるため `pas2c_stage00.py` から `pas2c_stage07.py` までを段階的に作成した。各段階の実装内容と設計上の要点を述べる。

### 3.1 Stage 00: 最小疎通（`pas2c_stage00.py`）
最小サンプル `hello_xy.pmin` を入力として C99 コード `hello_xy.c` を生成し、Windows 11（MSYS2 UCRT64 `gcc`）でコンパイル・実行する最小パイプラインを確立した。画面座標移動は ANSI エスケープシーケンスを用いた以下の関数として出力した。

```c
static void gotoxy(int x, int y) {
    printf("\x1b[%d;%dH", y + 1, x + 1);
}
```

これにより、`gotoxy(10, 3);`、`putchar(65);`（文字 `'A'`）、`gotoxy(0, 5);` の変換と動作が確認された。

### 3.2 Stage 01: 字句解析器（`pas2c_stage01.py`）
ソースコードからトークン列を生成する `tokenize()` を実装した。主な機能は以下の通りである。

- **コメントスキップ**: `{ ... }` 形式および複数行の `(* ... *)` 形式のコメントを読み飛ばしつつ、内部の改行文字に応じて行番号カウンタを加算する。未閉鎖コメントは行番号付きで `ValueError` を送出する。
- **キーワード・識別子判定**: 英字または `_` で始まる単語を読み取り、小文字化したうえで予約語表 `KEYWORDS`（Stage 01 時点で 19 語）と照合する。
- **文字・文字列リテラル**: シングルクォート `''` のエスケープを処理し、内容が 1 文字であれば文字コード（`CHAR`）、それ以外であれば文字列（`STR`）としてトークン化する。
- **演算子・記号**: `:=`, `<>`, `<=`, `>=` の 2 文字演算子を優先的に認識し、その他を 1 文字記号として扱う。

### 3.3 Stage 02: 変数宣言・代入・2 パス骨格（`pas2c_stage02.py`）
`Parser`、`pass1_collect_symbols`、`pass2_emit_c99` の 3 要素を統合した。

- `var` 宣言部で `integer`（`int`）、`char`（`char`）、`boolean`（`bool`）のカンマ区切り複数宣言に対応した。
- 代入文（`:=`）および組み込み手続き（`gotoxy`, `putchar`, `putstr`）の変換を実装した。
- 重複変数宣言、未宣言変数への代入・参照、未知の型指定をそれぞれ例外で検出できるようにした。

### 3.4 Stage 03: 式の構文解析と C99 変換（`pas2c_stage03.py`）
演算子の優先順位を正しく扱うため、再帰下降パーサの式解析部を以下の 3 階層（＋関係演算）で実装した。

$$\text{expr} \rightarrow \text{simple\_expr} \rightarrow \text{term} \rightarrow \text{factor}$$

- `term`: `*`, `div`（C99 の `/`）, `mod`（`%`）, `and`（`&&`）
- `simple_expr`: `+`, `-`, `or`（`||`）
- `expr`: `=`, `<>`, `<`, `<=`, `>`, `>=`（C99 の `==`, `!=`, `<`, `<=`, `>`, `>=`）
- `factor`: 整数・文字・真偽値・文字列リテラル、変数、括弧式 `( ... )`、単項演算子 `+`, `-`, `not`（`!`）

関数呼び出しの引数にも任意の式を指定可能とし、式中の未宣言変数参照や括弧の閉じ忘れを検出するエラー処理を整備した。

### 3.5 Stage 04: 制御構造（`pas2c_stage04.py`）
構造化プログラミングに不可欠な以下の制御構文を追加した。

- 複合文（`begin ... end`）→ `{ ... }`
- 条件分岐（`if ... then ... else ...`、および `else if` 連結）
- 反復処理（`while ... do ...`）

構文エラーとして、`if` 後の `then` 欠落、`while` 後の `do` 欠落、対応する `if`/`while` を伴わない `then`/`do`/`else` の単独出現を検出し、CLI 実行時に終了コード `1` で異常終了することを確認した。

### 3.6 Stage 05: 基本入出力の拡充（`pas2c_stage05.py`）
Pascal の標準的な出力手続きである `write` および `writeln` を実装した。引数の型を `infer_expr_type()` で推論し、以下のように C99 の出力文へ変換する。

| 引数の型（Pasmin） | 生成される C99 コード |
|---|---|
| `string`（リテラル・変数） | `fputs(val, stdout);` |
| `integer` | `printf("%d", val);` |
| `char` | `putchar(val);` |
| `boolean` | `fputs((val) ? "TRUE" : "FALSE", stdout);` |

`writeln` の場合は全引数を出力した後に `putchar('\n');` を付与する。また引数なし・括弧なしの `writeln;` および `writeln();` の双方に対応し、逆に引数なしの `write();` はエラーとして検出する。

### 3.7 Stage 06: 手続き・関数と 2 階層スコープ（`pas2c_stage06.py`）
プログラムをモジュール化するための `procedure` および `function` 定義と呼び出しを実装した。

- **スコープ管理**: グローバル変数と、各サブルーチン内の仮引数・ローカル変数の **2 階層スコープ** を Pass 1 のシンボルテーブルで管理する。変数参照時はローカルスコープを優先し、存在しなければグローバルスコープを参照する。
- **関数の戻り値処理**: Pascal では関数名自身への代入（例：`add1 := y;`）が戻り値の設定を意味する。これを C99 へ自然に変換するため、関数本体の先頭に `static <ret_type> _ret;` を自動宣言し、関数名への代入を `_ret = y;` へ変換し、関数末尾で `return _ret;` を出力する方式を採用した。
- **静的チェック**: 同名サブルーチンの重複定義、仮引数とローカル変数の同名重複、未定義サブルーチン呼び出し、引数個数の不一致をすべて `ValueError` で検出する。

### 3.8 Stage 07: 1 次元配列・固定長文字列・非 ASCII 検出（`pas2c_stage07.py`）
データ構造の最小サポートとして、1 次元固定長配列（`array`）と固定長文字列（`string`）を追加した。

- **1 次元配列とオフセット補正**: `array[low..high] of (integer | char | boolean)` の宣言を、要素数 $high - low + 1$ の C99 配列として出力する。下限 `low` が `0` 以外であっても正しくアクセスできるよう、添字式 `idx` を `(idx - low)` へオフセット補正する。
  - 例：`c: array[1..5] of char;` → `static char c[5];`、`c[i] := 'A';` → `c[(i - 1)] = 65;`
- **固定長文字列（`string`）**: C99 には専用の文字列型が存在しないため、`STRING_MAX_LEN = 255` として `char s[256];`（終端 `\0` 分を含む）へ変換する。配列同士の直接代入は C99 で許されないため、代入文 `s := 'hello';` は `<stdio.h>` 標準の `snprintf(s, sizeof(s), "%s", "hello");` へ変換する。
- **非 ASCII 文字（全角文字など）の混入防止**: 現在の `char` 表現およびバイト長管理は ASCII（1 バイト文字）を前提としている。そのため、コメント内（日本語の解説記述を許容）を除く文字・文字列リテラル内に `ord(ch) > 127` の文字が混入した場合、`tokenize()` 段階で即座に `ValueError` を送出して弾く安全策を組み込んだ。

---

## 4. 検証方法と結果

各 Stage の検証では、Python による単体テスト（AST・生成 C99 コードのアサーションおよび異常系例外の捕捉）、PowerShell からの標準入力パイプによる CLI 異常系テスト（`LASTEXITCODE` 確認）、および Stage 00 / Stage 07 における `gcc` コンパイル・実行確認を実施した。

### 4.1 検証結果サマリ（Stage 00 〜 Stage 07）

| Stage | ファイル | 主な検証対象 | テスト項目数 | 結果 |
|---|---|---|---|---|
| 00 | `pas2c_stage00.py` | `hello_xy.pmin` → C99 変換・疎通 | 1（疎通） | **PASS** |
| 01 | `pas2c_stage01.py` | `tokenize()`（コメント・リテラル・演算子） | 8（S1〜S8） | **8/8 PASS** |
| 02 | `pas2c_stage02.py` | `var` 宣言・代入・2 パス骨格 | 7（T1〜T7） | **7/7 PASS** |
| 03 | `pas2c_stage03.py` | 式パーサ（四則・比較・論理・優先順位） | 7（U1〜U7） | **7/7 PASS** |
| 04 | `pas2c_stage04.py` | 制御構造（`if`/`else`/`while`/`begin`/`end`） | 10（V1〜V10） | **10/10 PASS** |
| 05 | `pas2c_stage05.py` | 基本入出力（`write`/`writeln`） | 6（V1〜V6） | **6/6 PASS** |
| 06 | `pas2c_stage06.py` | `procedure`/`function`・2 階層スコープ | 8（W1〜W8） | **8/8 PASS** |
| 07 | `pas2c_stage07.py` | 1 次元 `array`・固定長 `string`・非 ASCII 検出 | 9（X1〜X9） | **9/9 PASS** |
| **合計** | — | — | **56（疎通1 + 単体55）** | **全件 PASS** |

### 4.2 Stage 07 における `gcc` コンパイル・実行検証
配列・文字列を含む以下のテストプログラムを `pas2c_stage07.py` で変換し、`gcc -std=c99 -Wall -Wextra` でコンパイル・実行した。

```pascal
program arr_str_demo;
var
  a: array[0..9] of integer;
  c: array[1..5] of char;
  s: string;
  i: integer;
begin
  i := 2;
  a[i] := 42;
  c[i] := 'A';
  writeln(a[i]);
  s := 'hello';
  writeln(s);
end.
```

- **コンパイル結果**: `GCC LASTEXITCODE: 0`（エラーなし）。ただし、未使用関数に関する警告 `'gotoxy' defined but not used [-Wunused-function]` が 1 件発生した。
- **実行結果**: `RUN LASTEXITCODE: 0`。標準出力へ `42` および `hello` が改行区切りで正しく出力された。

### 4.3 検証中に遭遇した技術的課題と対処
Windows PowerShell 環境での検証において、エンコーディングに起因する 2 つの課題を確認した。

1. **パイプ経由での非 ASCII 文字の変質**: `pas2c_stage07.py` の X8/X9 テストを PowerShell のヒア文字列から標準入力へパイプした際、全角文字が正しく渡らず別の型エラーが発生した。テストスクリプト内で Unicode エスケープ（`\u3042\u3044`, `\u6f22`）を用いるか、UTF-8（BOM なし）ファイルから直接実行することで解決した。
2. **リダイレクト演算子 `>` の出力エンコーディング**: `python ... > stage07_demo.c` とした際に UTF-16 LE（BOM 付き）で出力され、`gcc` が `\377\376` や null バイトで大量のエラーを出した。`Set-Content -Encoding Ascii` を用いて ASCII 出力に固定することで正常にコンパイルできた。

---

## 5. 考察と今後の課題

### 5.1 現状の評価
Stage 00 から Stage 07 までの開発により、Pascal の基本的な構造化プログラミング、サブルーチンによる手続き分割、1 次元配列および固定長文字列の扱いが一通り動作する段階に到達した。全段階で単体テスト・異常系テスト・検証ログを整備し、変更履歴を GitHub リポジトリ上で追跡できている点も、保守性の観点から有効である。

### 5.2 残課題と改善点
1. **未使用関数の警告解消**: 生成された C99 コードにおいて `gotoxy` を使用しない場合にも定義が出力されるため、`-Wall -Wextra` 下で `[-Wunused-function]` 警告が出る。呼び出し有無を判定して出力を制御するか、`__attribute__((unused))` 等ではない標準 C99 の範囲での抑止策を検討する必要がある。
2. **テスト ID の体系化**: Stage 04 と Stage 05 の検証ログにおいて、いずれも `V1`〜 というラベルが重複して付与されている。今後の自動回帰テスト化に向けて、Stage 番号を含めた一意な ID（例：`S04-V1`, `S05-W1`）への整理が望ましい。
3. **言語仕様の不足要素**: 配列や `string` の引数渡し・戻り値、文字列の連結や長さ取得、多次元配列などは未対応である。自己記述コンパイラの記述に必要な最小限の要素から優先して追加する必要がある。

---

## 6. 今後の計画（ROADMAP との対応）

`ROADMAP.md` に基づき、今後は以下を順次実施する。

- **Stage 2 の完了**: `for` ループおよび `repeat` / `until` 文の追加
- **Stage 3（テスト自動化とマルチ環境対応）**: `Makefile` によるビルド・テスト実行の整備（MSYS2 / macOS / Fedora Asahi Remix）と、サンプル `.pmin` ファイル群を用いた回帰テストの自動化
- **Stage 4（セルフホスティングへの移行）**: Pasmin 自身で記述した `pas2c` の試作と、Stage 0（Python 実装）を用いたブートストラップ検証

---

## 参考文献・資料

1. Pasmin リポジトリ `README.md`, `ROADMAP.md`
2. Stage 00〜Stage 07 検証ログ（`stage00_verification.log` 〜 `stage07_verification.log`）
3. ISO/IEC 9899:1999 (C99) 規格（`snprintf`, `fputs`, `stdbool.h`）
4. ISO/IEC 7185:1990, *Information technology — Programming languages — Pascal*（標準 Pascal の国際規格）
5. Kathleen Jensen, Niklaus Wirth, *Pascal User Manual and Report*, Springer, 1974（第4版, 1991）
6. Niklaus Wirth, *Compiler Construction*, Addison-Wesley, 1996
7. Alfred V. Aho, Monica S. Lam, Ravi Sethi, Jeffrey D. Ullman, *Compilers: Principles, Techniques, and Tools*（第2版）, Addison-Wesley, 2006
8. Ken Thompson, "Reflections on Trusting Trust", *Communications of the ACM*, Vol. 27, No. 8, 1984
