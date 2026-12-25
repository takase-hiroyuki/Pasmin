# Pasmin Development Roadmap

最小 Pascal サブセットから C99 へのトランスパイラ `Pasmin` の段階的な開発ロードマップです。

## Stage 0: 最小疎通（完了）
- [x] `pas2c_stage00.py`（Python による最小トランスパイラ）の作成
  - 成果物: `pas2c_stage00.py`
  - ログ: [tests/stage00_verification.log](tests/stage00_verification.log)
- [x] `hello_xy.pmin` → `hello_xy.c` の生成
  - 成果物: `hello_xy.pmin`, `hello_xy.c`
  - ログ: [tests/stage00_verification.log](tests/stage00_verification.log)
- [x] Windows 11（MSYS2 UCRT64 `gcc 16.2.0`）でのコンパイル・実行確認
  - 成果物: `hello_xy`
  - ログ: [tests/stage00_verification.log](tests/stage00_verification.log)
- [x] GitHub リポジトリ構築・`.gitignore` 追加
  - 成果物: GitHub リポジトリ, `.gitignore`, `README.md`

## Stage 1: 基本構文と2パス設計
- [x] 字句解析（Lexer）と構文解析（Parser）の整理
  - 成果物: `pas2c_stage01.py`, `tests/test_stage01.py`
  - ログ: [tests/stage01_verification.log](tests/stage01_verification.log)
- [x] 2パス設計（Pass 1: シンボル収集 / Pass 2: C99 コード生成）
  - 成果物: `pas2c_stage02.py`, `tests/test_stage02.py`
  - ログ: [tests/stage02_verification.log](tests/stage02_verification.log)
- [x] `var` 宣言（`integer`, `char`, `boolean` 等）と代入文
  - 成果物: `pas2c_stage02.py`, `tests/test_stage02.py`
  - ログ: [tests/stage02_verification.log](tests/stage02_verification.log)
- [x] 四則演算・比較演算・論理演算
  - 成果物: `pas2c_stage03.py`, `tests/test_stage03.py`
  - ログ: [tests/stage03_verification.log](tests/stage03_verification.log)
- [x] 制御構文（`if` / `then` / `else`, `while` / `do`, `begin` / `end`）
  - 成果物: `pas2c_stage04.py`, `tests/test_stage04.py`
  - ログ: [tests/stage04_verification.log](tests/stage04_verification.log)
- [x] 基本入出力の拡充（`write`, `writeln`, 画面座標指定など）
  - 成果物: `pas2c_stage05.py`, `tests/test_stage05.py`
  - ログ: [tests/stage05_verification.log](tests/stage05_verification.log)

## Stage 2: 手続き・関数とデータ構造
- [x] `procedure` / `function` 定義と呼び出し（引数・戻り値・ローカル変数）
  - 成果物: `pas2c_stage06.py`, `tests/test_stage06.py`
  - ログ: [tests/stage06_verification.log](tests/stage06_verification.log)
- [x] `array`（配列）および `string` の最小サポート
  - 成果物: `pas2c_stage07.py`, `tests/test_stage07.py`
  - ログ: [tests/stage07_verification.log](tests/stage07_verification.log)
- [x] `for` ループや `repeat` / `until` の追加
  - 成果物: `pas2c_stage08.py`, `tests/test_stage08.py`
  - ログ: [tests/stage08_verification.log](tests/stage08_verification.log)

## Stage 3: テスト自動化とマルチ環境対応
- [x] `Makefile` によるビルド・テスト実行の整備（`msys64` / macOS / Fedora Asahi Remix）
  - 成果物: `Makefile`
