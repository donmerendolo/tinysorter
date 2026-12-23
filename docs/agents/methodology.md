# Metodología: ingeniería física con agentes de IA

Documento vivo. Última revisión: 2026-12-23, al cerrar la sesión 1.

`tinysorter` es una máquina y también un experimento. Queremos saber **hasta dónde pueden llegar varios agentes de IA diseñando un objeto físico y en qué momentos hace falta una persona**. Por eso anotamos lo que sale bien, lo que hay que corregir y lo que un agente no puede hacer.

La norma básica: una afirmación no vale por sonar convincente. Tiene que superar una comprobación, y la última siempre es física.

## Roles

| Rol | Quién, en la sesión 1 | Qué hace | Qué no hace |
|---|---|---|---|
| Responsable | Una persona | Propone ideas, decide el alcance, descarga el CAD, compra, imprime, monta y ensaya | Delegar decisiones de seguridad o de gasto |
| Orquestador | Orchestrator (Neon) | Convierte cada idea en un encargo con límites, audita el resultado y publica | Publicar sin auditar |
| Ejecutor | Claude Opus 5.6 | Lee los archivos, calcula, redacta y guarda los cambios en local | Publicar, tocar el material de referencia o lanzar otros agentes |

El orquestador y el ejecutor son agentes distintos a propósito: quien revisa no es quien ha hecho el trabajo.

## Cómo transcurre una sesión

1. La persona plantea un objetivo o una idea.
2. El orquestador redacta el encargo: entradas, límites, entregables y forma de comprobarlos.
3. El ejecutor trabaja con copias locales y etiqueta cada dato según su origen.
4. El ejecutor revisa su trabajo y entrega un resumen que incluye errores, dudas y desacuerdos con el encargo.
5. El orquestador audita una muestra. Publica el resultado o lo devuelve.
6. La persona decide. Las decisiones pasan a un [ADR](../adr/0001-fll-scope-and-design-principles.md) y lo ocurrido, al [diario](../devlog/001-kickoff-and-research.md).

## Etiquetas de evidencia

| Etiqueta | Significado | Qué exige |
|---|---|---|
| `[F]` | Leído en un archivo o una página | Un enlace, fijado a un commit cuando es código |
| `[C]` | Calculado a partir de esos datos | Un método que se pueda repetir |
| `[E]` | Estimación de ingeniería | Los supuestos, por escrito |

Cuando existan ensayos añadiremos `[M]`, medido en un prototipo, que prevalece sobre las demás.

## Puertas de verificación

