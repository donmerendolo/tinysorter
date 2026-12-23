# Devlog 002 · El tambor invertido

Fecha: 2026-12-24. Fase: investigación previa al CAD.
Orquestador: Orchestrator (Neon). Ejecutor: Claude Opus 5.6.

**Resumen.** Un [boceto de una página](../concepts/idea-tinysorter.pdf) cambió la arquitectura. En lugar de una tolva que gira entre cajas fijas, gira el tambor de cajas y todo lo demás se queda quieto. Los cálculos lo respaldan: 30 cajas por unos 647 USD todo nuevo, frente a 12 por 601 en la propuesta anterior. No se ha construido ni ensayado nada.

![Boceto del tambor invertido](../concepts/idea-tinysorter.png)

## Qué hicimos

1. **Leer el boceto.** Comprobamos que el PDF no contiene datos personales, lo convertimos a imagen y anotamos lo que deja abierto: el número de columnas, si el mástil gira y qué es el quinto compartimento.
2. **Calcular el tambor.** Masa, inercia, par, desequilibrio y flexión del mástil, con 6 y con 8 columnas. Un NEMA 17 con correa basta.
3. **Calcular la caída.** Una pieza llega al cuarto nivel a 3,2 m/s. Sin forro rebotaría casi 19 cm.
4. **Poner a prueba el tubo helicoidal.** La geometría dice que rechaza marcos y placas anchas, pero no vigas largas.
5. **Abrir la factura.** Explicamos partida a partida los 601 USD de la sesión 1 y rehicimos el presupuesto de dos formas: todo nuevo y aprovechando lo que ya se tiene.
6. **Comparar placas de control** sin elegir ninguna.

El detalle está en el [documento 03](../research/03-inverted-drum-architecture-and-cost.md).

## Por qué cambió la arquitectura

En la sesión 1, los agentes tomaron la tolva giratoria de V2 como punto de partida. Para no poner nada móvil sobre algo móvil recortaron la máquina hasta una sola capa. El resultado era más barato, pero cada caja costaba más que en una V2 de tres capas con 54 cajas.

La persona responsable no recortó: **le dio la vuelta**. Si lo que gira son las cajas, los servos y los cables pueden estar quietos con uno, cuatro o cinco niveles. Es la lección más importante del experimento hasta ahora, y está explicada en la [metodología](../agents/methodology.md#sesión-2-qué-observamos).

## Qué medimos

Nada. Todo son cálculos y estimaciones. Los ensayos D1 a D3 se pueden hacer con cartón y un móvil.

## Qué decidimos

| Decisión | Quién | ADR |
|---|---|---|
| Estudiar el tambor invertido como arquitectura principal | La persona responsable | [0002](../adr/0002-inverted-drum-architecture.md), `Proposed` |
| No atarse todavía a una placa de control | La persona responsable | 0002 |
| Aplazar el software | La persona responsable | 0002 |
| Ampliar el público a robótica educativa, particulares y pequeñas tiendas | La persona responsable | 0002 |
| No publicar nunca los diseños reales del equipo | La persona responsable | 0002 |

## Qué corregimos

| Punto de partida | Qué mostró la comprobación | Quién lo detectó |
|---|---|---|
| «Trómel» | Un trómel criba y este tubo no. Es un tubo giratorio con tornillo de Arquímedes inverso | La persona responsable |
| La máquina de 601 USD parecía demasiado cara | El 30 % eran restos de paquetes. Había además 19 USD de IVA mal contado y un tubo a casi el triple del precio más bajo que hemos visto | La persona responsable dudó; el ejecutor encontró las causas |
| El surco rechaza solo lo que es grande | Selecciona por la segunda dimensión. Una viga de 15 módulos cabe tumbada | El ejecutor |
| El paso de la hélice, de 100 mm o más | Con ese paso suben también las vigas que se quieren rechazar | El ejecutor |
| El nivel inferior permite piezas mayores | El límite de 80 mm lo ponen los canales C | El ejecutor |
| Un marco de un solo plano sostiene la máquina | Con el alimentador encima hacen falta cuatro apoyos | El ejecutor |
| Las tiendas de BrickLink son un público más | La licencia de V2 no permite ese uso sin autorización | El ejecutor |

La lista completa está en la [metodología](../agents/methodology.md#sesión-2-qué-observamos).

## Qué necesitó una persona

- Ver que el problema estaba mal planteado y dibujar otro.
- Desconfiar de un presupuesto que los agentes daban por bueno.
- Llamar a las cosas por su nombre.

## Puertas de verificación

| Puerta | Resultado |
|---|---|
| G1 · Fuentes | Superada, con la misma salvedad que en la sesión 1: muchos precios solo se vieron en un buscador |
| G2 · Cálculo | Superada. El modelo de coste reproduce los 942 USD del catálogo de V2 y los 601 del nivel A |
| G3 · Desacuerdos | Superada: 8 correcciones al encargo |
| G4 · Higiene | Superada: sin rutas locales ni datos personales, y con los enlaces relativos comprobados |
| G5 · Referencia intacta | Superada: los seis repositorios siguen en el mismo commit y sin cambios |
| G6 · Auditoría | Pendiente del orquestador |
| G7 · Ensayo físico | Pendiente |

## Qué queda abierto

- Diez preguntas en el [ADR 0002](../adr/0002-inverted-drum-architecture.md#preguntas-abiertas). Cinco bloquean el CAD.
- La licencia: si se quiere llegar a tiendas, hay que escribir a Basically.
- Qué estadísticas de los diseños privados se podrán publicar.

## Siguiente paso

1. Confirmar la lectura del boceto: mástil fijo, seis columnas y cuatro niveles.
2. Montar la bajante de cartón y ensayar caída, rebote y rendija (D1 a D3).
3. Si salen bien, dibujar una aleta, una columna de cajas y el tambor lastrado (D4 y D5).
4. En paralelo, ensayar el tubo (T1 a T6).
5. Aceptar o cambiar el ADR 0002 con esos resultados.
