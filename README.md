# キリン方式 3D キット(kirin-blender-kit)

**Claude に頼んで、Blender で「張りぼてじゃない」建物と車を作るための道具と手順です。**

このキットは、スクロールすると街から空へ旅する3Dサイト
[wataru-journey-3d.pages.dev](https://wataru-journey-3d.pages.dev/) を作った時の、3Dモデルの作り方をまとめたものです。
建物16種と車8台を、Python のコマンド1つで作り直せます。

![キリン方式の流れ](docs/images/01_overview.png)

### 最初にやる事は2つ

| 順番 | やる事 | かかる時間 |
|---|---|---|
| ① まず動かす | このキットの `run.py` で、建物と車24個を自分のパソコンで作ってみる([4章](#4-a-画面なしで自動このキットの本編)) | 準備10分+待ち1〜2分 |
| ② 自分用に足す | 下絵や言葉で Claude に頼み、新しい建物や車を足す([6章](#6-claude-への頼み方コピーして使える文)) | 1個 数分〜 |

### 言葉の意味

| 言葉 | 意味 |
|---|---|
| 設計図(.py) | Blender に「ここに箱、ここに穴」と順に指示する Python のファイル。Claude が書く |
| 画面なし | Blender のウィンドウを開かずに、裏で自動で動かすこと |
| glb | 3Dモデルを1つにまとめたファイルの形式。Web サイトやほかの3Dソフトで開ける |
| Draco | glb を軽くする圧縮。17.3MB → 1.5MB になった |
| three.js | ブラウザで3Dを表示する道具 |
| MCP | AI がほかのアプリを操作するための共通のつなぎ口 |

---

## 目次

1. [できあがる物](#1-できあがる物)
2. [なぜ「形だけ」で作るのか](#2-なぜ形だけで作るのか)
3. [Claude と Blender をつなぐ2つのやり方](#3-claude-と-blender-をつなぐ2つのやり方)
4. [A. 画面なしで自動(このキットの本編)](#4-a-画面なしで自動このキットの本編)
5. [B. MCP 連携(画面を見ながら)](#5-b-mcp-連携画面を見ながら)
6. [Claude への頼み方(コピーして使える文)](#6-claude-への頼み方コピーして使える文)
7. [Web サイトで使う](#7-web-サイトで使う)
8. [つまずいた所と対策](#8-つまずいた所と対策)

---

## 1. できあがる物

`python run.py` を1回走らせると、次の24個が1つのファイル `output/kirin.glb`(約1.5MB)にまとまって出てきます。

| 種類 | 数 | 名前 |
|---|---|---|
| 街の建物 | 8 | mansionK・towerK・brickK・modernK・cafeK・bakeryK・townhouseK・roundK |
| 道ぞいの建物 | 8 | houseK・apartK・terraK・glassK・clockK・hotelK・floristK・coralK |
| 車 | 8 | carK(タクシー)・car2K〜car8K(セダン・ハッチバック・ミニバン・丸い車・ワゴンバス・SUV・2人乗り) |

| | |
|---|---|
| ![車](docs/images/gallery_cars.jpg) | ![お店の並び](docs/images/gallery_shops.jpg) |
| ![道ぞいの建物](docs/images/gallery_road.jpg) | ![高い建物](docs/images/gallery_tower.jpg) |

実際のサイトでは、こう使っています。

| 夕方の道 | 青空の街 |
|---|---|
| ![サイトの道](docs/images/site_road.jpg) | ![サイトの街](docs/images/site_city.jpg) |

---

## 2. なぜ「形だけ」で作るのか

建物の壁に、窓やベランダを描いた絵を貼ると早く作れます。
でも近くで見ると「板に描いた絵」に見えて、張りぼて感が出ます。

キリン方式では **絵や写真を一切貼りません**。窓枠・手すりの柱・タイヤまで全部を Blender の形で作り、部品ごとに1色で塗ります。
影は本物の光が作るので、どの角度から見ても立体に見えます。

![張りぼてとキリン方式の比べ](docs/images/02_before_after.png)

> 名前の由来: 最初にこのやり方で作ったのが、キリンのいる広場の3D模型だったからです。

1つの部品は、いくつもの小さな形でできています。

![部品の分解](docs/images/03_anatomy.png)

---

## 3. Claude と Blender をつなぐ2つのやり方

![2つのやり方](docs/images/04_two_ways.png)

| | A. 画面なしで自動 | B. MCP 連携 |
|---|---|---|
| どう動く | Claude が設計図(.py)を書き、Blender を画面なしで動かす | 開いている Blender に Claude が直接つながる |
| 向いている事 | 同じ物をたくさん・何度でも作る | 1個を見ながら試す |
| 作り直し | 設計図があるので一瞬 | 会話をやり直す必要がある |
| このキット | ここに入っている | 入口として紹介 |

---

## 4. A. 画面なしで自動(このキットの本編)

### 先に結果を見る

動かすと、`output/sheet.jpg` にこの写真が出てきます(作者のパソコンで作った物)。

<img src="docs/images/result_sheet.jpg" width="600" alt="できあがりの写真14枚">

### 用意する物

- [Blender](https://www.blender.org/download/) 4.2 以降(作者は 5.1.2 で動作を確かめました)。インストールはふつうに「次へ」で進めてよい
- [Python](https://www.python.org/downloads/) 3.9 以降(写真を並べた1枚 `sheet.jpg` も作るなら `pip install pillow`)
- Claude Code(②で設計図を書き足す時。①で作るだけなら不要)

### 動かし方(Windows の例)

1. このページの緑の **Code** ボタン → **Download ZIP** で落とし、好きな場所に展開する(git を使える人は `git clone` でもよい)
2. 展開したフォルダ `kirin-blender-kit` を開き、何もない所で右クリック → **ターミナルで開く**
3. 次の1行を貼って Enter を押す(動かない時は `python` を `py` に変える)

```powershell
python run.py
```

4. 1〜2分待つ。画面に `STEP build` → `STEP export` → `RENDER ...` → `exit 0` と出たら成功
5. `output` フォルダの `sheet.jpg` を開いて写真を確かめる。`kirin.blend` をダブルクリックすると、Blender で中を見られる

Mac は「ターミナル」で、フォルダに移動してから `python3 run.py` を打ちます。

**うまくいかない時**

- `Blender が見つかりません` と出た → Blender の場所を教えてから、もう一度打つ(場所は自分のパソコンに合わせて書き換える)

```powershell
$env:BLENDER = "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
```

Mac なら次の1行です。

```bash
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
```

- `exit 0` 以外の数字が出た → `output/log_build.txt` に詳しい記録がある。この中身を Claude に貼って「直して」と頼むのが早い

成功すると、`output/` に次の物ができます。

| ファイル | 中身 |
|---|---|
| `kirin.glb` | 24個の3Dモデル(Draco 圧縮。圧縮しない時は `python run.py --no-draco`) |
| `kirin.blend` | Blender で開いて中を見られるファイル |
| `view_*.png` / `sheet.jpg` | 自動で撮った確認用の写真14枚と、それを並べた1枚 |

### ファイルの中身

```
kirin-blender-kit/
├─ run.py                 Blender を画面なしで動かす入口
└─ kirin/
   ├─ kirin_core.py       土台の道具(面・壁・窓の穴 opening・箱)
   ├─ build_kirin.py      色 paint・手すり railing・マンション・車8台・書き出し・写真
   ├─ build_kirin_city.py 街の建物7種
   └─ build_kirin_road.py 道ぞいの建物8種
```

### 形を変える(例: 車)

車は `kirin/build_kirin.py` の `CAR_SPECS` の数字だけで作り分けています。

```python
"car3K": dict(L=3.9, W=2.1, body=(0.94, 0.47, 0.42), belt=(1.0, 1.15), roof=1.86,
              f0=0.75, f1=0.0, r0=-1.85, r1=-1.6, WZ=1.25),  # ハッチバック(さんご色)
```

| 数字 | 意味 |
|---|---|
| `L` / `W` | 車の長さ / 幅(メートル) |
| `body` | 車体の色(赤・緑・青を 0〜1 で) |
| `roof` | 屋根の高さ |
| `f0` `f1` / `r0` `r1` | 前の窓 / 後ろの窓の下と上の位置 |
| `WZ` / `WR` | タイヤの前後の位置 / 半径 |
| `panes` | 横の窓の数 |

数字を変えたら、もう一度 `python run.py` を走らせて写真で確かめます。
自分で数字を触らなくても、Claude Code に「car3K を赤いスポーツカーにして」と頼めば書き換えてくれます。

### 決まり事(設計図を自分で書き足す人向け。Claude に頼むなら読まなくてよい)

- 部品の原点は「足もとのまん中」、正面は three.js の +Z
- three.js の (x, y, z) は Blender の (x, -z, y)。`kirin_core.T3()` が直す
- 色は `paint(名前, (赤, 緑, 青))` で1色だけ。模様や絵は使わない
- 名前は「元の名前 + K」(`houseK` など)。サイト側はこの名前で取り出す

---

## 5. B. MCP 連携(画面を見ながら)

MCP は「AI がほかのアプリを操作するための共通のつなぎ口」です。
Blender とつなぐと、Claude に話しかけるだけで、目の前の Blender に形が現れます。

![MCP の始め方](docs/images/05_mcp_setup.png)

### つなぎ方(Anthropic 公式の Blender コネクタ)

必要な物: Claude Desktop(無料プランでも可)・Blender 4.2 以降。2つは同じパソコンで動かします(ブラウザ版の Claude ではつなげません)。

1. [Claude Desktop](https://claude.ai/download) を入れ、コネクタの一覧で「Blender」を探して追加する
2. Blender 4.2 以降を開き、[Blender の MCP Server のページ](https://www.blender.org/lab/mcp-server/)から、アドオン **BlenderMCP** を入れる
3. Blender の **Edit → Preferences → Add-ons** で BlenderMCP を有効にし、**Start MCP server** を押す(Blender を開くたびに押す)
4. Claude Desktop に「赤い屋根の小さな家を作って」と話しかける

詳しい手順は公式の解説 [Using the Blender connector in Claude](https://academy.claude.com/tutorials/using-the-blender-connector-in-claude) にあります。
有志が作った [blender-mcp](https://github.com/ahujasid/blender-mcp)(MIT)という別の道もあります。

### MCP で試して、A に移す

MCP では、Claude が Blender の中で Python を書いて実行しています。
気に入った形ができたら、こう頼むと A の設計図に移せます。

```
今作った家の形を、kirin/build_kirin_road.py に build_myhouse() として書き足して。
窓・手すり・色はキリン方式の決まり(絵を貼らない・部品ごとに1色)に合わせて。
```

---

## 6. Claude への頼み方(コピーして使える文)

[Claude Code](https://claude.com/claude-code)(デスクトップアプリの Code タブ、またはターミナルの `claude`)をこのフォルダで開いて、次の文を貼ります。

**新しい建物を足す**

```
kirin/build_kirin_road.py に、3階建てのパン屋さん bakery2K を足して。
1階は大きなガラスの店の窓と、赤白しまの日よけ。2・3階は窓を3つずつ、窓はへこませて枠4本と窓台。
屋根は赤い瓦の三角屋根。絵は貼らず、部品ごとに1色で塗って。
足したら python run.py を走らせて、写真を見せて。
```

**下絵から作る**

```
この絵(添付)の建物を、キリン方式で作って。
まず階の数・窓の列・屋根の形・色を絵から読んで、私に一覧で見せてから作り始めて。
```

**車を作り分ける**

```
CAR_SPECS に、緑の小さなトラック car9K を足して。荷台は箱型。作ったら前と後ろの写真を見せて。
```

> こつ: 「写真を見せて」を必ず付けます。形を書き換えた時に、タイヤが消えるなどの崩れが起きることがあり、写真を見ればすぐ気づけます。

---

## 7. Web サイトで使う

> Web サイトを作る人向けの章です。Blender の中で使うだけなら飛ばしてかまいません。

`kirin.glb` は Draco で圧縮しています。three.js の [React Three Fiber](https://r3f.docs.pmnd.rs/) + [drei](https://drei.docs.pmnd.rs/) なら、`useGLTF` がそのまま読めます。

`kirin.glb` はサイトの `public/models/` に置きます(Next.js などの場合)。

```tsx
import { Suspense, useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { useGLTF } from "@react-three/drei";

function Taxi() {
  const { nodes } = useGLTF("/models/kirin.glb");
  const car = useMemo(() => nodes.carK.clone(), [nodes]);
  return <primitive object={car} position={[0, 0, 0]} />;
}

export default function Scene() {
  return (
    <Canvas camera={{ position: [6, 4, 8] }}>
      <ambientLight intensity={0.6} />
      <directionalLight position={[5, 10, 5]} />
      <Suspense fallback={null}>
        <Taxi />
      </Suspense>
    </Canvas>
  );
}
```

ふつうの three.js なら、`GLTFLoader` に `DRACOLoader` を渡します。圧縮したくない時は `python run.py --no-draco` で作ります。

---

## 8. つまずいた所と対策

| 起きた事 | 原因 | 対策 |
|---|---|---|
| タイヤの無い車ができた | 書き換えでタイヤを作る行が別の条件の中に入った | 作るたびに写真を見る |
| 車の面が全部裏返った | 車だけ長さの向きが逆で、面の向きの順が逆になった | `Part.poly()` に面の向きを渡し、自動でそろえる |
| ファイルが 17.3MB と重い | 24個で面の数が多い | 書き出しで Draco 圧縮 → 1.5MB |
| 建物が灰色にくすんで見えた | 濃い青のガラスと濃い灰の枠 | ガラスを明るい空色・夕焼け色に、枠を薄い色に |
| 読み込んだ木が真っ黒 | glb の「金属」の設定が入っていた | 色は `metal=0`(既定)のまま |

---

## ライセンス

[MIT License](LICENSE)。自由に使い、直し、配ってかまいません。
サイト [wataru-journey-3d.pages.dev](https://wataru-journey-3d.pages.dev/) の人物・文章・画像は、このキットに含まれません。