| Puerta | Qué se comprueba | Cómo | Sesión 1 |
|---|---|---|---|
| G1 · Fuentes | Cada dato tiene etiqueta y origen | Releer en el original las citas que sostienen una decisión | Superada, con una salvedad: varios precios de tiendas solo se vieron en un buscador |
| G2 · Cálculo | El método reproduce algo ya conocido | El coste reconstruido de V2 cae en su rango publicado. Los canales del CAD salen a 80,0 mm entre sí | Superada |
| G3 · Desacuerdos | El encargo también se pone en duda | Anotar dónde lo contradicen los archivos | Superada: 9 correcciones |
| G4 · Higiene | Sin rutas locales, nombres de usuario ni credenciales. Enlaces válidos | Búsqueda automática antes del commit | Superada |
| G5 · Referencia intacta | El material de terceros no cambia ni se publica | Huellas de los archivos y estado de cada repositorio | Superada |
| G6 · Auditoría | Otro agente revisa el resultado | El orquestador, antes de publicar | Superada (2 hallazgos corregidos antes de publicar) |
| G7 · Ensayo físico | Lo escrito ocurre de verdad | [Ensayos P1 a P14](../research/02-design-principles-and-cost-impact.md#9-pruebas-antes-del-cad) | Pendiente |

## Sesión 1: qué observamos

### Aciertos

- **El orquestador detectó un error de motores antes de que llegara al diseño.** Trómel, C2, C3, C4 y tolva suman cinco motores, y la placa elegida mueve cuatro.
- **El ejecutor encontró un fallo que nadie había pedido buscar.** Sin compuertas, el programa de V2 dejaría cada pieza descartada en la última caja usada.
- **Comparar las dos exportaciones del CAD** explicó por qué el archivo del canal C ocupaba 133 KB: el estator y los rotores estaban ocultos.
- **Medir un set real** cambió una decisión. El inventario del SPIKE Prime mostró que hacen falta 12 cajas grandes y no 18 pequeñas.

### Correcciones al encargo

Todas las encontró el ejecutor al contrastar el encargo con los archivos o con fuentes públicas.

| Punto de partida | Qué mostró la comprobación |
|---|---|
| La salida `FAN0` sirve para las lámparas | El firmware la enciende en cada arranque. Hay que usar la salida HB |
| La SKR Pico no tiene señales DIAG | Las tiene, con puentes que comparten pin con los finales de carrera |
| Existe una licencia para todo el material | Solo la declaran 2 de los 6 repositorios |
| FLL es un público estable | La temporada 2026–2027 será la última |
| Se puede no tocar el canal C y diseñar para camas de 220 mm | El estator mide 240 mm |
| Una webcam 1080p evita comprar la cámara 4K | Una de marca cuesta 70–85 USD, casi los 89 de la 4K |
| La fuente externa es una medida de ahorro | Ahorra unos 10 USD. Se justifica por seguridad |
| Dos capas exigen un actuador en cada una | Basta uno: la capa inferior siempre desvía |
| Bajar la altura de carga es una mejora clave | Con una capa, V2 ya se carga a 1,13 m |

### Errores del ejecutor

Todos se detectaron antes del commit.

| Error | Cómo se detectó | Qué hacemos ahora |
|---|---|---|
| Contar solo las instancias del STEP hacía «desaparecer» piezas que sí estaban | Al contar también los cuerpos sueltos | Comprobar qué unidad se está contando |
| El ahorro de cada idea volvía a sumar piezas ya quitadas | Al revisar qué piezas quedaban en cada variante | Repetir el total desde cero para cada variante |
| Una transformación invertida colocaba mal las piezas | Los canales no quedaban a 80 mm | Validar con una medida conocida |
| Dar por confirmado algo sin medirlo, como una altura de 502 mm | Al medir el cuerpo en el CAD: 512 mm | No escribir «confirmado» sin haber medido |
| Tres recuentos mal escritos: 8 cambios terminados en vez de 9, 67 lanzamientos en vez de 69 y 2.755 archivos en vez de 2.638 | Al releer la fuente | Releer cada cifra antes del commit |
| Omitir que V2 sí documenta un arranque manual en Windows | Al releer la fuente | Buscar pruebas en contra antes de afirmar que algo no existe |
| La consola quedó dos veces dentro de una carpeta de referencia, sin llegar a escribir en ella | Al comprobar el directorio de trabajo | Volver a la raíz al empezar cada orden |

### Errores detectados por el orquestador en la auditoría G6

| Hallazgo | Evidencia al auditar | Corrección aplicada |
|---|---|---|
| Inversión de coste de filamento: el nivel A (≈ 2,9 kg) costaba 75 USD frente a 72 USD del nivel B (≈ 3,8 kg) | Comparación entre columnas de la tabla de la sección 7 del documento 02 (4 bobinas × 18 USD en B y 5 × 18 en C) | Ajustado A a 3 bobinas = 54 USD (`601 USD` / `647 EUR`, −61 %; prudente `731 USD` / `784 EUR`) en README, documento 02, ADR 0001 y devlog 001 |
| La incidencia `#1137` se describía como abierta sin mencionar la corrección en `foldable-bin-generator` | Historial git de `foldable-bin-generator`: commit `6b52c71` (2026-10-28) reexportó `bin_third_right.step` con pared frontal | Matizado en el documento 01: la guía sigue advirtiendo, pero el generador ya se reexportó; verificar antes de cortar |

*Observación adicional verificada en G6:* el firmware de V2 (`sorter_interface_firmware.cpp`) ya implementa el comando `SET_DIAG_PIN`, lo que facilita habilitar StallGuard en la SKR Pico más adelante sin reescribir el protocolo.

### Límites: qué necesitó o necesitará una persona

| Tarea | Por qué no basta un agente |
|---|---|
| Descargar los documentos de Onshape | Las condiciones de su API prohíben automatizarlo con documentos públicos |
| Elegir el público y los siete principios | Es una decisión de valores y prioridades, no de cálculo |
| Saber si una pieza encaja, resbala o se atasca | Depende de rozamientos que no sabemos simular bien. V2 ya vio que sus prototipos pequeños engañaban |
| Medir el ruido y juzgar si es tolerable en un aula | Hay que oírlo |
| Imprimir, comprar, cortar y montar | Exige manos, dinero y tiempo |
| Decidir si la máquina es segura para estudiantes | La responsabilidad debe ser de una persona |

## Métricas por sesión

| Métrica | Sesión 1 |
|---|---:|
| Correcciones al encargo | 9 |
| Errores del ejecutor detectados antes del commit | 7 |
| Errores detectados por el orquestador después de la entrega | 2 |
| Tareas que solo pudo hacer una persona | 2 (descargar el CAD y elegir el enfoque) |
| Afirmaciones comprobadas en un prototipo | 0 |

La última fila es la que más importa. Mientras valga cero, todo el diseño es una hipótesis.

## Plantilla para la próxima sesión

Copiar en `docs/devlog/NNN-titulo.md`:

```markdown
# Devlog NNN · Título

Fecha: AAAA-MM-DD. Fase: investigación | ensayo | CAD | montaje.
Orquestador: modelo. Ejecutor: modelo.

**Resumen.** Dos o tres frases con el resultado.

## Qué hicimos

## Qué medimos

| Ensayo | Resultado | Umbral | ¿Lo supera? |
|---|---|---|---|

## Qué decidimos

| Decisión | Quién | ADR |
|---|---|---|

## Qué corregimos

| Punto de partida | Qué mostró la comprobación | Quién lo detectó |
|---|---|---|

## Qué necesitó una persona

## Puertas de verificación

G1 · G2 · G3 · G4 · G5 · G6 · G7

## Qué queda abierto

## Siguiente paso
```

Al cerrar cada sesión se actualizan también las métricas de este documento.
