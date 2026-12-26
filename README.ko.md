<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**NodeFleet는 모든 기기를 하나의 다리로 연결하여, 클라우드 에이전트의 작업이 데이터·앱·남는 연산 자원이 있는 기기에서 자동으로 실행되게 합니다.**

주 목적은 **여러 기기에서의 멀티 에이전트 협업**입니다. 여러 에이전트가 하나의 플릿을 공유하고, 세분화된 멀티 마스터 ACL 아래에서 서명된 작업을 디스패치합니다. 어느 한 에이전트도 병목이나 문지기가 되지 않습니다.

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## 왜 다리가 필요한가

클라우드 에이전트는 생각할 수 있지만 당신의 기기에 닿을 수 없습니다. 로컬 PC에는 파일과 로그인된 앱이, 서버/NAS는 상시 가동과 저렴한 스토리지가, 클라우드/GPU는 시간당 과금이 있습니다. 다리가 없으면 작업은 받은 기기에 떨어질 뿐 최적의 기기로 가지 않습니다. NodeFleet가 그 다리이며, **또 하나의 에이전트가 아닙니다**. 연결과 거버넌스는 다리, 결정은 에이전트, 실행은 기기입니다.

## 기능

- **플릿 인벤토리**——JSON 하나로 모든 노드를 기술하고 코어·RAM·디스크·GPU VRAM·라벨·데이터셋을 집계.
- **감사 가능한 배치**——하드 제약(용량·라벨·신뢰·지연·비용) 후 소프트 스코어링(데이터 지역성·자체 하드웨어의 한계비용 0·지연·적정 크기). 모든 결정에 이유 포함.
- **멀티 마스터 ACL**——프린시펄 레지스트리(owner/master/branch), 액션/큐/경로/기기별 grant/deny, 기본 거부, deny 우선, 즉시 취소, 해시 체인 감사.
- **서명 디스패치**——각 에이전트가 자신의 RSA 키로 서명하고 개인 키는 소유자를 떠나지 않습니다. 결과는 각자의 큐로.
- **청크 검증 전송**——재개 가능, 청크별 SHA-256.
- **계층형 소스 수집**——공식 API/RSS → 자체 RSSHub → 직접 수집, 증분 중복 제거.
- **런타임 의존성 제로**——Python 3.10+ 표준 라이브러리만.

## 멀티 에이전트 협업

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

각 에이전트는 자신의 RSA 키 쌍을 가진 **프린시펄**이며 레지스트리에는 공개 키만 저장됩니다. 역할은 코드가 아니라 데이터입니다. 권한은 요청마다 평가되고, 기본 거부, 비활성화 시 즉시 취소되며, `acl_admin`을 가진 owner/master만 변경할 수 있고 변경은 해시 체인으로 감사됩니다. 예시는 [`examples/principals.json`](examples/principals.json) 참조.

| Role | |
|---|---|
| `owner` | 사람 본인. 부여를 확인하고 `acl_admin` 보유. |
| `master` | 완전히 동등한 에이전트. 하나든 여럿이든 같은 코드 경로. |
| `branch` | 부여된 액션/큐/경로만 가능한 제한 에이전트. |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## 빠른 시작

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## 보안 모델

다리는 계획·거버넌스 계층이지 원격 셸이 아닙니다. 당신의 기기에 로그인하지 않습니다. 각 프린시펄이 서명하고, 레지스트리는 공개 키만, 기본 거부, 즉시 취소, 감사 가능한 변경. 지출·게시는 당신의 확인이 필요합니다.

## Status

Alpha(0.4.0). 전체 영어 문서는 [README.md](README.md) 참조.

## License

[MIT](LICENSE) © 2026 syemzknd
