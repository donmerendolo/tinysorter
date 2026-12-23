# Metodología: ingeniería física con agentes de IA

Documento vivo. Última revisión: 2026-12-24, al cerrar la sesión 2.

`tinysorter` es una máquina y también un experimento. Queremos saber **hasta dónde pueden llegar varios agentes de IA diseñando un objeto físico y en qué momentos hace falta una persona**. Por eso anotamos lo que sale bien, lo que hay que corregir y lo que un agente no puede hacer.

La norma básica: una afirmación no vale por sonar convincente. Tiene que superar una comprobación, y la última siempre es física.

## Roles

| Rol | Quién, en las sesiones 1 y 2 | Qué hace | Qué no hace |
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
6. La persona decide. Las decisiones pasan a un [ADR](../adr/0002-inverted-drum-architecture.md) y lo ocurrido, al [diario](../devlog/002-inverted-drum-concept-and-redesign.md).

## Etiquetas de evidencia

| Etiqueta | Significado | Qué exige |
|---|---|---|
| `[F]` | Leído en un archivo o una página | Un enlace, fijado a un commit cuando es código |
| `[C]` | Calculado a partir de esos datos | Un método que se pueda repetir |
| `[E]` | Estimación de ingeniería | Los supuestos, por escrito |

Cuando existan ensayos añadiremos `[M]`, medido en un prototipo, que prevalece sobre las demás.

## Puertas de verificación

