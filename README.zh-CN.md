<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**NodeFleet 把你的所有设备连成一座桥，让云智能体的任务自动去有数据、有软件、有闲置算力的那台机器上跑。**

它主要为**多智能体在多设备下协作多任务**服务：多个智能体共用一个设备舰队，各自用签名派发任务，受精细化多主 ACL 约束——不必让某一个智能体成为瓶颈或守门人。

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## 为什么需要一座桥

云智能体能思考，却够不到你的机器：本地电脑有文件和已登录的软件，服务器/NAS 常开且存储便宜，云/GPU 按小时计费。没有桥，任务只会落在收到它的机器上，而不是最合适的机器上。NodeFleet 就是这座桥——**它不是另一个智能体**，连接与治理归桥，决策归智能体，执行归设备。

## 它能做什么

- **设备盘点**——一份 JSON 描述所有节点，汇总核心、内存、磁盘、GPU 显存、标签与数据集。
- **可审计调度**——硬约束先行（容量、标签、信任、延迟、成本），软评分随后（数据本地性、自有硬件零边际成本、延迟、适型），每个决定都附理由。
- **多主 ACL**——主体注册表（owner/master/branch），按动作、队列、路径根、设备逐项 grant/deny，默认拒绝、deny 优先、撤销即时、哈希链审计。
- **签名派发**——每个智能体用自己的 RSA 私钥签名，私钥永不外传；结果回各自队列，天然隔离。
- **分块可验证传输**——断点续传、逐块 SHA-256，坏块只重传一块。
- **分层信息抓取**——官方 API/RSS → 自建 RSSHub → 直接抓取，增量去重。
- **零运行时依赖**——Python 3.10+ 标准库。

## 多智能体协作

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

每个智能体是一个**主体（principal）**，有自己的 RSA 密钥对，注册表只存公钥。角色是数据不是代码：一主多支与多主多支只是注册表里 master 的个数不同。权限逐请求判定：动作/队列/路径/设备逐项 grant/deny，含限速、并发、排队、过期与审批；默认拒绝；禁用即撤销；只有带 `acl_admin` 的 owner/master 能改权限，每次变更写哈希链审计。示例见 [`examples/principals.json`](examples/principals.json)。

| Role | |
|---|---|
| `owner` | 主人本人，确认授权，持有 `acl_admin`。 |
| `master` | 完全对等的智能体，一个或多个，同一代码路径。 |
| `branch` | 受限智能体，只做被授予的动作/队列/路径。 |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## 快速开始

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## 安全模型

桥是规划与治理层，不是远程 shell：不登录你的机器。主体各自签名、注册表只存公钥、默认拒绝、权限可即时撤销、变更可审计。花费、发布、离开舰队的动作仍由你确认。

## Status

Alpha（0.4.0）。完整英文文档见 [README.md](README.md)。

## License

[MIT](LICENSE) © 2026 syemzknd
