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
- [ ] 制御構文（`if` / `then` / `else`, `while` / `do`, `begin` / `end`）
- [ ] 基本入出力の拡充（`write`, `writeln`, 画面座標指定など）

## Stage 2: 手続き・関数とデータ構造
- [ ] `procedure` / `function` 定義と呼び出し（引数・戻り値・ローカル変数）
- [ ] `array`（配列）および `string` の最小サポート
- [ ] `for` ループや `repeat` / `until` の追加

## Stage 3: テスト自動化とマルチ環境対応
- [ ] `Makefile` によるビルド・テスト実行の整備（`msys64` / macOS / Fedora Asahi Remix）
- [ ] サンプル `.pmin` ファイル群と期待出力による回帰テスト

## Stage 4: セルフホスティングへの移行
- [ ] `Pasmin` 自身で記述したコンパイラ（Stage 1 以降）の試作
- [ ] `pas2c_stage0.py` によるブートストラップ検証
