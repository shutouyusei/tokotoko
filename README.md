# Tokotoko

休憩の時間になると、画面の奥から女の子が歩いてきて、椅子から立つきっかけをくれるMacアプリ。開発中。

![ミント](docs/design/mint-model.webp)

## 作り方

macOS 14以降のAppleシリコンMac、Command Line Tools、Blender 5.2、`rsvg-convert` が必要。Xcodeは不要。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup \
    --python model/frames.py -- build/frames   # 絵を描き出す（971枚。時間がかかる）
app/make.sh                                    # build/Tokotoko.app を作る
open build/Tokotoko.app
```

## 中身

| 場所 | 内容 |
|---|---|
| [app/](app/README.md) | アプリ（Swift） |
| [model/](model/README.md) | キャラの3Dモデルと動き（Python、Blender） |
| [docs/requirements.md](docs/requirements.md) | 要件 |
| [docs/tasks.md](docs/tasks.md) | タスク |
| [docs/memory.md](docs/memory.md) | 引き継ぎメモ |
