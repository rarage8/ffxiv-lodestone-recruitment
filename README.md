# ロドスト固定募集ダッシュボード

![ロドスト固定募集ダッシュボード](picture/loadstone.png)

Lodestone の日記から固定募集記事を収集し、本文を構造化して一覧表示するローカル Web アプリです。  
FFXIV の固定募集を毎回個別に開かなくても、現在どの絶コンテンツで、どのロールが、どの時間帯で募集されているかを横断して確認できるようにすることを目的にしています。

## 概要

このアプリは 3 つの処理をまとめています。

1. Lodestone の日記一覧から募集候補記事を取得する
2. 各記事本文を解析して必要項目を抽出する
3. ローカルのダッシュボードで表とグラフとして可視化する

現在の UI では、次の情報を一覧表示します。

- 投稿日
- コンテンツ
- 踏破目標
- 周回数
- 活動時間/日
- 活動日数/週
- 募集中ロール
- 元記事リンク

各行はクリック可能で、元の Lodestone 記事へ遷移します。

## 対象コンテンツ

`コンテンツ` 列には次の 7 種類のみを表示します。

- `絶妖星乱舞`
- `絶もうひとつの未来`
- `絶オメガ検証戦`
- `絶アレキサンダー討滅戦`
- `絶バハムート討滅戦`
- `絶竜詩戦争`
- `絶アルテマウェポン破壊作戦`

表記ゆれは一部吸収します。

- `絶ケフカ` は `絶妖星乱舞` として扱います
- `絶エデン` は `絶もうひとつの未来` として扱います

それ以外のコンテンツ名やノイズ文字列は表示対象から除外します。

## 主な機能

- Lodestone の募集系日記候補を巡回
- 募集記事のみを抽出
- 記事本文から構造化情報を抽出
- 1 行に収まるダッシュボード表示
- ダークモード切替
- 更新進捗表示
- 更新中止
- 募集ロール数の棒グラフ表示
- 行クリックで元記事へ移動

## 抽出仕様

### コンテンツ

厳格に許可された絶コンテンツ名へ正規化します。  
対象外のコンテンツは保存時および表示時の両方で除外します。

### 踏破目標

長文のまま表示せず、短い表記に圧縮します。

例:

- `パッチ内`
- `1月内`
- `2-3月内`
- `3週内`
- `早め`

### 周回数

周回方針から短い表示を作ります。

例:

- `1周のみ`
- `7周`
- `5～8周`
- `要相談`
- `未記載`

### 活動時間/日

時間帯を見つけられた場合は、次の形式で表示します。

- 時計風の円グラフ
- `22:00～25:00` の時刻ラベル
- `3時間/日` の活動時間

### 活動日数/週

本文中の `週6〜7` や曜日列挙を短く要約します。

例:

- `7日/週`
- `3日/週`
- `未記載`

### 募集中ロール

`MT ST PH BH D1 D2 D3 D4` の 8 枠で可視化します。

- TANK 系は青
- PH/BH は緑
- DPS 系は赤
- 埋まり済みは塗りつぶし
- 募集中は目立つ色で表示

### 記事

記事タイトルを 1 行で表示し、行全体から元記事へ遷移できます。

## 技術構成

### バックエンド

- Python
- 標準ライブラリの HTTP サーバ
- `requests`
- `beautifulsoup4`
- `openai` 任意

### フロントエンド

- 素の HTML
- 素の CSS
- 素の JavaScript

### データ保存

- `data/recruitments.json`

## ディレクトリ構成

```text
ffxiv_lodestone_recruitment/
├─ app.py
├─ README.md
├─ requirements.txt
├─ data/
│  └─ recruitments.json
├─ lodestone_recruitment/
│  ├─ config.py
│  ├─ extractor.py
│  ├─ heuristics.py
│  ├─ models.py
│  ├─ scraper.py
│  ├─ server.py
│  └─ service.py
├─ tests/
│  └─ test_heuristics.py
└─ web/
   ├─ app.js
   ├─ index.html
   └─ styles.css
```

