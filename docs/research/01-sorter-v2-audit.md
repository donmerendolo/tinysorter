# 01 · Auditoría técnica y económica de Sorter V2

Fecha: 2026-12-23. Versión auditada: [`sorter-v2` en el commit `767e94b`][v2] (21 de diciembre de 2026).

Este documento describe qué es Sorter V2, cuánto cuesta, qué hay en su CAD y qué partes de su diseño conviene conservar o evitar en `tinysorter`. El análisis de nuestras ideas está en el [documento 02](02-design-principles-and-cost-impact.md).

**Etiquetas de evidencia**

- `[F]`: leído directamente en un archivo o una página.
- `[C]`: calculado por nosotros a partir de esos datos.
- `[E]`: estimación de ingeniería. Se indican los supuestos.

## 1. Lo esencial

- **La parte cara es la fija.** Pasar de 3 capas a 1 solo ahorra unos 79 USD en compras `[C]`. V2 lo dice así: «La torre es la parte barata. La máquina que la rodea es el trabajo» `[F]`.
- **Casi la mitad del plástico solo sujeta.** En una máquina de 1 capa, el 46 % de la masa impresa es estructura pura, el 22 % mezcla estructura y función, y solo el 19 % toca, guía o mueve piezas `[C]`.
- **El núcleo que clasifica bien es pequeño.** Los canales C2, C3 y C4 con sus lámparas son 21 diseños, 68 piezas y 2,1 kg `[C]`.
- **Toda la electricidad que gira existe para abrir compuertas.** Con una sola capa, la compuerta no hace falta.
- **El fallo P0 del estator sigue en el CAD.** Los cuatro taladros de Ø2,40 mm aparecen en el STEP exportado el 23 de diciembre de 2026 `[C]`.
- **El CAD publicado y el catálogo no coinciden del todo.** El catálogo es más fiable para comprar; el CAD, para entender el montaje.

## 2. Qué se revisó

| Entrada | Contenido | Uso |
|---|---|---|
| 6 repositorios de `basicallysource` | 2.638 archivos | Catálogo, documentación, firmware y software |
| 10 archivos `.step` de Onshape | 175,5 MB | Árbol de montaje, cuerpos, medidas y piezas ocultas |
| 107 archivos STL | Todas las piezas de la máquina estándar | Envolventes y camas de impresión |
| 3 DXF y 5 STEP de cajas | Placas planas y cajas | Medidas |

Los 107 STL coinciden uno a uno con el ZIP que publica V2. El catálogo tiene 13 STL vigentes más, todos variantes opcionales: 11 de la carcasa del Orange Pi 5 Pro y 2 de una jaula de cable impresa `[C]`.