| Puerta | Qué se comprueba | Cómo | Sesión 1 | Sesión 2 |
|---|---|---|---|---|
| G1 · Fuentes | Cada dato tiene etiqueta y origen | Releer en el original las citas que sostienen una decisión | Superada, con una salvedad: varios precios de tiendas solo se vieron en un buscador | Superada, con la misma salvedad |
| G2 · Cálculo | El método reproduce algo ya conocido | El coste reconstruido de V2 cae en su rango publicado. Los canales del CAD salen a 80,0 mm entre sí | Superada | Superada: el modelo repite los 942 USD del catálogo de V2 y los 601 del nivel A |
| G3 · Desacuerdos | El encargo también se pone en duda | Anotar dónde lo contradicen los archivos | Superada: 9 correcciones | Superada: 8 correcciones |
| G4 · Higiene | Sin rutas locales, nombres de usuario ni credenciales. Enlaces válidos | Búsqueda automática antes del commit | Superada | Superada |
| G5 · Referencia intacta | El material de terceros no cambia ni se publica | Huellas de los archivos y estado de cada repositorio | Superada | Superada |
| G6 · Auditoría | Otro agente revisa el resultado | El orquestador, antes de publicar | Superada (2 hallazgos corregidos antes de publicar) | Pendiente |
| G7 · Ensayo físico | Lo escrito ocurre de verdad | Ensayos [P1 a P14](../research/02-design-principles-and-cost-impact.md#9-pruebas-antes-del-cad), [D1 a D8](../research/03-inverted-drum-architecture-and-cost.md#15-ensayos-de-la-mecánica) y [T1 a T6](../research/03-inverted-drum-architecture-and-cost.md#veredicto-y-ensayo) | Pendiente | Pendiente |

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

## Sesión 2: qué observamos

### La lección principal

> **Los agentes optimizaron *dentro* del paradigma de V2, recortando a una capa. La persona rompió el paradigma con un boceto de una página: invirtió la cinemática y consiguió a la vez varias capas y nada móvil sobre algo móvil.**

En la sesión 1 el encargo pedía evaluar siete ideas a partir de V2. Ni el orquestador ni el ejecutor se preguntaron si la tolva tenía que girar. Trataron «varios niveles» y «nada móvil sobre algo móvil» como objetivos enfrentados y eligieron uno. Las cuentas eran razonables, pero respondían a la pregunta equivocada.

Qué hacemos ahora:

- **Buscar el supuesto que enfrenta a dos principios antes de elegir entre ellos.** Aquí era «las cajas están quietas».
- **Añadir a cada encargo de arquitectura un paso para invertir supuestos:** qué gira y qué está quieto, qué sube y qué baja, qué va dentro y qué va fuera.
- **Empezar por un boceto.** Una página transmitió más que la lista de requisitos.

Es una sola observación y no demuestra una regla general. Hay que ver si se repite.

### Aciertos

- **La persona desconfió del precio y tenía motivos.** El 30 % de los 601 USD eran restos de paquetes, y había dos errores nuestros.
- **Una carpeta privada no llegó a publicarse.** El encargo pedía guardar todos los cambios, y en la raíz había diseños del equipo que Git no ignoraba. El ejecutor los vio al revisar el estado del repositorio, antes del commit. Ya están en `/private/`.
- **Los cálculos respaldan el boceto.** Hasta la viga superior, que parecía decorativa, reduce unas 16 veces la flexión del mástil.
- **Calcular el coste por caja cambió la comparación.** El nivel A era la máquina más barata, pero cada caja costaba 50 USD, frente a 35 en una V2 de tres capas con 54 cajas.

### Correcciones al encargo

| Punto de partida | Qué mostró la comprobación |
|---|---|
| Guardar todos los cambios de una vez | En la raíz había una carpeta con diseños del equipo sin ignorar. Ya está en `/private/` |
| Las pequeñas tiendas de BrickLink son un público más | La licencia de V2 no permite obtener ingresos con la máquina sin autorización |
| Las piezas grandes no caben en el surco y resbalan hacia abajo | Vale para marcos y placas anchas. Las vigas largas caben tumbadas y suben, y la goma puede trepar |
| El nivel inferior es para piezas mayores | Sirve para las que llenan pronto una caja. El límite de 80 mm lo ponen los canales C |
| Puede seguir siendo una máquina de mesa | Con cuatro niveles y C1, la boca de carga queda a 1,31 m |
| Un portal de aluminio sencillo basta | Con el alimentador encima hacen falta cuatro apoyos |
| Los equipos de WRO usan LEGO | Desde 2025, su categoría RoboMission admite cualquier material a nivel internacional |
| Hay cuatro niveles pequeños y uno grande | El boceto dibuja cinco compartimentos pequeños para cuatro compuertas. Hay que preguntarlo |

### Errores de la sesión 1 que aparecieron después

Estaban publicados y habían pasado la auditoría, que revisa una muestra.

| Error | Qué hacemos ahora |
|---|---|
| 19 USD de IVA dentro de la columna sin impuestos | Un solo cálculo convierte todas las líneas de la misma forma |
| Un tubo de 41,90 EUR, cuando lo hay por 15,70 | Buscar al menos dos precios para cada compra nueva que pese en el total |
| No dar el coste por caja | Dividir siempre el coste entre lo que la máquina entrega |
| Un paso de hélice de 100 mm, elegido solo para que cupieran las piezas válidas | Comprobar también los casos que deben fallar |

### Errores del ejecutor

Todos se detectaron antes del commit.

| Error | Cómo se detectó | Qué hacemos ahora |
|---|---|---|
| El primer coste de V2 salió 979 USD en lugar de 942, por sumar piezas opcionales | Al compararlo con la cifra de la sesión 1 | Reproducir una cifra conocida antes de calcular otra nueva |
| Tres cifras hechas a mano estaban mal; una era el momento de vuelco, 5,3 en vez de 4,4 N·m | Al repetirlas con un script | Ninguna cifra entra en un documento sin un cálculo repetible |
| Afirmar que solo la placa de V2 usa su firmware sin cambios | Al releer el código: conserva el perfil para dos SKR Pico | Buscar pruebas en contra de toda frase con «único» o «solo» |
| Decir que tres cables se doblan al girar. Giran los tres, pero solo se dobla uno | Al releer la auditoría de la sesión 1 | Copiar el dato de la fuente, no de memoria |
| Etiquetar como leído un rozamiento visto solo en un buscador | Al revisar las etiquetas | Revisarlas una a una antes del commit |
| Proponer un rasero sin decir que también frena piezas válidas altas | Al releer la propuesta | Escribir el precio de cada mejora |
| Escribir que la propuesta de la sesión 1 encarecía cada caja, sin decir frente a qué | Al compararla con las cuatro variantes de V2: solo es más cara que la de 54 cajas | Toda comparación nombra las dos partes |
| La consola quedó otra vez dentro de una carpeta de referencia, sin escribir en ella | Al comprobar el directorio | Empezar cada orden desde la raíz |

### Errores detectados por el orquestador en la auditoría G6

Pendiente.

### Límites: qué necesitó una persona

| Tarea | Por qué no bastó un agente |
|---|---|
| Invertir la cinemática | Ningún agente cuestionó el punto de partida |
| Dudar del precio | Los agentes revisaron las sumas, no si cada compra tenía sentido |
| Elegir el público y qué diseños no se publican | Son decisiones de valores y de confianza |
| Interpretar el boceto | El mástil y el quinto compartimento admiten dos lecturas |

## Métricas por sesión

| Métrica | Sesión 1 | Sesión 2 |
|---|---:|---:|
| Correcciones al encargo | 9 | 8 |
| Errores del ejecutor detectados antes del commit | 7 | 8 |
| Errores detectados por el orquestador después de la entrega | 2 | Pendiente |
| Errores ya publicados que se descubrieron en otra sesión | 4 | — |
| Tareas que solo hizo una persona | 2 (descargar el CAD y elegir el enfoque) | 3 (invertir la cinemática, dudar del precio y elegir el público) |
| Afirmaciones comprobadas en un prototipo | 0 | 0 |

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