## セットアップ

### 1. 依存関係をインストール

```powershell
python -m pip install -r requirements.txt
```

重要なのは、`pip install` した Python と、起動に使う Python を一致させることです。

例:

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
python app.py
```

### 2. 必要なら OpenAI API キーを設定

LLM 抽出を使わない場合、この手順は不要です。  
キー未設定でもヒューリスティック抽出で動作します。

```powershell
$env:OPENAI_API_KEY="YOUR_API_KEY"
$env:OPENAI_MODEL="gpt-5.4-nano"
```

## 起動方法

```powershell
python app.py
```

起動後にブラウザで次を開きます。

```text
http://127.0.0.1:8014
```

`index.html` を直接ダブルクリックで開くと、更新 API は使えません。  
必ずローカルサーバ経由で開いてください。

## 使い方

### 初回表示

- 保存済みの `data/recruitments.json` があればそれを読み込みます
- 無ければ空の状態で起動します

### 更新

- `更新` ボタンを押すと Lodestone を再巡回します
- 状態チップに `更新中 x/y` が表示されます
- `読み込み完了数` に現在の反映件数が表示されます

### 中止

- 処理が長い場合は `中止` ボタンで停止要求を送れます
- 停止は記事単位で反映されるため、押した瞬間に完全停止するわけではありません

### 記事閲覧

- 一覧の任意の行をクリックすると元記事へ移動します
- キーボードでは `Enter` と `Space` でも開けます

## API

### `GET /api/recruitments`

保存済みの募集記事一覧を返します。

### `POST /api/refresh`

バックグラウンドで更新処理を開始します。  
即座に `202` を返し、その後は状態 API をポーリングします。

### `GET /api/refresh-status`

現在の更新状態を返します。

主な項目:

- `running`
- `phase`
- `processed`
- `total`
- `matched`
- `cancel_requested`
- `last_error`

### `POST /api/refresh-cancel`

更新中ジョブに中止要求を送ります。

## 環境変数

### `OPENAI_API_KEY`

LLM 抽出を有効にするための OpenAI API キーです。

### `OPENAI_MODEL`

LLM 抽出で使用するモデル名です。  
既定値は実装側の設定に従います。

### `LISTING_TAGS`

Lodestone 一覧巡回に使うタグです。  
既定値は `募集,固定` です。

### `LISTING_PAGES`

一覧ページを何ページ分巡回するかです。

### `MAX_CANDIDATES`

抽出対象にする最大記事数です。  
現在は最大 `100` 件までに制限しています。

### `PORT`

ローカルサーバの待受ポートです。  
既定値は `8014` です。

## テスト

### Python テスト

```powershell
python -m unittest discover -s tests
```

### JavaScript 構文チェック

```powershell
node --check web/app.js
```

## リポジトリ公開前の確認事項

- `data/recruitments.json` に公開したくないデータが残っていないか確認する
- `.env` や API キーをコミットしない
- OpenAI キーは README に書かない
- 個人情報の扱いを確認する
- Lodestone の HTML 変更に追従できる前提であることを README に明記する

## 制限事項

- Lodestone 側の HTML 構造が変わるとスクレイパー修正が必要です
- 募集テンプレートから大きく外れた記事は抽出精度が落ちます
- LLM 未使用時はヒューリスティック抽出のため、項目の取りこぼしがありえます
- 表示は短文化を優先しているため、本文ニュアンスを完全には保持しません
- 本アプリはローカル利用前提です

## 今後の拡張候補

- コンテンツ別フィルタ
- ワールド/DC 別フィルタ
- 投稿日順以外の並び替え
- 募集ロール別検索
- 差分更新履歴
- 定期自動更新

## ライセンスと注意

このリポジトリを公開する場合は、Lodestone の利用規約、スクレイピング負荷、公開データの扱いを自分で確認してください。  
この実装は公式 API ではなく HTML 解析に依存しています。