Los archivos de terceros no se incluyen en este repositorio. El [README](../../README.md#recrear-el-material-de-referencia) explica cómo recrearlos.

## 3. Cómo funciona V2

```mermaid
flowchart LR
  A["Cubo de carga"] --> C1["C1"] --> C2["C2"] --> C3["C3"] --> C4["C4: foto e identificación"] --> T["Tolva giratoria, con una compuerta por capa"] --> B["12 o 18 cajas por capa"]
```

Un **canal C** es un rotor inclinado dentro de una pared fija, el estator. Al girar, arrastra las piezas hasta una salida. Lo que las separa de una en una (la **singulación**) no es el giro ni la vibración, sino la caída de 80 mm entre un canal y el siguiente `[F]`.

En C4 una cámara fotografía la pieza. Un servicio en línea, Brickognize, la identifica. Un motor orienta la **tolva**, una rampa giratoria, hacia la caja correcta y un servo abre o cierra la compuerta de esa capa `[F]`.

| Dato | Valor | Etiqueta |
|---|---|---|
| Rendimiento sostenido | 5,5 piezas por minuto (PPM) durante 42 minutos; se han citado unas 7 PPM | `[F]` |
| Etapas de separación | 3. V2 dice que 2 probablemente bastan y que la tercera es margen | `[F]` |
| Confianza de singulación con 3 etapas | Más del 99 %, según V2 | `[F]` |
| Consumo medido en la toma | 62,9 W de media y 69,9 W de pico, con los servos sin carga | `[F]` |
| Internet | Imprescindible para clasificar | `[F]` |

Fuentes: [cómo está hecho el sorter][sorter], [singulación][singulation], [variantes][variants], [medida de consumo][kvdd], [Orange Pi][orangepi].

## 4. Tamaño y coste

### Escala

Recuentos del catálogo, con cajas de tercio (18 por capa) y sin contar las cajas en los impresos `[C]`:

| Capas | Impresiones | Filamento y horas | Tornillos | Insertos | Tuercas en T | Perfil 2020 | Piezas en total | Placa y cubo, desde el suelo |
|---:|---:|---|---:|---:|---:|---|---:|---|
| 1 | 263 | 10,6 kg · 351 h | 449 | 115 | 92 | 45 cortes, 10,9 m | 1.155 | 0,63 m y 1,13 m |
| 2 | 329 | 12,9 kg · 434 h | 562 | 156 | 116 | 63 cortes, 14,7 m | 1.423 | 0,79 m y 1,29 m |
| 3 | 395 | 15,2 kg · 518 h | 675 | 197 | 140 | 81 cortes, 18,5 m | 1.691 | 0,95 m y 1,45 m |
| 5 | 527 | 19,8 kg · 686 h | 901 | 279 | 188 | 117 cortes, 26,0 m | 2.227 | 1,27 m y 1,77 m |

- Las 18 cajas de tercio añaden 2,1 kg y 61 h por capa. Las 12 de media, 2,1 kg y 55 h `[C]`.
- Las horas son un mínimo. V2 avisa de que un montaje real tarda cerca del doble en imprimir `[F]`.
- Una máquina de 1 capa usa 101 diseños impresos distintos y 18 medidas de tornillo `[C]`.

### Coste de una máquina de 1 capa

V2 declara **entre 1.400 y 1.700 USD** en piezas y filamento, a precios de Estados Unidos de septiembre de 2026 y sin impresora. Cada capa adicional cuesta entre 100 y 150 USD `[F]`.

Reconstruimos esa cifra con el catálogo, comprando paquetes enteros al proveedor más barato de Estados Unidos. Cuatro grupos no tienen precio en el catálogo y los estimamos:

| Partida | USD | Etiqueta |
|---|---:|---|
| Tornillería: 26 referencias entre tornillos, insertos, tuercas y arandelas | 219 | `[C]` |
| Cableado, LED y conectores | 170 | `[C]` |
| Cámaras: 1 IMX415 4K y 2 OV9732 (paquete de 3) | 119 | `[C]` |
| Accesorios del ordenador: hub USB, WiFi, microSD y ventilador | 106 | `[C]` |
| Motores | 93 | `[C]` |
| Rodamientos, con 2 platos giratorios (Lazy Susan) | 73 | `[C]` |
| Ruedas y sus conectores | 60 | `[C]` |
| Pico, drivers y ventilador | 47 | `[C]` |
| Fuente, toma con fusible y cable de red | 45 | `[C]` |
| Polea | 10 | `[C]` |
| *Subtotal con precio en el catálogo* | *942* | `[C]` |
| Filamento: 11 bobinas a 16,99 USD | 187 | `[C]` |
| Orange Pi 5 | 150 | `[E]` |
| Perfil 2020 cortado y placa superior | 155 | `[E]` |
| Placas propias de V2 (control y adaptador de capa) | 100 | `[E]` |
| **Total reconstruido** | **1.534** | `[C]` 74 %, `[E]` 26 % |

El total cae dentro del rango de V2, así que lo usamos como referencia para comparar. Con los precios europeos del catálogo salen **1.689 EUR** `[C]` + `[E]`. Donde falta el precio en euros convertimos el de dólares con el [cambio del BCE](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml) del 23 de diciembre de 2026 (1 EUR = 1,0678 USD) y sumamos un 21 % de IVA.

El Orange Pi 5 no estaba disponible en Amazon Estados Unidos el 26 de septiembre de 2026 y costaba 245 EUR en Europa `[F]`. Los 150 USD son la cifra que cita la documentación de V2.

### El sobrecoste de los paquetes

En las partidas que se venden por paquetes se compran 932 USD y se usan 614 USD. En tornillería la diferencia es mayor: se compran 219 USD y se usan 68 USD `[C]`.

- Quitar unos pocos tornillos no ahorra nada. Lo que ahorra es **eliminar medidas enteras**.
- Si tres equipos compran juntos, los 942 USD bajan a 679 USD por máquina `[C]`.

Fuentes: [primeros pasos][getting-started], [tamaño del proyecto][hw-index], [catálogo generado][catalog].

## 5. Inventario de los archivos STEP

Los diez archivos se exportaron a mano el 23 de diciembre de 2026, entre las 20:54 y las 21:03 UTC. Todos usan el esquema AP242 `[F]`.

«Instancia» es una pieza colocada dentro de un conjunto. «Cuerpo» es un sólido o una superficie. Algunos cuerpos cuelgan directamente de un subconjunto, sin instancia propia, así que **contar solo instancias da un inventario incompleto**.

| Archivo | Normal | Con ocultos | Productos | Instancias | Cuerpos colocados |
|---|---:|---:|---|---|---|
| `0001_Main` | 49,8 MB | 50,4 MB | 209 → 210 | 1.881 → 1.891 | 2.553 → 2.566 |
| `000_distribution_system_reference_assembly` | 12,7 MB | 12,6 MB | 102 → 103 | 547 → 551 | 1.273 → 1.276 |
| `000_interface_layer_assembly` | 13,9 MB | 13,9 MB | 27 = 27 | 252 = 252 | 452 = 452 |
| `01_c_channel` | 0,13 MB | 21,0 MB | 2 → 281 | No es un conjunto | 1 → 280 sólidos |
| `Orange Pi 5 Pro housing` | 1,0 MB | — | Carcasa e insertos | — | 20 |
| `Chute stepper support block` | 0,02 MB | — | 1 | — | 1 |

### Qué estaba oculto en cada par `[C]`

| Archivo | Contenido oculto |
|---|---|
| `0001_Main` | 10 repeticiones de piezas ya visibles: 2 embudos, 3 cajas de media, 4 soportes de esquina internos y 1 soporte a perfil. Además, 3 cuerpos sueltos: la base del plato giratorio inferior, la abrazadera del cable plano y su carcasa |
| `000_distribution_system…` | 2 soportes de 90° y el cuerpo de un segundo servo. El archivo con ocultos pesa *menos*: el tamaño no indica cuánto contenido hay |
| `000_interface_layer_assembly` | Nada. Los dos archivos se diferencian en 2 bytes |
| `01_c_channel` | Casi todo, como se explica a continuación |

### Por qué `01_c_channel.step` ocupa 133 KB

El archivo procede de un *Part Studio*, el espacio de Onshape donde se modelan piezas. En la vista normal solo están visibles una tapa de carga (`Bulk Cap B`) y una curva. **El estator, los rotores y los engranajes están ocultos, así que el archivo normal no contiene el núcleo de singulación** `[C]`.

La versión con ocultos trae 281 productos:

- 209 se llaman `B0468` y son el CAD importado de una cámara comercial.
- El resto incluye las piezas vigentes: estator, rotores facetado y con aletas, engranajes, soporte de motor y guías de salida.
- También hay material descartado: un estator inclinado, patas y pies antiguos, postes de luz, marcadores ArUco y varias cámaras de prueba.

Quien trabaje con el canal C debe usar siempre la exportación con ocultos y comprobar en el catálogo qué piezas siguen vigentes.

El conjunto de distribución es de una **generación anterior**: tiene dos capas, cada una con las dos variantes de servo, y ruedas con rodamientos que V2 ya abandonó `[C]`.

## 6. Diferencias entre el CAD y el catálogo

El conjunto principal del CAD tiene 4 capas: 2 de tercio y 2 de media. Coincide con el catálogo en lo principal: 4 estatores, 4 núcleos de tolva, 60 soportes de 90°, caídas de 80,0 mm entre canales y 160,0 mm por capa `[C]`. Estas son las diferencias que importan:

| Elemento | CAD del 23-12-2026 | Catálogo | Consecuencia |
|---|---|---|---|
| Tapa de carga | 251,2 mm de alto | 244,2 mm (v2, desde agosto) | El CAD conserva la versión anterior. El borde queda 512 mm sobre la placa, no 502 |
| Rotor con aletas de C4 | Centro relleno | v1, con tapa central aparte | El CAD va por delante |
| Placa superior | 672 × 764 × 9 mm | 672 × 770 × 10 mm | Hay que medir antes de cortar |
| Altura del suelo a la placa, 4 capas | 1.087 mm | 1.110 mm | Las ruedas del CAD son solo de referencia |
| Arandelas M5 | 102 | 6 | El catálogo pide muchas menos |
| Tuercas M3 | 16, cuatro por tolva | 1 | Restos de otra versión |
| Placas de la jaula de cable | Impresas | Cortadas con láser, 325 × 375 × 3 mm | Son variantes distintas |
| Tornillos de varias uniones | M4×15, M3×14, M5×35 allen | M4×16, M3×16, M5×35 avellanado | Hay que comprar según el catálogo |

El CAD no modela toda la tornillería. Tiene 213 tornillos M5×16 donde el catálogo cuenta 377, así que un número menor en el CAD no es un error por sí mismo `[C]`. El propio repositorio avisa: «El CAD no está terminado» `[F]`.

## 7. Qué cabe en cada impresora

Medimos la envolvente de los 107 STL girando cada pieza sobre la cama. La orientación modelada por V2 es la de impresión. Suponemos una altura útil de 180, 250 y 256 mm `[C]`.

| Cama | Máquina de 1 capa: 101 diseños, 263 piezas | Cajas de tercio | Cajas de media |
|---|---|---|---|
| 180 × 180 mm | **No caben 17 diseños**: 41 piezas, 5,2 kg, 130 h. Otro cabe solo si se cambia de orientación | Solo de pie | No caben |
| 220 × 220 mm | **No caben 9 diseños** en su orientación: 17 piezas, 2,8 kg, 67 h | Caben | Solo reorientadas |
| 256 × 256 mm | Cabe todo | Caben | Caben |

En 220 mm, ocho de los nueve diseños cabrían de canto o en diagonal. No es práctico: son discos grandes que necesitarían muchos soportes. La tapa de carga no cabe de ninguna forma.

| Pieza que no cabe en 220 mm | Medidas (mm) | Cantidad | ¿Sigue en `tinysorter`? |
|---|---|---:|---|
| **Estator** | Ø240 × 69 | 4 | **Sí, 2 o 3** |
| **Soporte del motor NEMA 17** | 211 × 256 × 35 (228 al girarlo) | 4 | Sí, pero se puede rediseñar sin afectar a la singulación |
| Tapa de carga | 247 × 247 × 244 | 1 | Solo si se conserva C1 |
| Guía de colocación | 249 × 233 × 28 | 3 | No, la sustituyen plantillas en madera |
| Base del plato giratorio inferior | Ø250 × 25 | 1 | No |
| Engranaje partido 1 | Ø244 × 10 | 1 | No |
| Engranaje partido 3 | Ø225 × 95 | 1 | No |
| Sección fija superior | Ø230 × 35 | 1 | No |
| Carcasa trasera de la fuente | 225 × 162 × 55 | 1 | No |

En 180 mm tampoco caben los rotores (Ø205), los engranajes de salida (Ø198) ni el núcleo de la tolva (218 mm). Es decir, **una impresora de 180 mm no puede fabricar el núcleo de singulación**.

Hay un conflicto real entre dos de nuestras ideas: no tocar el canal C y diseñar para camas de 220 mm. El estator mide 240 mm. Hay que encargarlo a quien tenga una cama de 256 mm o partirlo en dos, lo que cambia una geometría probada.

## 8. Dónde se mezclan estructura y función

Una pieza **acoplada** sujeta la máquina y, a la vez, hace que funcione. Es cara de cambiar: ajustar la función obliga a rehacer la estructura.

Reparto de la masa impresa, 1 capa `[C]`:

| Papel | Diseños | Piezas | Masa | Horas |
|---|---:|---:|---:|---:|
| Solo estructura | 22 | 128 | 4,9 kg (46 %) | 178 |
| Estructura y función a la vez | 21 | 29 | 2,3 kg (22 %) | 60 |
| Solo función | 24 | 36 | 2,0 kg (19 %) | 53 |
| Carcasas de electrónica | 22 | 23 | 0,8 kg (7 %) | 28 |
| Óptica: cámara y lámpara | 12 | 47 | 0,7 kg (6 %) | 32 |

En una máquina de 5 capas, la estructura pura sube al 57 %.

| Pieza acoplada | Masa | Qué sujeta | Qué función cumple |
|---|---:|---|---|
| Estator (×4) | 176 g | Motor, patas, lámpara y tapa de carga | Pared por la que se desliza la pieza y asiento del rodamiento. Aquí está el fallo P0 |
| Tapa de carga | 620 g | El peso de todo el LEGO, que descarga en la cola de milano del estator | Depósito de entrada |
| Lámpara de cámara (×3) | 210 g | Cuelga del estator | Fija el encuadre y la luz: si el estator se mueve, se pierde la calibración |
| Núcleo de tolva | 235 g | Compuerta, servo, embudo, placa y todas las tolvas de abajo, con 21 insertos | Conduce la pieza |
| Engranaje partido 3 | 213 g | Toda la pila de tolvas | Corona de arrastre y centrado del rodamiento |
| Interfaz superior completa | 3,1 kg | La placa superior y todo el alimentador, sobre seis soportes de plástico con insertos | Accionamiento de la tolva, final de carrera y jaula del cable |
| Nudos del marco hexagonal | 1,1 kg por marco | La torre | Es el apoyo sobre el que se colocan las cajas |
| Montajes del plato inferior | 441 g | Peso axial de la pila | Centrado y giro |
| Carcasa de la fuente | 207 g | La fuente | Aislamiento de la tensión de red |

V2 ya separó algunas cosas, y con buen resultado: la placa superior es de contrachapado, los retenedores de las cajas son opcionales y C1 se apoya en perfil de aluminio porque «las patas impresas se tambaleaban con esa carga». Después, dos constructores probaron patas impresas más largas y las dieron por estables `[F]`.

**Un argumento en contra que hay que tener presente:** los primeros marcos de V2 eran de contrachapado. Se abandonaron porque el material varía, es difícil de conseguir igual en todas partes, es más débil, exige una CNC grande y se comba `[F]`. Volver a la madera solo tiene sentido con cortes rectos y sin que ninguna medida crítica dependa de su espesor.

Fuentes: [piezas impresas][printed-parts], [variantes][variants], [catálogo generado][catalog].

## 9. Partes móviles montadas sobre partes móviles

El alimentador está limpio: cada rotor gira sobre un estator fijo. Las lámparas y las cámaras tampoco se mueven. **Todas las infracciones están en la torre**, sobre la pila de tolvas que gira:

| # | Qué viaja sobre la tolva | Consecuencia documentada por V2 | Etiqueta |
|---:|---|---|---|
| 1 | Un servo MG995 por capa, con su brazo y un soporte de 4 piezas | Los primeros servos, de 9 g, se calaban con el peso de la compuerta | `[F]` |
| 2 | La compuerta, con 2 rodamientos 6704 | Un módulo de 12 impresiones por capa, con ajuste manual del ángulo | `[F]` `[C]` |
| 3 | Una placa adaptadora por capa | Conectar J4 en vez de J3 deja esa placa sin señal y «cada capa por debajo mueve la compuerta equivocada» | `[F]` |
| 4 | Un cable plano entre tolvas (`RIB2`) | Los conectores quedan «difíciles de alcanzar» dentro de la torre | `[F]` |
| 5 | Un cable plano de 1,2 a 1,5 m hasta la placa de control (`RIB1`) | Se flexiona en cada giro. Necesita jaula y abrazadera | `[F]` |
| 6 | El embudo, sujeto con guías flexibles | Se coloca con la torre ya montada | `[F]` |

Y tiene efectos en cadena:

- **La tolva no puede dar la vuelta completa.** Hay un tope a 350° porque un giro continuo rompería el cable `[F]`.
- **La tolva sube y baja cerca de 1 mm por vuelta.** Es la altura de un diente, así que hubo que añadir un engranaje loco para no perder el contacto `[F]`.
- **No hay prueba por módulos.** Las tolvas se colocan dentro de la torre cerrada y «nada es ajustable una vez apilada» `[F]`.
- **El motor crece.** El NEMA 23 se eligió pensando en diez capas y una vuelta en menos de 3 segundos `[F]`.

Fuentes: [servos y placas][servos], [motores][motors], [cómo está hecho el sorter][sorter], [apilado de capas][stacking].

## 10. Fallos y cambios pendientes

`parts.json` registra 19 cambios, de los que 9 están terminados `[F]`. Los abiertos son:

| Prioridad | Identificador | Problema | Qué supone para nosotros |
|---|---|---|---|
| **P0** | `open-stator-bracket-holes` ([#405](https://github.com/basicallysource/sorter-v2/issues/405)) | Los 4 taladros que fijan el motor al estator miden Ø2,40 mm. El núcleo de una rosca M3 mide 2,459 mm, así que el tornillo patina o raja el plástico. Los demás taladros M3 del conjunto son de Ø2,80 | Nos afecta. Se arregla repasando los 4 taladros con una broca de 2,8 mm antes de montar `[E]` |
| **P1** | `orange-pi-base-corner-insert-access` ([#1162](https://github.com/basicallysource/sorter-v2/issues/1162)) | Un inserto queda a 3,4 mm de dos paredes de 31 mm y el soldador no entra recto | No nos afecta si el ordenador es un portátil |
| P2 | `snap-on-bin-retainers` | Cada retenedor lleva 2 tornillos, 2 tuercas y 2 arandelas; un clip evitaría unas 200 piezas | Desaparece con vasos o cajas de cartón |
| P2 | `top-plate-for-layout-guides` ([#1072](https://github.com/basicallysource/sorter-v2/issues/1072)) | La placa superior no tiene taladros para colocar los canales | Nuestra placa debe llevarlos desde el principio |
| P2 | `retain-nema23-motor-mounting-screws` ([#411](https://github.com/basicallysource/sorter-v2/issues/411)) | Los tornillos del motor de la tolva se aflojan solos. Lo vio una máquina con más de 280.000 piezas clasificadas | Hay que diseñar uniones que no dependan solo de la fricción |
| P3 | `improve-interface-bracket-design` | Soporte voluminoso y difícil de atornillar | Desaparece |
| P3 | `upgrade-interface-lazy-susan-fasteners` | V2 quiere pasar esas uniones de M4 a M5 | Respalda usar solo M3 y M5 |
| P3 | `split-top-plate-puzzle` | Partir la placa superior en piezas menores | Interesante para transportar la máquina |
| P3 | `count-bins-and-funnels-in-the-tree` | El árbol del catálogo no cuenta cajas ni embudos | Solo afecta a los recuentos |
| P4 | `retain-interface-spacer` | Un separador se cae del perfil | Desaparece |

La guía `install-bins.md` (septiembre de 2026) sigue advirtiendo sobre la incidencia [#1137](https://github.com/basicallysource/sorter-v2/issues/1137) —la caja de cartón de tercio trasera derecha sin pared frontal—, aunque `foldable-bin-generator` ya reexportó `bin_third_right.step` el 28 de octubre de 2026 (`6b52c71`) para corregirla; conviene verificarla antes de cortar `[F]`.

Un fallo ya resuelto que conviene recordar: **en C4 no se monta la guía de salida**, porque choca con las aletas del rotor `[F]`.

Fuente: [`parts.json`][partsjson].

## 11. Ideas que V2 ya descartó

Evitan que repitamos experimentos. Los motivos proceden de la [sección de ideas abandonadas][abandoned] `[F]`; la última columna es nuestra.

| Idea | Por qué se abandonó | Qué aprendemos |
|---|---|---|
| Plataforma giratoria con cámara cerrada | Se atascaba y la cámara inferior veía mal; un cuarto canal C hacía lo mismo con menos piezas | Reutilizar un módulo probado gana a uno especializado |
| Fotografiar la pieza en varios canales | Las fotos en caída salían borrosas y los relevos entre cámaras mezclaban piezas | Una sola cámara de identificación basta |
| Reconocer piezas comparando «huellas» de imagen | Una foto mala estropeaba toda una clase | No entrenar modelos propios al principio |
| Color con aprendizaje automático | Cambiaba con la luz de cada sala | Conservar la tarjeta de color |
| Disposición lineal con cinta y cajas basculantes | Más ampliable, pero con correas que ajustar | Un motor que orienta una tolva es más simple |
| Ruedas locas al pie de la pila | Desgastaban la pista y se aflojaban | Cuidado con los rodillos del trómel: hay que ensayar su desgaste |
| Placas sueltas atornilladas al perfil, y caja de fuente de tres placas | Las sustituyeron carcasas cerradas; la tapa de la fuente no quedaba firme | Usar una fuente externa certificada |
| Firmata | Codificación poco fiable y proyecto parado | Conservar el protocolo propio de V2 |
| Marcadores ArUco | La luz los borraba y la detección temblaba | Zonas dibujadas a mano sobre la imagen |
| Disco en espiral y mesa plana giratoria | Los grupos seguían juntos. **Los prototipos pequeños engañaban** | El trómel debe ensayarse a escala real |
| Canal en V con vibración | Separaba bien, pero era ruidoso | El ruido puede descartar una idea que funciona |
| Alimentador de escalones | No servía para toda la variedad de piezas | Vale para carga a granel, no para singular |
| Rotor redondo | Tocaba las piezas largas en un solo punto | Mantener las facetas |
| Cinco canales | La mejora se detenía hacia el tercero | No añadir etapas |
| Postes de luz y soporte de cámaras elevado | Soldaduras y ajustes; la lámpara de cámara los unificó | Conservar la lámpara |
| Pies y patas impresos apilados | Inestables | Llevar las cargas a la estructura plana |
| Compuerta anterior, en el lado opuesto | Caían piezas en capas equivocadas y el servo trabajaba más | Con una sola capa no hay compuerta |

En las primeras pruebas de caída, el 78 % de las piezas acabó en su sitio: 54 de 69 lanzamientos. Con paredes más altas y una solapa blanda, 20 de 20 `[F]`. **V2 no tiene datos de la geometría actual**, así que habrá que medir la nuestra.

## 12. El concepto `floating-chute-stack`

Es una propuesta publicada en la documentación de V2 (versión 0.1, 10 de octubre de 2026) y firmada por soran82. **Nadie la ha construido** `[F]`. Persigue lo mismo que nosotros: que nada eléctrico gire.

| Propuesta | Ventaja | Riesgo según su autor | ¿Nos sirve? |
|---|---|---|---|
| Cada capa es un módulo que se monta y prueba en la mesa | Se cambia una capa sin desmontar la torre | Bajo | Sí, desde el primer diseño |
| Apoyo en dos puntos: uno axial abajo y uno radial arriba | No hay que alinear un rodamiento por capa | Bajo | Solo con varias capas |
| Unión cónica hexagonal entre tolvas, con el motor abajo | El peso elimina la holgura | Bajo o medio | El motor abajo, sí; la unión, solo con varias capas |
| **Actuador fijo al bastidor**, que empuja una palanca de la compuerta | Ningún cable gira | **Alto**: hay poco espacio | Solo para 2 capas |

El punto débil está bien descrito: la palanca recorre entre 18 y 21 mm y el hueco libre entre embudos es de unos 20 mm `[F]`. Hay que comprobarlo en CAD antes de prometer dos capas.

**Una simplificación que el concepto no recoge** `[C]`: en V2, una compuerta cerrada desvía la pieza a su capa y una abierta la deja pasar. La capa más baja puede desviar siempre. Por tanto, *N* capas necesitan *N* − 1 compuertas: **una capa, ninguna; dos capas, una**. A cambio se pierde la bandeja de descarte del fondo, y su papel tiene que asumirlo una caja.

Fuente: [`floating-chute-stack`][floating].

## 13. Qué conservar y qué no

| Conservar | Sustituir | Descartar |
|---|---|---|
| Rotores, estatores y caídas de 80 mm | Marco de perfil y nudos impresos, por tablero plano | Compuerta, servo, placa por capa y cables planos, con 1 capa |
| Lámpara de cámara | Orange Pi, por un ordenador existente | Jaula y abrazadera de cable |
| Tolva a 30° o más | Placa de control propia, por una SKR Pico | Interfaz superior de 3,1 kg |
| Homing con final de carrera | Fuente abierta de 350 W, por una externa de 120 W | NEMA 23 y su tren de engranajes |
| Firmware, protocolo y detección de V2 | Cajas impresas, por cartón o vasos | Ruedas |

## 14. Límites de esta auditoría

- **No se ha construido ni ensayado nada.** Todo procede de archivos, documentación y cálculo.
- El reparto entre estructura y función es un criterio nuestro, pieza por pieza. Otra persona podría clasificar de otro modo algunas de las 101.
- Los pesos y las horas son los del catálogo: PLA, 15 % de relleno y una Bambu Lab A1. En PETG o ASA cambian.
- Los precios son de septiembre y octubre de 2026 y no incluyen envío.
- La jerarquía del CAD refleja el estado del 23 de diciembre de 2026. Los documentos siguen cambiando.

[v2]: https://github.com/basicallysource/sorter-v2/tree/767e94b1789fe7e40f5cbba011f35b667406f727
[sorter]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/sorter.md
[singulation]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/c-channel-singulation/index.md
[variants]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/variants.md
[kvdd]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/notes/kvdd.md
[orangepi]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/orange-pi.md
[getting-started]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/getting-started.md
[hw-index]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/index.md
[catalog]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/src/lib/data/catalog.generated.json
[partsjson]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/catalog/parts.json
[printed-parts]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[servos]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/servos.md
[motors]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/motors.md
[stacking]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/distribution/stacking-the-layers.md
[abandoned]: https://github.com/basicallysource/sorter-v2/tree/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/abandoned-ideas
[floating]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/concepts/floating-chute-stack.md
