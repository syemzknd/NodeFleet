<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — many agents, many devices, one bridge" width="100%">

# NodeFleet

**NodeFleet conecta todos tus dispositivos con un puente para que el trabajo de tu agente en la nube se ejecute automáticamente en la máquina que ya tiene los datos, las aplicaciones o el cómputo libre.**

Está pensado principalmente para la **colaboración multiagente en muchos dispositivos**: varios agentes comparten una flota y despachan tareas firmadas bajo una ACL multimaestro de grano fino; ningún agente es el cuello de botella ni el portero.

🌐 [English](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt-BR.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md)

</div>

---

## Por qué un puente

Tu agente en la nube puede pensar, pero no alcanza tus máquinas: el PC local tiene los archivos y las apps con sesión iniciada, el servidor/NAS está siempre encendido con almacenamiento barato, y la nube/GPU se factura por hora. Sin puente, el trabajo cae en la máquina que lo recibió, no en la adecuada. NodeFleet es ese puente: **no es otro agente**. El puente conecta y gobierna; los agentes deciden; los dispositivos ejecutan.

## Qué hace

- **Inventario de flota**: un JSON describe cada nodo; totales de núcleos, RAM, disco, VRAM, etiquetas y conjuntos de datos.
- **Colocación auditable**: restricciones duras (capacidad, etiquetas, confianza, latencia, coste) y luego puntuación suave (localidad de datos, hardware propio a coste marginal cero, latencia, tamaño justo), siempre con motivos.
- **ACL multimaestro**: registro de principales (`owner`/`master`/`branch`), grant/deny por acción, cola, ruta y dispositivo; denegación por defecto, deny gana, revocación inmediata, auditoría con cadena hash.
- **Despacho firmado**: cada agente firma con su clave RSA; las claves privadas nunca salen de su dueño; los resultados vuelven a colas propias aisladas.
- **Transferencia por fragmentos verificados**: reanudable, SHA-256 por fragmento.
- **Obtención por niveles**: API/RSS oficial → RSSHub propio → obtención directa, con deduplicación incremental.
- **Cero dependencias**: solo la biblioteca estándar de Python 3.10+.

## Colaboración multiagente

<img src="docs/assets/architecture.png" alt="NodeFleet architecture" width="100%">

Cada agente es un **principal** con su par de claves RSA; el registro guarda solo claves públicas. Los roles son datos, no código: un maestro o muchos es el mismo camino. Los permisos se evalúan por petición, con denegación por defecto y revocación inmediata; solo un owner/master con `acl_admin` puede cambiar la política, y cada cambio queda en la auditoría encadenada. Ejemplo: [`examples/principals.json`](examples/principals.json).

| Role | |
|---|---|
| `owner` | La persona. Confirma concesiones; posee `acl_admin`. |
| `master` | Agente plenamente par; uno o muchos, mismo código. |
| `branch` | Agente acotado: solo acciones/colas/rutas concedidas. |

```python
from nodefleet import PrincipalClient, evaluate

client = PrincipalClient("https://relay.example.com", "agent-a", "agent-a.key")
client.acl_list()
client.submit("status", {})
```

## Inicio rápido

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .
nodefleet inventory examples/fleet.json
nodefleet plan examples/fleet.json
```

## Modelo de seguridad

El puente planifica y gobierna; no es una shell remota ni inicia sesión en tus máquinas. Cada principal firma, el registro guarda claves públicas, denegación por defecto, revocación inmediata y cambios auditables. Gastar o publicar sigue requiriendo tu confirmación.

## Status

Alpha (0.4.0). Documentación completa en inglés: [README.md](README.md).

## License

[MIT](LICENSE) © 2026 syemzknd