- [x] サンプル `.pmin` ファイル群と期待出力による回帰テスト
  - 成果物:
    - `pas2c_stage09.py`, `pas2c_stage10.py`
    - `tests/test_stage09.py`, `tests/test_stage10.py`
    - `hello_xy.pmin`, `hello_xy.c`, `tests/expected_hello_xy.txt`
    - `loop_demo.pmin`, `loop_demo.c`, `tests/expected_loop_demo.txt`
  - ログ:
    - [tests/stage08_verification.log](tests/stage08_verification.log)（`make regress`）
    - [tests/stage09_verification.log](tests/stage09_verification.log)
    - [tests/stage10_verification.log](tests/stage10_verification.log)

## Stage 4: セルフホスティングへの移行
- [x] `Pasmin` 自身で記述したコンパイラ（Stage 1 以降）の試作
  - [x] 4-1: 最小 Lexer（標準入力から1文字ずつ読み、`EOF` まで空白・改行スキップ）
    - 成果物: `lexer_step1.pmin`
    - ログ: [tests/stage4_4-1_verification.log](tests/stage4_4-1_verification.log)
  - [x] 4-2: コメントスキップ（`{ ... }` と `(* ... *)`、未終了エラー検出）
    - 成果物: `lexer_step2.pmin`
    - ログ: [tests/stage4_4-2_verification.log](tests/stage4_4-2_verification.log)
  - [x] 4-3: 整数リテラル（`INT`）と 1文字/2文字記号（`:=`, `<>`, `<=`, `>=`, `..` 等）のトークン化
    - 成果物: `lexer_step3.pmin`
    - ログ: [tests/stage4_4-3_verification.log](tests/stage4_4-3_verification.log)
  - [x] 4-4: 識別子（`IDENT`）と予約語（`KW`）の判定（小文字化と一覧照合）
    - 成果物: `lexer_step4.pmin`
    - ログ: [tests/stage4_4-4_verification.log](tests/stage4_4-4_verification.log)
  - [x] 4-5: 文字・文字列リテラル（`CHAR`/`STR`、`''` エスケープ、非 ASCII 検出）
    - 成果物: `lexer_step5.pmin`
    - ログ: [tests/stage4_4-5_verification.log](tests/stage4_4-5_verification.log)
  - [x] 4-6: トークン列を配列または逐次読み込みで扱う最小 Parser 骨格（`peek` / `eat`）
    - 成果物: `parser_step6.pmin`
    - ログ: [tests/stage4_4-6_verification.log](tests/stage4_4-6_verification.log)
  - [x] 4-7: `program` / `var` 宣言と代入文の構文解析・C99 出力
    - 成果物: `parser_step7.pmin`
    - ログ: [tests/stage4_4-7_verification.log](tests/stage4_4-7_verification.log)
  - [x] 4-8: 式パーサ（`expr` → `term` → `factor`）と四則・比較・論理演算の C99 出力
    - 成果物: `parser_step8.pmin`
    - ログ: [tests/stage4_4-8_verification.log](tests/stage4_4-8_verification.log)
  - [x] 4-9: 制御構文（`if`, `while`, `for`, `repeat`, `begin`/`end`）の C99 出力
    - 成果物: `parser_step9.pmin`
    - ログ: [tests/stage4_4-9_verification.log](tests/stage4_4-9_verification.log)
  - [x] 4-10: `procedure` / `function` と 2 パス化（プロトタイプ収集・C99 本体出力）
    - 成果物: `parser_step10.pmin`
    - ログ: [tests/stage4_4-10_verification.log](tests/stage4_4-10_verification.log)
- [x] `pas2c_stage10.py` によるブートストラップ検証
  - 成果物: `pas2c_stage10.py`, `lexer_step5.pmin`, `parser_step10.pmin`
  - ログ:
    - [tests/stage4_bootstrap_verification.log](tests/stage4_bootstrap_verification.log)
    - [tests/stage4_self_compile_check.log](tests/stage4_self_compile_check.log)

## Stage 5: 完全なセルフホスティング（`array` 対応と固定点検証）
- [x] `parser_step10.pmin` / `parser_step11.pmin` への `array` 型宣言サポート
  - 成果物: `parser_step11.pmin`, `parser_step12.pmin`
  - ログ: [tests/stage5_verification.log](tests/stage5_verification.log)
