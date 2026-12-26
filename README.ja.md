<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**NodeFleet はあなたのすべてのデバイスを一つの橋でつなぎ、クラウドエージェントの仕事を、データ・アプリ・余った計算資源のあるマシンで自動的に実行します。**

主目的は**多数のデバイス上でのマルチエージェント協調**です。複数のエージェントが一つのフリートを共有し、署名付きタスクを細粒度のマルチマスター ACL の下で派遣します。単一のエージェントがボトルネックにも門番にもなりません。

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## なぜ橋が必要か

クラウドエージェントは考えられますが、あなたのマシンには届きません。ローカル PC にはファイルとログイン済みアプリ、サーバー/NAS は常時稼働で安価なストレージ、クラウド/GPU は時間課金です。橋がなければ仕事は受け取ったマシンに落ち、最適なマシンには行きません。NodeFleet はその橋であり、**もう一つのエージェントではありません**。接続と統治は橋、判断はエージェント、実行はデバイスです。

## できること

- **フリート棚卸し**——JSON 一つで全ノードを記述し、コア・RAM・ディスク・GPU VRAM・ラベル・データセットを集計。
- **監査可能な配置**——硬い制約（容量・ラベル・信頼・遅延・コスト）の後に軟らかいスコアリング（データ局所性・自前ハードウェアのゼロ限界費用・遅延・適正サイズ）。全決定に理由付き。
- **マルチマスター ACL**——プリンシパル登録簿（owner/master/branch）、アクション/キュー/パス/デバイスごとの grant/deny、デフォルト拒否、deny 優先、即時失効、ハッシュチェーン監査。
- **署名付き派遣**——各エージェントが自分の RSA 鍵で署名し、秘密鍵は所有者を離れません。結果は各自のキューへ。
- **チャンク検証転送**——再開可能、チャンクごとの SHA-256。
- **階層型ソース取得**——公式 API/RSS → 自前 RSSHub → 直接取得、増分重複排除。
- **ランタイム依存ゼロ**——Python 3.10+ 標準ライブラリのみ。

## マルチエージェント協調

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

各エージェントは自分の RSA 鍵ペアを持つ**プリンシパル**で、登録簿には公開鍵のみ。役割はコードではなくデータです。権限はリクエストごとに評価され、デフォルト拒否、無効化で即時失効、`acl_admin` を持つ owner/master のみが変更でき、変更はハッシュチェーンで監査されます。例は [`examples/principals.json`](examples/principals.json) を参照。

| Role | |
|---|---|
| `owner` | 人間本人。付与を確認し、`acl_admin` を保持。 |
| `master` | 完全に対等なエージェント。一つでも複数でも同じコード。 |
| `branch` | 付与されたアクション/キュー/パスのみ可能な制限付きエージェント。 |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## クイックスタート

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## セキュリティモデル

橋は計画と統治の層であり、リモートシェルではありません。あなたのマシンにログインしません。各プリンシパルが署名し、登録簿は公開鍵のみ、デフォルト拒否、即時失効、監査可能な変更。支出・公開はあなたの確認が必要です。

## Status

Alpha（0.4.0）。完全な英語ドキュメントは [README.md](README.md) を参照。

## License

[MIT](LICENSE) © 2026 syemzknd
