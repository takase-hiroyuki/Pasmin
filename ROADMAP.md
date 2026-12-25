# Pasmin Development Roadmap

最小 Pascal サブセットから C99 へのトランスパイラ `Pasmin` の段階的な開発ロードマップです。

## Stage 0: 最小疎通（完了）
- [x] `pas2c_stage0.py`（Python による最小トランスパイラ）の作成
- [x] `hello_xy.pmin` → `hello_xy.c` の生成
- [x] Windows 11（MSYS2 UCRT64 `gcc 16.2.0`）でのコンパイル・実行確認
- [x] GitHub リポジトリ構築・`.gitignore` 追加

## Stage 1: 基本構文と2パス設計
- [x] 字句解析（Lexer）と構文解析（Parser）の整理
- [x] 2パス設計（Pass 1: シンボル収集 / Pass 2: C99 コード生成）
- [x] `var` 宣言（`integer`, `char`, `boolean` 等）と代入文
- [x] 四則演算・比較演算・論理演算
- [x] 制御構文（`if` / `then` / `else`, `while` / `do`, `begin` / `end`）
- [x] 基本入出力の拡充（`write`, `writeln`, 画面座標指定など）

## Stage 2: 手続き・関数とデータ構造
- [x] `procedure` / `function` 定義と呼び出し（引数・戻り値・ローカル変数）
- [x] `array`（配列）および `string` の最小サポート
- [x] `for` ループや `repeat` / `until` の追加

## Stage 3: テスト自動化とマルチ環境対応
- [x] `Makefile` によるビルド・テスト実行の整備（`msys64` / macOS / Fedora Asahi Remix）
- [x] サンプル `.pmin` ファイル群と期待出力による回帰テスト

## Stage 4: セルフホスティングへの移行
- [x] `Pasmin` 自身で記述したコンパイラ（Stage 1 以降）の試作
  - [x] 4-1: 最小 Lexer（標準入力から1文字ずつ読み、`EOF` まで空白・改行スキップ）
  - [x] 4-2: コメントスキップ（`{ ... }` と `(* ... *)`、未終了エラー検出）
  - [x] 4-3: 整数リテラル（`INT`）と 1文字/2文字記号（`:=`, `<>`, `<=`, `>=`, `..` 等）のトークン化
  - [x] 4-4: 識別子（`IDENT`）と予約語（`KW`）の判定（小文字化と一覧照合）
  - [x] 4-5: 文字・文字列リテラル（`CHAR`/`STR`、`''` エスケープ、非 ASCII 検出）
  - [x] 4-6: トークン列を配列または逐次読み込みで扱う最小 Parser 骨格（`peek` / `eat`）
  - [x] 4-7: `program` / `var` 宣言と代入文の構文解析・C99 出力
  - [x] 4-8: 式パーサ（`expr` → `term` → `factor`）と四則・比較・論理演算の C99 出力
  - [x] 4-9: 制御構文（`if`, `while`, `for`, `repeat`, `begin`/`end`）の C99 出力
  - [x] 4-10: `procedure` / `function` と 2 パス化（プロトタイプ収集・C99 本体出力）
- [x] `pas2c_stage0.py` によるブートストラップ検証

## Stage 5: 完全なセルフホスティング（`array` 対応と固定点検証）
- [ ] `parser_step10.pmin`（または `parser_step11.pmin`）への `array` 型宣言サポート
- [ ] 配列の添字アクセス（代入・式参照）の C99 出力対応
- [ ] `lexer_step5.pmin` と新 Parser 自身を自己パイプラインでコンパイル・実行確認
- [ ] 固定点テスト（生成された第2世代コンパイラの出力一致確認）と検証ログ記録
