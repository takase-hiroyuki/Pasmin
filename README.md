# Pasmin

自己記述型言語（Pascal風最小サブセット）の作成プロジェクトです。

## 1. 現在の状態

標準Pascal風の最小言語 **Pasmin** で、自分自身をコンパイルできる自己記述コンパイラ（`lexer_step5.pmin` / `parser_step12.pmin`）を **C99出力経由** で実装しています。**Stage 5（完全なセルフホスティング・固定点テスト）を完了**し、現在は **Stage 6（`Makefile` による固定点テスト自動化と仕様ギャップ解消）** を進めています。

## 2. 対象環境と方針

出力を標準C99に固定し、各環境のCコンパイラ（`clang` / `gcc`）で実行ファイル化します。将来の移植時の手戻りを防ぐため、薄いランタイム関数による I/O 抽象化も計画しています（Stage 7）。

- Fedora Asahi Remix
- macOS（M2 MacBook Air）
- Windows 11（MSYS2 UCRT64）
- Porteus Linux（x86_64、Stage 7 で検証予定）
- Raspberry Pi OS（3B+ / 4、Stage 7 で検証予定）
- Z80 / `mini-p6001-rpi`（64KB RAM、Stage 7 で移植検討・試作予定）

## 3. 言語と入出力の最小仕様

- **型**: `integer`、`char`、`boolean`、固定長 `string`（`pas2c_stage10.py` のみ対応、`parser_step12.pmin` は未実装）、1次元 `array`（下限・上限指定）。
- **`const` 宣言**: 両コンパイラとも未実装（次期拡張候補として整数リテラルのみの最小 `const` を検討）。
- **文字・文字列リテラル**:
  - 1文字リテラル（`'A'`）は ASCII コードの `integer` 定数として扱う（ソースコード内の文字・文字列リテラルへの非 ASCII 文字の混入はコンパイルエラー。Stage 07 で実装済み）。
  - 文字列リテラルの出力は `putstr('...')` / `write` / `writeln` で行う。
- **入出力プリミティブ**: `write`、`writeln`、`putstr`、`gotoxy(x, y)`（ANSIエスケープシーケンス）、`putchar(ch)`、`getchar()`、`readkey()`（POSIX `termios` を用いた非ブロッキング入力。Stage 10 で実装済み）。
- **式パーサ**: `expr` → `simple_expr` → `term` → `factor` の4階層で構成する。
- **コンパイラ構造**: `forward` 宣言を省いて相互再帰を扱うため、**2パス**（1パス目：プロトタイプ収集、2パス目：グローバル変数宣言・サブルーチン本体・`main` 本体のC99出力）で設計している。

## 4. 検証済みの構成とログ

- **ブートストラップ用（Python 3）**: `pas2c_stage00.py` 〜 `pas2c_stage10.py`
- **自己記述コンパイラ（Pasmin）**:
  - 字句解析器: `lexer_step5.pmin`（423 行 / 2,691 トークン）
  - 構文解析器・C99コード生成器: `parser_step12.pmin`（1,306 行 / 7,730 トークン、`MAX_TOK = 65536`, `MAX_STR = 65536`）
- **エラー検出の現状**:
  - `parser_step12.pmin` は構文エラー、`Array low > high`、`Unsupported type`、固定長バッファ上限（`Token array overflow` / `String pool overflow`）を検出。
  - 重複宣言・未宣言/未定義・引数個数不一致などの意味解析エラーは、`pas2c_stage10.py` のみ実装済み（Stage 6 で段階的に対応予定）。
- **固定点テスト結果**: 第1世代（`/tmp/parser_step12`）と第2世代（`/tmp/parser_step12_gen`）の出力が、`parser_step12.pmin` 自身および `lexer_step5.pmin` のいずれについても完全一致（`diff_exit=0`）。`Makefile` の `make selfhost` で自動検証可能。
- **検証ログ**: `tests/` 配下に各段階のログを記録（最新は `tests/stage6_verification.log`）。

## 5. 到達点

1. 最小サンプル（`hello_xy.pmin`、`loop_demo.pmin`）の C99 変換・ビルド確認（完了）。
2. Python 3 によるブートストラップコンパイラ（`pas2c_stage00.py` 〜 `pas2c_stage10.py`）の実装（完了）。
3. Pasmin 自身（`lexer_step5.pmin` / `parser_step12.pmin`）による自己コンパイルと固定点テスト（完了）。
4. Stage 6 の `make selfhost` 自動化・仕様ギャップ調査および規模計測（完了）。

## Roadmap

開発の段階的な計画は [ROADMAP.md](ROADMAP.md) にまとめています。