- [x] 配列の添字アクセス（代入・式参照）の C99 出力対応
  - 成果物: `parser_step11.pmin`, `parser_step12.pmin`
  - ログ: [tests/stage5_verification.log](tests/stage5_verification.log)
- [x] `lexer_step5.pmin` と新 Parser 自身を自己パイプラインでコンパイル・実行確認
  - 成果物: `lexer_step5.pmin`, `parser_step12.pmin`
  - ログ: [tests/stage5_verification.log](tests/stage5_verification.log)
- [x] 固定点テスト（生成された第2世代コンパイラの出力一致確認）と検証ログ記録
  - 成果物: `tests/stage5_verification.log`
  - ログ: [tests/stage5_verification.log](tests/stage5_verification.log)

## Stage 6: 言語仕様・エッジケース検証とビルド自動化
- [x] `Makefile` の現状確認と、自己パイプラインによる固定点テストのターゲット追加
  - 成果物: `Makefile`（`selfhost` ターゲット追加、固定点比較対象を第1世代・第2世代間に修正）
  - ログ: [tests/stage6_verification.log](tests/stage6_verification.log)
- [x] `parser_step12.pmin` と `pas2c_stage10.py` の仕様ギャップ調査
  - 成果物: `tests/stage6_verification.log`（調査結果追記予定）
  - [x] `const` 宣言の有無・対応方針の確認（両ファイルとも未実装。セルフホストには必須でないが、配列サイズ一元管理・誤代入防止のため次期拡張候補）
  - [x] `string` 型（宣言・代入・出力）の対応確認（`pas2c_stage10.py` は固定長 255 バイトで対応、`parser_step12.pmin` は未実装）
  - [x] 未宣言変数・重複宣言・型不一致・引数個数不一致などのエラー検出の比較（`parser_step12.pmin` は構文・配列範囲・バッファ上限のみ検出。意味解析エラーは未実装）
  - [x] 規模・境界値の実測確認（`lexer_step5.pmin`: 423 行 / 2,691 トークン、`parser_step12.pmin`: 1,306 行 / 7,730 トークン。上限 `MAX_TOK = 65536`, `MAX_STR = 65536` に対して約 88% 以上の余裕あり）
- [ ] 仕様ギャップ解消の段階的実装（優先順位順）
  - [ ] `string` 型の最小サポート（`parser_step12.pmin`）
  - [ ] 意味解析エラー検出の拡充（未宣言変数・重複宣言・引数個数不一致など）
  - [ ] 整数リテラルのみの最小 `const` 宣言の実装
- [ ] 自己パイプライン（`lexer_step5.pmin` + `parser_step12.pmin`）での回帰テスト拡充と検証ログ記録
  - 成果物: 追加テスト `.pmin` ファイル群、`lexer_step5.pmin` + `parser_step12.pmin`（予定）
  - ログ: `tests/stage6_verification.log`（予定）

## Stage 7: マルチプラットフォーム展開・ランタイム分離（将来計画）
- [ ] 生成 C99 コードの I/O 抽象化（`stdio.h` 直書きから薄いランタイム関数へ分離し、移植時の手戻りを防止）
- [ ] **Porteus Linux (x86_64)** でのビルド・`make selfhost`・回帰テスト検証
- [ ] **Raspberry Pi（3B+ / 4）** でのビルド・`make selfhost`・回帰テスト検証
- [ ] **Z80 / `mini-p6001-rpi`（64KB RAM）** 向け移植の検討・試作
  - [ ] 薄いランタイムのターゲット差し替え（VRAM `0xE000–0xE1FF`、キーポート `0x00–0x02`）
  - [ ] SDCC 等の Z80 向け C コンパイラ経由での `tape.bin`（`0xC000` ロード形式）生成、またはバックエンドの Z80 アセンブリ出力検討
