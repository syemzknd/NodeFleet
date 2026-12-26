<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**O NodeFleet conecta todos os seus dispositivos com uma ponte para que o trabalho do seu agente na nuvem rode automaticamente na máquina que já tem os dados, os aplicativos ou a computação livre.**

Ele serve principalmente à **colaboração multiagente em muitos dispositivos**: vários agentes compartilham uma frota e despacham tarefas assinadas sob uma ACL multimestre refinada; nenhum agente é o gargalo nem o porteiro.

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## Por que uma ponte

Seu agente na nuvem pode pensar, mas não alcança suas máquinas: o PC local tem os arquivos e apps logados, o servidor/NAS fica sempre ligado com armazenamento barato, e nuvem/GPU é cobrada por hora. Sem ponte, o trabalho cai na máquina que o recebeu, não na certa. O NodeFleet é essa ponte: **não é outro agente**. A ponte conecta e governa; os agentes decidem; os dispositivos executam.

## O que ele faz

- **Inventário da frota**: um JSON descreve cada nó; totais de núcleos, RAM, disco, VRAM, rótulos e conjuntos de dados.
- **Posicionamento auditável**: restrições duras (capacidade, rótulos, confiança, latência, custo) e depois pontuação suave (localidade dos dados, hardware próprio a custo marginal zero, latência, tamanho justo), sempre com motivos.
- **ACL multimestre**: registro de principais (`owner`/`master`/`branch`), grant/deny por ação, fila, caminho e dispositivo; negação por padrão, deny vence, revogação imediata, auditoria encadeada por hash.
- **Despacho assinado**: cada agente assina com sua chave RSA; chaves privadas nunca saem do dono; resultados voltam em filas próprias isoladas.
- **Transferência em blocos verificados**: retomável, SHA-256 por bloco.
- **Coleta em camadas**: API/RSS oficial → RSSHub próprio → coleta direta, deduplicação incremental.
- **Zero dependências**: apenas biblioteca padrão do Python 3.10+.

## Colaboração multiagente

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

Cada agente é um **principal** com seu par de chaves RSA; o registro guarda só chaves públicas. Papéis são dados, não código: um mestre ou vários, mesmo caminho. Permissões são avaliadas por requisição, negação por padrão, revogação imediata; só owner/master com `acl_admin` muda a política, e cada mudança é auditada. Exemplo: [`examples/principals.json`](examples/principals.json).

| Role | |
|---|---|
| `owner` | A pessoa. Confirma concessões; detém `acl_admin`. |
| `master` | Agente plenamente par; um ou vários, mesmo código. |
| `branch` | Agente limitado: só ações/filas/caminhos concedidos. |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## Início rápido

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## Modelo de segurança

A ponte planeja e governa; não é shell remoto nem faz login nas suas máquinas. Cada principal assina, registro só com chaves públicas, negação por padrão, revogação imediata e mudanças auditáveis. Gastar ou publicar continua exigindo sua confirmação.

## Status

Alpha (0.4.0). Documentação completa em inglês: [README.md](README.md).

## License

[MIT](LICENSE) © 2026 syemzknd
