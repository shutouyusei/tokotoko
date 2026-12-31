# 計画: ジタバタ、呼びかけの種類、ログイン時の起動

設計: [2026-12-30-dangle-nudge-login-design.md](../specs/2026-12-30-dangle-nudge-login-design.md)

3つのPRは `main` から別々に切り、どの順でもマージできるようにする。どれも `app/test.sh` が通ること。

## 1. `feat/open-at-login`

- `LoginItem.swift`（新規）: `addOnce(as: Settings)`。初回だけ登録し、一時的な場所（AppTranslocation）なら次に回す
- `Settings`: `awaitsLogin`。初回起動で立ち、登録できたとき、または本人が切り替えたときに下りる
- テスト: 初回だけ登録、0.1の利用者には何もしない、一時的な場所では待つ、失敗したら次にまた試す、本人の選択を上書きしない

## 2. `feat/dangle`

- `model/motion/held.py`（新規）: `dangle()`、`land()`
- `Life/Hand.swift`（新規）: つかんだ場所と持ち上げた高さ。アプリとデモ動画の両方で使う
- `Walker`: `height`、つかむと `dangle`、放すと落ちて `land`、そのあと元の用事（座る、手を振る）へ戻る
- `Picture.box`、`Figure`、`Film`: 高さの分だけ絵を上げる。影は床のまま
- テスト: どの動きからでも移る、カーソルの下からずれない、座り直す、帰り直す、着地中にまたつかめる

## 3. `feat/nudges`

- `model/motion/nudge.py`（新規）: `knock()`、`beckon()`。`frames.py` はのぞき込みと同じ大きさで撮る
- `Walker.Act`、`Mind`: 3種類から選び、同じものを続けない
- テスト: 全種類が出る、続かない、間隔は今までどおり

## 見落としやすい点

- 動きの途中でつかまれる、着地の前にまたつかまれる
- 画面の一番手前でつかまれる（持ち上げる余地がない）
- つかんだまま画面の大きさや彼女の大きさが変わる
- 設定画面で切ったあとに、次の起動でまたオンになる
