# 02 · Principios de diseño e impacto en coste

Fecha: 2026-12-23. Parte de los datos de la [auditoría de Sorter V2](01-sorter-v2-audit.md).

Este documento evalúa siete ideas para una máquina pensada para equipos de FIRST LEGO League (FLL). De cada una se indica qué ahorra, qué arriesga y si conviene adoptarla.

**Etiquetas de evidencia**

- `[F]`: leído directamente en un archivo o una página.
- `[C]`: calculado por nosotros a partir de esos datos.
- `[E]`: estimación de ingeniería. Se indican los supuestos.

Los importes en USD no llevan impuestos. Los importes en EUR incluyen IVA cuando el precio de origen lo incluye.

## 1. Resultado

| Idea | Veredicto | Motivo principal |
|---|---|---|
| 1. Separar función y estructura | **Adoptar** | Elimina 3,9 kg y 137 h de impresión |
| 2. Menos cosas que se mueven | **Adoptar: 1 capa y 0 servos** | Desaparecen compuerta, servo, placa por capa, cables planos y jaula |
| 3. Nada móvil sobre algo móvil | **Adoptar como norma** | Cada módulo se puede probar en la mesa |
| 4. No tocar el núcleo de canales C | **Adoptar para C2–C4** | Es lo único probado con miles de piezas |
| 5. Trómel con hélice interior | **Prototipar antes del CAD** | Baja la boca de carga unos 40 cm. No ahorra dinero ni, por sí solo, un motor |
| 6. Más pequeño | **Adoptar, con una excepción** | El estator de 240 mm no cabe en camas de 220 mm |
| 7. Piezas simples y baratas | **Adoptar** | Es donde está el mayor ahorro |

Coste estimado de los materiales, sin impresora, herramientas ni envío. V2 incluye su Orange Pi; A, B y C suponen que el equipo ya tiene un portátil:

| | V2, 1 capa | A · Lite | B · Core | C · 2 capas |
|---|---:|---:|---:|---:|
| USD | 1.534 | **601** | **732** | **904** |
| EUR | 1.689 | **647** | **782** | **953** |
| Diferencia | — | −61 % | −52 % | −41 % |

Son estimaciones con un margen de ±20 % `[E]`. El detalle está en la [sección 7](#7-listas-de-materiales-comparadas).

## 2. Para quién diseñamos

V2 está pensado para clasificar mucho volumen, como lo haría quien vende piezas sueltas en BrickLink. Admite hasta diez capas, lleva su propio ordenador y trabaja a granel `[F]`. Un equipo de FLL necesita otra cosa:

| | Venta de piezas en BrickLink | Equipo de FLL o club escolar |
|---|---|---|
| Objetivo | Separar miles de referencias y colores | Devolver cada pieza a su compartimento |
| Volumen | Decenas de miles de piezas | Uno o varios sets de unas 500 piezas |
| Cajas útiles | 54 con 3 capas, 90 con 5 | 12 por pasada; 24 si hace falta |
| Altura de carga | 1,45 m con 3 capas; 1,77 m con 5 | Al alcance de una persona de 9 a 16 años |
| Ordenador | Dedicado, siempre encendido | El portátil del equipo |
| Quién la mantiene | Un aficionado con experiencia | Estudiantes, con un adulto |
| Espacio | Un taller | Un aula compartida: hay que poder guardarla |

### Un cambio importante en FLL

La temporada 2026–2027, BIOGLOW, será **la última de FIRST LEGO League** `[F]`. FIRST anunció nuevos programas para 2027–2028, compatibles con los sets SPIKE hasta 2028–2029. LEGO Education organizará su propia competición. Los productos SPIKE se retiraron de la venta el 30 de junio de 2026.

Para `tinysorter` tiene dos lecturas:

- Los sets ya no se reponen con facilidad, así que **mantenerlos completos vale más que antes**.
- El público puede reducirse. Conviene definirlo como «equipos de FLL, sus sucesores y robótica escolar con LEGO», no solo como FLL.

Fuentes: [FIRST LEGO League](https://www.firstinspires.org/programs/fll/), [programas K-8 de FIRST](https://www.firstinspires.org/programs/k-8), [LEGO Education](https://education.lego.com/en-us/first-lego-league/partnership-update/).

### Cuánto tardaría con un set

De un set SPIKE Prime, unas 490 piezas pueden pasar por la máquina ([sección 3](#3-qué-piezas-de-un-set-fll-admite)). A 4 piezas por minuto (PPM) son 2 horas; a 5,5 PPM, hora y media; a 7 PPM, 1 hora y 10 minutos `[C]`.

Un equipo ordenando a mano puede ser más rápido `[E]`. La máquina aporta otra cosa: trabaja sin supervisión constante, no se cansa y es un proyecto educativo en sí misma. **No debemos venderla como un ahorro de tiempo sin haberlo medido.**

## 3. Qué piezas de un set FLL admite

V2 acepta piezas de hasta **80 mm en cualquier dirección**. El embudo de media (12 cajas) está pensado para piezas de 64 mm de ancho y el de tercio (18 cajas) para 48 mm `[F]`. El software usa como límite 80 mm con 12 cajas y 50 mm con 18; por encima, descarta la pieza `[F]`.

Contrastamos ese límite con el [inventario del set SPIKE Prime 45678](https://brickset.com/inventories/45678-1). Lista 557 piezas de 98 diseños; LEGO declara 528. Un módulo Technic (M) mide 8 mm `[C]`:

| Dimensión mayor | Piezas | Ejemplos | ¿Pasa por la máquina? |
|---|---:|---|---|
| Hasta 48 mm | 434 (78 %) | Pasadores, casquillos, engranajes, ejes cortos, ladrillos | Sí |
| De 49 a 80 mm | 64 (11 %) | Vigas 7M y 9M, ejes 7M a 9M, vigas en ángulo, marco 5×7 | **Sí, con 12 cajas.** Con 18, V2 las descarta. Se exceptúan 8 ruedas de Ø56 |
| Más de 80 mm | 32 (6 %) | Vigas 11M (88 mm), 13M (104) y 15M (120); eje 11M; marcos 7×11 y 11×15; panel 11×19; placa 2×16 | **No.** Se guardan a mano |
| Nunca, por material o tipo | 27 (5 %) | Neumáticos, correas, mangueras, amortiguadores, bola, motores, sensores, hub, batería y cable | **No.** Se apartan antes |

Conclusiones:

- **El 88 % del set, 490 piezas, puede pasar por la máquina** `[C]`. Las 67 restantes son las más grandes y las más fáciles de reconocer a simple vista.
- **Hay que usar 12 cajas, no 18.** Con 18 se perderían las vigas y los ejes medianos.
- **Hay 16 piezas de 72 mm en zona dudosa**: vigas 9M, ejes 9M y vigas dobles en ángulo. El software de V2 las admite con 12 cajas, pero su documentación recomienda no pasar de 64 mm en ese embudo `[F]`. Hay que ensayarlas.
- **La goma es el mayor riesgo.** Un neumático se frena contra la pared fija del canal y no cae solo. V2 lo describe como «la forma más repetida en que se para una máquina» `[F]`.
- Las 8 ruedas de Ø56 parecen llevar la goma moldeada en la llanta. Hay que confirmarlo con el set en la mano `[E]`.
- **Las piezas unidas no se identifican.** Un pasador metido en una viga se ve como un solo objeto.

No hemos auditado los sets EV3 ni los modelos de misión de Challenge. Se les aplica la misma regla de 80 mm.

### Reparto propuesto con 12 cajas

Once categorías y una caja de revisión cubren las 490 piezas que pueden pasar `[C]`:

| Caja | Contenido | Piezas |
|---:|---|---:|
| 1 | Pasadores | 191 |
| 2 | Ladrillos, placas y azulejos | 66 |
| 3 | Bloques cruzados y conectores | 63 |
| 4 | Ejes cortos | 32 |
| 5 | Vigas en ángulo y en T | 29 |
| 6 | Casquillos, juntas y engranajes | 27 |
| 7 | Ejes largos y bielas | 21 |
| 8 | Marcos y paneles pequeños | 20 |
| 9 | Vigas cortas | 13 |
| 10 | Vigas medianas | 12 |
| 11 | Llantas sin goma | 5 |
| 12 | **Revisar a mano**: minifiguras, varios y todo lo no identificado | 11 o más |

Los pasadores son el 39 % de las piezas. Una **segunda pasada solo con la caja 1** los separa por tipo en unos 48 minutos a 4 PPM. Así se llega a más de 20 categorías con una sola capa y sin ningún servo.

### Preparación antes de cargar

1. Guardar aparte la electrónica y los cables.
2. Retirar toda la goma: neumáticos, correas, mangueras y amortiguadores.
3. Separar las piezas que estén unidas.
4. Comprobar las piezas dudosas con una **plantilla de 80 mm**. Vale una bandeja con ese hueco interior o un eje 10L, que mide justo 80 mm.
5. Cargar como máximo 1 kg cada vez `[E]`.

Fuentes: [preparar el LEGO][preparing], [cajas y límites en el software][binlayout].

## 4. Las siete ideas

### Efecto de cada idea sobre una V2 de 1 capa

Se quitan los elementos del árbol de piezas y se recalcula la compra con paquetes enteros `[C]`. El neto suma lo que los sustituye y las partidas sin precio `[E]`.

| Idea | Qué se elimina de V2 | USD | EUR | kg | Horas | Impresiones | Tornillos | Neto con sustitutos |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Marco y patas impresos, ruedas y conectores | −78 | −32 ¹ | −3,9 | −137 | −90 | −102 | ≈ −190 USD |
| 2 y 3 | Compuerta, servo, placa de capa, cables planos, jaula y abrazadera | −88 | −58 | −0,3 | −14 | −21 | −32 | ≈ −110 USD |
| 4 | Nada en C2–C4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 5 | C1 y su tapa de carga; entra el trómel | −11 | −16 | −1,2 | −29 | −11 | −14 | **≈ +45 USD** |
| 6 | Pasar de 3 capas a 1 | −79 | −98 | −4,6 | −167 | −132 | −226 | — |
| 6 | Cajas impresas; entran vasos o cartón | 0 | 0 | −2,1 | −61 | −18 | 0 | ≈ −25 USD |
| 7 | Orange Pi, su carcasa y accesorios | −115 | −333 ² | −0,2 | −8 | −12 | −22 | ≈ −245 USD |
| 7 | Placa de control y su carcasa | −65 | −95 | −0,2 | −8 | −6 | −16 | ≈ −100 USD |
| 7 | Fuente abierta y su carcasa | −63 | −56 | −0,4 | −12 | −5 | −16 | ≈ −10 USD |
| 7 | NEMA 23 y sus engranajes | −43 | −39 | −0,1 | −3 | −5 | −15 | ≈ −20 USD |

¹ El catálogo no da precio en euros para las ruedas. ² Incluye los 245 EUR del Orange Pi, que en dólares no tiene precio.

**Las filas no se pueden sumar.** Varias comparten tornillos y paquetes. El único total válido es el de las listas de la sección 7.

### Idea 1. Lo que funciona no es lo que sujeta

**Regla.** Las cargas van por material plano, rígido y barato. Solo se imprime lo que toca, guía, mueve o coloca piezas con precisión. Las piezas impresas son pequeñas y se cambian sin desmontar la estructura.

En V2, el 46 % de la masa impresa es estructura pura y otro 22 % mezcla las dos cosas `[C]`.

- **Montaje.** Una base y una placa superior de contrachapado o MDF de 10 mm, unidas por laterales rectos. Desaparecen 39 de los 45 cortes de perfil y 54 tuercas en T `[C]`.
- **Mantenimiento.** Cambiar un canal no afloja el marco. Las piezas se fijan con dos o tres tornillos y topes de posición.
- **Riesgos.** V2 empezó con marcos de contrachapado y los abandonó: el material varía, es más débil, se comba y exigía una CNC grande `[F]`. Lo evitamos con cortes rectos que hace cualquier tienda, uniones con holgura ajustable y ninguna medida crítica que dependa del espesor del tablero. Hay que sellar los cantos contra la humedad.
- **Excepción.** El estator seguirá sujetando su motor y su lámpara, porque la idea 4 pide no tocarlo.
- **Veredicto.** Adoptar. Quien tenga perfil 2020 puede usarlo: la regla es separar funciones, no el material.

### Idea 2. Reducir lo que se mueve

**Con una capa no hace falta ninguna compuerta.** La compuerta de V2 decide si la pieza se queda en una capa o sigue bajando. Si no hay más capas, una tolva de inclinación fija que gira hacia la caja correcta hace el mismo trabajo.

Desaparecen a la vez el servo, la compuerta y sus rodamientos, la placa adaptadora, `RIB1`, `RIB2`, la jaula y la abrazadera. También desaparece la razón del tope a 350°: ya no hay cable que romper. Además:

- El motor de la tolva puede ir **debajo, fijo a la base**. Sobra el tren de engranajes superior con su ajuste vertical.
- Un NEMA 17 debería bastar. El concepto `floating-chute-stack` estima 0,24 N·m por capa y ese motor da 0,42 N·m sin moverse `[F]`. Hay que comprobarlo en marcha `[E]`.

**Cambio de software obligatorio.** V2 permite desactivar los servos con `--disable servos` `[F]`. Pero cuando descarta una pieza abre todas las compuertas y da la orden por cumplida **sin mover la tolva**. Lo hace si la pieza es demasiado grande, si no tiene caja, si no la identifica o si hay otra suelta en el canal. Sin compuertas, esa pieza caería en la última caja usada `[F]` `[C]`. Las cuatro ramas de [`positioning.py`][positioning] que descartan piezas deben apuntar antes a la caja de revisión.

| Opción | Cajas | Servos | Riesgo |
|---|---:|---:|---|
| **1 capa, 1 pasada** | 12 | 0 | Bajo |
| **1 capa, 2 pasadas** | Más de 20 categorías | 0 | Bajo. Cuesta tiempo, no piezas |
| 2 capas con actuador fijo | 24 | **1** | Alto: poco espacio para la palanca |

Con dos capas basta **un** servo, no dos: la capa inferior siempre desvía, así que solo la superior necesita compuerta `[C]`. El software marca como inutilizable una capa sin servo, de modo que haría falta un pequeño sustituto que responda «cerrada» `[F]`.

**Veredicto.** Adoptar una capa y cero servos. Dejar las dos capas para después.

Fuentes: [`floating-chute-stack`][floating], [motores de V2][motorsdoc], [opciones de arranque][globalcfg], [`positioning.py`][positioning].

### Idea 3. Nada móvil sobre algo móvil

**Regla.** Ningún motor, sensor, cable, placa ni ajuste puede ir montado en una parte que gira.

La auditoría encontró [seis infracciones en V2](01-sorter-v2-audit.md#9-partes-móviles-montadas-sobre-partes-móviles), todas en la pila de tolvas:

| Infracción de V2 | Con 1 capa | Con 2 capas y actuador fijo |
|---|---|---|
| Servo sobre la tolva | Desaparece | Pasa al bastidor |
| Compuerta con rodamientos | Desaparece | Queda una, sin electricidad |
| Placa adaptadora | Desaparece | Desaparece |
| `RIB2` entre tolvas | Desaparece | Desaparece |
| `RIB1` flexionándose | Desaparece | Desaparece |
| Embudo sujeto con guías flexibles | Se integra en la tolva | Se integra en cada tolva |

Con una capa se cumple al 100 %. Con dos queda una pieza móvil sobre otra, la compuerta, pero sin cables ni ajustes eléctricos.

En una V2 de 2 capas, quitar las compuertas y todo lo eléctrico que gira elimina 111 USD, 33 impresiones y 56 tornillos `[C]`. El concepto [`floating-chute-stack`](01-sorter-v2-audit.md#12-el-concepto-floating-chute-stack) explica cómo hacerlo, con el riesgo de espacio que describe su autor.

**Veredicto.** Adoptar como norma de revisión: cualquier diseño que la incumpla necesita una justificación escrita.

### Idea 4. No tocar el núcleo de singulación

Se conservan los rotores facetado y con aletas, el estator, las caídas de 80 mm y la lámpara de cámara. Son 21 diseños, 68 piezas, 2,1 kg y unas 71 horas para C2, C3 y C4 `[C]`. No incluyen las patas ni las guías de colocación, porque esas sí cambian: pasan a la estructura plana de la idea 1.

| Configuración | Caídas que separan | Evidencia | Uso |
|---|---:|---|---|
| C1 → C2 → C3 → C4 (V2) | 3 | Más del 99 % de separación, según V2 `[F]` | Referencia |
| Trómel → C2 → C3 → C4 | 3 | Sin probar; conserva las etapas de V2 | Nivel B |
| Trómel → C2 → C4 | 2 | V2 dice que «2 probablemente bastan». Una variante con cinta + un canal + C4 llegó a 2–4 PPM, y un segundo constructor informa de unas 4 PPM con menos dobles `[F]` | Nivel A |

La variante de cinta es la mejor pista que tenemos: ya funciona con **un elevador que dosifica, un canal facetado y C4**, la misma disposición que el nivel A.

- **Ahorro por quitar C3.** Solo 19 USD en compras, porque los paquetes ya están pagados, pero 0,9 kg, 30 horas y 29 impresiones `[C]`. También libera un motor y una cámara.
- **Fallo P0 del estator.** Los cuatro taladros de Ø2,40 mm que fijan el motor están mal. Hay que repasarlos a Ø2,80 mm antes de montar ([detalle](01-sorter-v2-audit.md#10-fallos-y-cambios-pendientes)).
- **Riesgo.** El programa enlaza la salida de C2 con la entrada de C3 `[F]`. Quitar C3 exige modificarlo.
- **Veredicto.** Adoptar C2 y C4 sin cambios. Decidir C3 con un ensayo, dejando su hueco reservado en la placa.

Fuentes: [singulación][singulation], [variante de cinta][variants], obra de Marc y de otro constructor, y [control del alimentador][flow].

### Idea 5. Trómel con hélice interior

Tiene su propia sección: [5. El trómel](#5-el-trómel).

### Idea 6. Hacerla más pequeña

**La altura no es el problema con una sola capa.** Una V2 de 1 capa se carga a 1,13 m del suelo `[C]`, una altura que alcanza la mayoría de los estudiantes. Lo que mejora es la superficie, el peso y poder guardarla.

El tamaño de V2 lo fijan sus cajas. Para un set de 500 piezas sobran vasos de medio litro `[E]`:

| Vasos | Diámetro de cada uno | Diámetro exterior del anillo `[C]` |
|---:|---:|---:|
| 12 | 95 mm | **462 mm** |
| 12 | 110 mm | 535 mm |
| 18 | 95 mm | 642 mm |

El alimentador de V2 ocupa 556 × 546 mm `[C]`, así que el anillo de 12 vasos cabe debajo sin sobresalir.

| | V2, 1 capa | `tinysorter`, nivel A `[E]` |
|---|---|---|
| Planta | 784 × 836 mm `[C]` | 560 × 560 mm, más unos 450 mm del trómel |
| Placa del alimentador | 630 mm sobre el suelo `[C]` | Unos 330 mm sobre la mesa |
| Boca de carga | 1.132 mm sobre el suelo `[C]` | Entre 300 y 400 mm sobre la mesa |
| Punto más alto | 1.132 mm sobre el suelo `[C]` | Entre 690 y 740 mm sobre la mesa |

En una mesa de 75 cm, la boca quedaría entre 1,05 y 1,15 m: **casi igual que en V2**. En un banco de 45 a 50 cm bajaría a 0,75–0,90 m, más cómodo para los más pequeños. Los supuestos son un vaso de 120 mm, una tolva a 35° y un trómel de 500 mm a 25° o 30°.

**Ese resultado depende del trómel.** Con C1 en su lugar, la boca subiría a unos 750 mm sobre la mesa, es decir, a 1,50 m del suelo `[C]` `[E]`. Son unos 40 cm más, y obligaría a usar un banco bajo.

**Impresoras.** De los 21 diseños del núcleo, solo dos no caben en 220 mm: el estator y el soporte del motor `[C]`. El soporte se puede rediseñar. El estator hay que encargarlo a quien tenga una cama de 256 mm, o partirlo y volver a ensayar la singulación. En 180 mm no caben tampoco los rotores ni sus engranajes.

**Veredicto.** Adoptar. Todo lo nuevo se diseña para 220 × 220 mm; el estator es la única excepción declarada.

### Idea 7. Piezas simples y procesos baratos

| Cambio | Ahorro | Condición o riesgo |
|---|---|---|
| **Portátil en lugar de Orange Pi** | ≈ 245 USD | Hay instalador para Debian 12, Ubuntu 24.04 y Raspberry Pi OS. En Windows solo se documenta el arranque manual, y parte de los controles de cámara existen solo en Linux `[F]` |
| **SKR Pico en lugar de la placa propia** | ≈ 100 USD | Cuatro motores en vez de cinco. Requiere cambios en el programa ([sección 6](#6-motores-y-skr-pico)) |
| **Fuente externa de 24 V y 120 W** | ≈ 10 USD | El motivo es la **seguridad**: los estudiantes no manipulan la tensión de red. V2 midió 69,9 W de pico y recomienda 120 W `[F]` |
| **Dos diámetros de tornillo** | 219 → 53–59 USD | M3 en 3 longitudes y M5 en 2, en vez de 18 medidas. V2 también prevé pasar uniones de M4 a M5 `[F]` |
| **Menos cableado** | 170 → 70 USD | Lámparas y motor directos a los bornes de la placa |
| **Probar una cámara barata en C4** | Hasta 89 USD | Primero, la tercera OV9732 del paquete, que V2 compra y no usa: coste cero. Después, una webcam del equipo |
| **Cajas de cartón o vasos** | 2,1 kg y 61 h | V2 ya publica una [plantilla para cortar cartón][bins] `[F]` |
| **Tableros cortados en 2D** | Incluido en la idea 1 | Cortes rectos y plantillas de taladrado |

**Rendimiento del portátil.** V2 publica medidas de su detector en un Mac Mini (60–76 imágenes por segundo sin aceleración) y en un Orange Pi 5 (12–21 sin ella, 42–46 con ella) `[F]`. No las hay de un portátil corriente. Lo esperable es que supere al Orange Pi sin aceleración, pero hay que medirlo `[E]`.

Tres precisiones que cambian lo que parecía obvio:

- **Una webcam 1080p de marca no es una alternativa barata.** La Logitech C920 cuesta unos 70–85 USD, casi como el módulo 4K de 89 USD. Una 720p como la C270 cuesta 20–25 USD `[F]`.
- **La fuente externa no ahorra casi nada.** Se elige por seguridad y por evitar una carcasa.
- **Quitar algunos tornillos no ahorra; quitar una medida, sí.** V2 paga 219 USD de tornillería y usa 68 USD `[C]`.

Autorroscar en plástico ahorra insertos, pero solo sirve para uniones que se abren pocas veces `[E]`. Lo que un equipo desmonte cada semana debe llevar inserto o tuerca. V2 tiene un caso ambiguo: en una variante los tornillos autorroscantes funcionaron y en otra no agarraron `[F]`.

**Veredicto.** Adoptar todo salvo la cámara, que depende de un ensayo.

Fuentes: [medida de consumo][kvdd], [instalación en Linux][linux], [arranque manual][swreadme], [rendimiento del detector][detector], [variantes][variants], [piezas impresas][printed].

## 5. El trómel

### Qué es y qué sustituye

Un tubo inclinado que gira, con una **hélice pegada en su interior**. Recoge piezas de un depósito bajo y las sube poco a poco hasta el primer canal. Es lo contrario de un tornillo de Arquímedes: gira el tubo entero, no un eje central. Una sola pieza en movimiento, sin eslabones.

| | C1 con tapa de carga (V2) | Cinta con topes (variante) | Trómel |
|---|---|---|---|
| Sustituye a | — | C1 y C2 | C1 |
| Boca de carga sobre el bastidor de V2 de 1 capa | 1,13 m | Baja | Unos 0,70 m `[C]` |
| Impresión | 1,2 kg y 29 h `[C]` | Eslabones, pasadores y bastidor | Unos 0,5 kg `[E]` |
| Evidencia | La configuración estándar | 200 h de ensayo y 2–4 PPM | **Ninguna** |
| Problemas conocidos | Hay que cargar a 1,13 m | La cinta patinaba y un atasco partió el eje `[F]` | Dosificación, ruido y enredos `[E]` |
| Coste frente a C1 | — | Sin datos | **Unos 45 USD más** `[E]` |

### Geometría

Diseño de partida: tubo de PVC de desagüe de 200 mm, unos 192 mm de interior y 500 mm de largo.

- **Paso de la hélice: 100 mm o más.** Una pieza de 80 mm debe caber entre dos aletas.
- **Núcleo libre: 113 mm o más.** Es la diagonal de una pieza de 80 × 80 mm. Un tubo de 200 mm admite aletas de hasta 39 mm. Uno de 160 mm solo admite aletas de 20 mm.
- **Holgura entre aleta y tubo: 1 mm como máximo.** El elemento LEGO más fino mide 3,2 mm y se colaría por una rendija mayor. Conviene sellar la unión.
- **Elevación.** A 25°, un tubo de 500 mm sube 211 mm; a 30°, 250 mm `[C]`.

### Física

**Velocidad.** La velocidad crítica es aquella a la que las piezas se pegan a la pared por efecto centrífugo: *n* = 42,3 / √*D*, con *D* en metros. Para 192 mm son 96 rpm `[C]`. A 6 rpm o menos estamos en el 6 %: las piezas resbalan y ruedan, no se centrifugan.

**Sin aletas no hay ascenso.** En la tolva de V2 las piezas se atascaban a 13°; a 25°, una pieza que perdía velocidad ya no volvía a resbalar; por eso se eligieron 30° `[F]`. Un tubo liso inclinado más de unos 25° empieza a devolverlas abajo `[E]`. Es la aleta radial la que forma un bolsillo y evita el retroceso.

**Ángulo máximo.** Con aletas, el límite no es que la pieza ruede hacia atrás: la hélice la retiene en teoría hasta unos 80° `[C]`. El límite es que **el bolsillo se vacía por encima de la aleta** a medida que aumenta la inclinación. Volumen útil por vuelta, en cm³, con tubo de 192 mm y paso de 100 mm `[C]`:

| Altura de la aleta | 15° | 20° | 25° | 30° | 35° | 45° |
|---:|---:|---:|---:|---:|---:|---:|
| 15 mm | 24 | 17 | **14** | 11 | 9 | 6 |
| 25 mm | 84 | 61 | **48** | 39 | 32 | 22 |
| 40 mm | 249 | 195 | **152** | 122 | 100 | 69 |

Entre 25° y 35° es un intervalo razonable. Proponemos 25° de partida y un soporte ajustable de 15° a 35°.

**El problema es dosificar, no la capacidad.** Con unos 3 cm³ por pieza a granel `[E]`, un bolsillo lleno lleva hasta 5 piezas con aletas de 15 mm y hasta 16 con aletas de 25 mm. Como cada vuelta descarga un bolsillo, bastan entre **0,25 y 1,5 rpm** de media para alimentar 4–7 PPM `[C]`. Un trómel demasiado eficaz inundaría C2. Por eso conviene usar aletas bajas y mover el tubo a impulsos, solo cuando la cámara vea libre la entrada de C2. El programa de V2 ya trata C1 así, y prevé que ese motor mueva algo distinto de un rotor, como una cinta `[F]`.

**Piezas difíciles** `[E]`:

- Las placas y los azulejos planos pueden pegarse a una pared lisa. Los empuja la aleta; una pared con textura ayuda.
- Los pasadores pequeños se cuelan por cualquier rendija entre la aleta y el tubo.
- Marcos, ganchos y ejes con engranajes pueden enredarse. Hay que cargar poco y retirar antes las piezas grandes.

**Ruido.** V2 descartó los canales vibratorios porque eran ruidosos, aunque separaban bien `[F]`. El plástico rodando dentro de un tubo de PVC puede sonar mucho. Ayudan girar despacio, forrar el tubo por fuera y usar aletas flexibles. Hay que medirlo antes de decidir.

**Par y motor.** Un kilo de piezas desplazado del centro pide unos 0,5 N·m. Sumando el arranque desde el depósito y un margen de tres, el tubo necesita entre 2 y 5 N·m `[C]` `[E]`. Un motorreductor de 24 V con tornillo sin fin y un rodillo de fricción los da de sobra. Un NEMA 17 con rodillo de 25 mm daría unos 2 N·m, justo en el límite: sirve para ensayar.

**Seguridad.** Un tubo que gira junto a un depósito puede atrapar dedos. Proponemos arrastre por **fricción**, que patina si algo se bloquea, una protección transparente y un botón de parada accesible.

### ¿Puede cribar las piezas grandes?

En parte. Unos agujeros de 50–54 mm en el tramo superior dejarían caer las piezas buenas y llevarían las demás a una bandeja de rechazo. Pero un agujero selecciona por la **segunda** dimensión más grande, no por la longitud. Una viga de 15M mide 120 × 8 × 8 mm y pasa de punta.

En el set SPIKE, solo **6 de las 32 piezas largas (19 %)** se rechazarían de forma fiable `[C]`. Las ruedas de Ø56 y los neumáticos grandes también quedarían fuera, pero no los pequeños. **La criba es una ayuda, no un sustituto de la plantilla de 80 mm.**

### Construcción barata

| Elemento | Propuesta |
|---|---|
| Tubo | PVC de desagüe de 200 mm. Un retal de 500 mm basta |
| Hélice | Segmentos impresos atornillados, o tira flexible de TPU o goma pegada. Los segmentos caben en cualquier cama |
| Apoyo | Cuatro rodillos con rodamientos 608. V2 compra 20 y usa 5 |
| Arrastre | Rodillo de goma o junta tórica sobre el tubo. Evita imprimir una corona dentada grande |
| Cuna | Contrachapado, con ángulo ajustable |

### Veredicto

**Prototipar antes de dibujar la máquina.** La idea baja la boca de carga unos 40 cm y encaja con las ideas 1 y 3. Pero no ahorra dinero y no tiene ninguna prueba detrás. Un prototipo a escala real cuesta unos 80 USD y responde las tres dudas: dosificación, ruido y enredos.

Si falla, **se vuelve a C1 sin cambiar el resto**, aunque la boca de carga sube unos 40 cm. En V2, C1 solo avanza o se detiene, así que puede moverse con el mismo motorreductor.

Fuentes: [ángulo de la tolva de V2][sorterdoc], [variante de cinta][variants], [primeros alimentadores][feederexp], [control del alimentador][flow] y [su configuración][flowcfg].

## 6. Motores y SKR Pico

La SKR Pico controla **cuatro** motores paso a paso. V2 necesita cinco. Por eso sus primeras máquinas usaban dos de estas placas `[F]`.

### La cuenta

| Configuración | Trómel o C1 | C2 | C3 | C4 | Tolva | Total | ¿Cabe? |
|---|---|:-:|:-:|:-:|:-:|:-:|---|
| V2 | Paso a paso | ● | ● | ● | ● | **5** | No |
| Trómel paso a paso con el resto intacto | Paso a paso | ● | ● | ● | ● | **5** | **No** |
| **Opción 1:** trómel paso a paso, sin C3 | Paso a paso | ● | — | ● | ● | **4** | Sí, sin margen |
| **Opción 2:** trómel de corriente continua, con C3 | Corriente continua | ● | ● | ● | ● | **4** | Sí, sin margen |
| Nivel A con trómel de corriente continua | Corriente continua | ● | — | ● | ● | **3** | Sí, y sobra uno |

**Sustituir C1 por un trómel no ahorra un motor por sí solo.** Hay que quitar C3 o usar un motor de corriente continua.

| | Opción 1: paso a paso | Opción 2: corriente continua |
|---|---|---|
| A favor | Velocidad exacta, puede girar al revés para desatascar y tiene límite de corriente | Libera un driver y es barato |
| En contra | Obliga a renunciar a C3 | Solo arranca y para. No invierte el giro sin un puente en H |
| Conexión | Conector E0 | Salida de potencia HE0, con diodo de protección y fusible |

**Recomendación.** Ensayar el trómel con un motor paso a paso, porque permite explorar velocidades. Montar la máquina con la opción 2: deja un driver libre en el nivel A y permite añadir C3 después **sin cambiar de placa**.

### Cambios necesarios en el programa

- El arranque exige los cinco motores por su nombre: `c_channel_1`, `c_channel_2`, `c_channel_3`, `carousel` y `chute`. Si falta alguno, se detiene con el error «Missing required steppers» `[F]`. **Las dos opciones necesitan ese parche** en [`motors.py`][motorspy].
- El firmware asigna los nombres por perfil: alimentador o distribución, no los dos a la vez. Hace falta un perfil nuevo con ambos.
- Sin C3, el control de C2 debe mirar la entrada de C4.

### Diferencias entre las placas

Comparamos el [perfil de V2 para la SKR Pico][skrh], el de su [placa propia][v12h] y la [documentación del fabricante](https://github.com/bigtreetech/SKR-Pico):

| Función | Placa de V2 | SKR Pico | Solución |
|---|---|---|---|
| Motores | 5 | 4 | Ver la cuenta anterior |
| Detección de bloqueo (StallGuard) | 5 señales DIAG | El perfil de V2 la desactiva: `STEPPER_DIAG_PINS = {-1, -1, -1, -1}` | Desactivarla también en la configuración de C4, donde V2 la activa por defecto |
| Referencia de la tolva | Final de carrera | Final de carrera. Entrada 3, GPIO16 (E0-STOP) | Funciona sin cambios |
| Salidas para LED | 2 reguladas | `LED_OUTPUT_COUNT = 0` | Conectar las lámparas a **HB (GPIO21)**. Para regular el brillo desde la interfaz hace falta un cambio pequeño en el firmware |
| Motor del trómel | — | **HE0 (GPIO23)** | Diodo de protección externo y fusible |
| Ventilador | — | GPIO17 | Queda **siempre encendido**. Reservarlo para refrigerar los drivers |
| Servos | PCA9685 en la placa | Módulo PCA9685 externo en GPIO0 y GPIO1, o conector SERVOS (GPIO29) con un parche | Solo en el nivel C |

Cuatro trampas que conviene conocer:

1. **`FAN0` no sirve para las lámparas.** El firmware lo enciende en cada arranque para refrigerar la placa `[F]`.
2. **Los nombres no coinciden.** El `FAN0` del firmware está rotulado **FAN1** en la placa `[F]`.
3. **Un comentario de V2 es erróneo.** Llama «neopixel» a la salida GPIO21, que es la de la cama caliente (HB). El conector RGB es GPIO24 `[F]`.
4. **La placa sí puede detectar bloqueos.** Tiene puentes DIAG para cada motor, pero comparten pin con el final de carrera de ese eje: se usa una cosa o la otra `[F]`. Como solo necesitamos un final de carrera, en el futuro se podrían habilitar tres ejes con un cambio en el firmware `[E]`.

**Potencias.** El fabricante da un máximo de 70 W para HE0 y 240 W para HB a 24 V `[F]`. Las tres lámparas suman unos 27 W `[C]`. No publica el límite de las salidas de ventilador, así que no las usamos para cargas. También recomienda ventilación a partir de 0,8 A por motor; la tolva usa unos 0,94 A con el ajuste de V2 `[C]`.

**Detalle de compra.** La fuente GST120A24-P1M lleva un conector de 5,5 × **2,5** mm. Los conectores que usa V2 son de 5,5 × 2,1 mm y no encajan bien.

Fuentes: [placa de control de V2][pico], [preguntas frecuentes de la SKR Pico](https://support.biqu3d.com/hc/en-us/articles/6339966579865-SKR-PICO-V1-0-FAQs), [firmware][firmware].

## 7. Listas de materiales comparadas

### Qué es cada nivel

| | V2, 1 capa | A · Lite | B · Core | C · 2 capas |
|---|---|---|---|---|
| Alimentador | C1–C4 | Trómel + C2 + C4 | Trómel (o C1) + C2 + C3 + C4 | Igual que B |
| Cajas | 12 o 18 | 12 | 12 o 18 | 24 a 36 |
| Servos | 1, sobre la tolva | **0** | **0** | 1, fijo al bastidor |
| Motores paso a paso | 5 | 3 (o 4) | 4 | 4 |
| Placa | Propia de V2 | SKR Pico | SKR Pico | SKR Pico |
| Ordenador | Orange Pi 5 | Del equipo | Del equipo | Del equipo |
| Cámara de C4 | 4K | La OV9732 sobrante | 4K, si la barata no basta | 4K |
| Estructura | Perfil 2020 y nudos impresos | Tablero plano | Tablero plano | Tablero plano |
| Impresión | 10,6 kg · 351 h `[C]` | ≈ 2,9 kg · 100 h `[E]` | ≈ 3,8 kg · 130 h `[E]` | ≈ 4,7 kg · 160 h `[E]` |

El nivel B con C1 en lugar del trómel también cabe en la SKR Pico, pero solo si C1 usa el motor de corriente continua.

### Coste por partidas, en USD

Precios del catálogo de V2 en paquetes enteros `[C]`, precios encontrados en tiendas `[F]` y estimaciones `[E]`:

| Partida | V2, 1 capa | A | B | C |
|---|---:|---:|---:|---:|
| Motores | 93 | 43 | 54 | 72 |
| Placa de control y drivers | 147 | 45 | 45 | 53 |
| Ordenador y accesorios | 256 | 21 | 21 | 21 |
| Cámaras | 119 | 30 | 119 | 119 |
| Alimentación | 45 | 55 | 55 | 64 |
| Rodamientos y plato giratorio | 73 | 41 | 41 | 55 |
| Tornillería | 219 | 53 | 59 | 69 |
| Ruedas o pies | 60 | 6 | 6 | 6 |
| Transmisión de la tolva | 10 | 10 | 10 | 10 |
| Cableado, LED y conectores | 170 | 70 | 72 | 72 |
| Estructura y protecciones | 155 | 106 | 106 | 192 |
| Trómel, sin motor | 0 | 57 | 57 | 57 |
| Cajas | 0 ³ | 10 | 15 | 25 |
| Filamento | 187 | 54 | 72 | 90 |
| **Total USD** | **1.534** | **601** | **732** | **904** |
| **Total EUR** | **1.689** | **647** | **782** | **953** |
| Diferencia frente a V2 | — | −61 % | −52 % | −41 % |
| Parte estimada `[E]` | 26 % | 18 % | 16 % | 17 % |
| **Presupuesto prudente**, USD ⁴ | 1.804 | **731** | **881** | **1.079** |
| **Presupuesto prudente**, EUR ⁴ | 1.982 | **784** | **940** | **1.136** |

³ Sin las 18 cajas impresas, que suman 2,1 kg. ⁴ Total más un 15 % de imprevistos y 40 de envíos `[E]`. Los totales pueden variar en una unidad por el redondeo. Filamento en bobinas enteras de 1 kg a 18 USD: 3 bobinas en A (≈ 2,9 kg), 4 en B (≈ 3,8 kg) y 5 en C (≈ 4,7 kg).

Para comparar: V2 declara entre 1.400 y 1.700 USD para 1 capa `[F]`.

Si la cámara barata supera el ensayo, el nivel B baja a unos **643 USD**. La impresora y las herramientas no están incluidas en ningún caso. **Un equipo sin portátil debe sumar unos 245 USD** por el Orange Pi y sus accesorios.

### Precios nuevos utilizados

| Artículo | Precio usado | Otros precios vistos |
|---|---|---|
| SKR Pico | 35,68 USD, [precio de lanzamiento](https://www.cnx-software.com/2022/01/27/btt-skr-pico-a-raspberry-pi-rp2040-based-3d-printer-control-board/); 28,25 EUR en [TinyTronics](https://www.tinytronics.nl/en/development-boards/3d-printing/bigtreetech-skr-pico-v1.0-3d-printer-motherboard) | 26,58 USD en oferta y 55,68 sin ella en la [tienda del fabricante](https://biqu.equipment/products/btt-skr-pico-v1-0), más envío |
| Fuente GST120A24-P1M, 24 V y 120 W | 42,90 USD en [Bravo Electro](https://bravoelectro.com/gst120a24-p1m.html) | 47,35 USD en [Future Electronics](https://www.futureelectronics.com/p/electromechanical--power-supplies--ac-dc/gst120a24-p1m-mean-well-3139014) |
| Motorreductor JGY-370 de 24 V | 17,42 USD en [eBay](https://www.ebay.com/itm/389472735954) | 15,29 USD en [Ozrobotics](https://ozrobotics.com/shop/worm-geared-motor-brush-motor-jgy-370-self-locking-low-speed-worm-gear-24v/) |
| Contrachapado de 122 × 250 cm y 10 mm | 61,99 EUR en [Leroy Merlin](https://www.leroymerlin.es/productos/tablero-de-contrachapado-crudo-122x250x1-cm-anchoxaltoxgrosor-18896535.html) | 36 EUR el de 9 mm en [Obramat](https://www.obramat.es/productos/tablero-contrachapado-de-pino-fenolico-244x122x0-9cm-25150650.html) |
| Tubo de PVC de 200 mm, 3 m | 41,90 EUR en [Leroy Merlin](https://www.leroymerlin.pt/produtos/tubo-de-pvc-saneamento-sn02-200mm-3m-19386465.html) | Solo se usan 0,5 m: un retal sale casi gratis |
| Webcams, para el ensayo | No incluidas | [C270](https://www.walmart.com/ip/17616997), 19,98 USD; [C920](https://www.walmart.com/ip/Logitech-C920-HD-Pro-Webcam/19721137), 74 USD |

**Cómo se obtuvieron.** Los precios de CNX Software, Ozrobotics y Walmart se leyeron en su página. Los demás, y los límites de potencia de la SKR Pico, proceden de los resultados de un buscador, porque esas páginas bloquean la lectura automática. Hay que confirmarlos antes de comprar.

Estimaciones `[E]` incluidas en A, B y C: escuadras y tirafondos, 20 USD; protección transparente, 20; hub y cable USB, 21; conectores, 8; transmisión de la tolva, 10; rodillos y arrastre del trómel, 12; pies, 6; conector de alimentación, 5; vasos o cartón, 10 a 25. El nivel C lleva dos tableros, más escuadras y protecciones (30 USD cada partida) y un módulo PCA9685 (8 USD).

### El efecto de los paquetes

Una sola máquina paga muchos restos. **Si tres equipos compran juntos, las piezas de V2 pasan de 942 a 679 USD por máquina y la tornillería, de 219 a 110 USD** `[C]`. Organizar una compra por club o por región ahorra tanto como varias decisiones de diseño.

### Qué pierde, qué conserva y qué hay que probar

| Nivel | Conserva de V2 | Pierde | Probar antes de fijar el CAD |
|---|---|---|---|
| **A** | C2, C4, lámparas, identificación y homing | C3, bandeja de descarte, detección de bloqueos y cámara 4K | Separación con dos caídas, trómel, cámara barata, tolva sin compuerta y caja de revisión |
| **B** | Las tres caídas y toda la óptica | Bandeja de descarte y detección de bloqueos | Trómel, tolva sin compuerta y caja de revisión |
| **C** | Lo mismo que B | Sencillez: vuelve una compuerta | Todo lo de B y la palanca del actuador en 20 mm de hueco |

## 8. Montaje y mantenimiento

| Tarea | V2 | `tinysorter`, objetivo de diseño `[E]` |
|---|---|---|
| Orden de montaje | El marco completo primero y las tolvas después, dentro de la torre cerrada `[F]` | Módulos independientes que se prueban en la mesa |
| Cable plano en la torre | Conectores difíciles de alcanzar; J3 y J4 se confunden `[F]` | No existe |
| Fatiga por flexión | `RIB1` se dobla en cada giro `[F]` | Ningún cable cruza una unión giratoria |
| Desatascar la tolva | Acceso a través de la torre | La tolva se levanta con la mano |
| Cambiar un canal | Atornillado sobre una interfaz de 3,1 kg | Dos o tres tornillos y topes de posición |
| Herramientas | Varias llaves para 18 medidas, y soldador para 115 insertos | Dos llaves y unos 40 insertos |
| Tensión de red | Se cablea la toma con fusible `[F]` | Solo se enchufa una fuente certificada |
| Atasco | StallGuard detiene el motor `[F]` | Al principio, por cámara y tiempo de espera |

**Requisito propuesto:** sustituir cualquier módulo en 10 minutos con una sola herramienta y sin tocar otro módulo.

La pérdida de StallGuard es un retroceso real. Un motor que se bloquea pierde la posición sin avisar. Lo compensamos volviendo a la referencia de la tolva cada cierto número de piezas y vigilando los tiempos.

## 9. Pruebas antes del CAD

Los umbrales son propuestas `[E]` que el equipo debe confirmar. Las primeras cinco pruebas deciden la arquitectura.

| # | Pregunta | Montaje mínimo | Se acepta si | Decide |
|---:|---|---|---|---|
| **P1** | ¿Bastan dos caídas? | C2 y C4 de V2, alimentados a mano y a impulsos | Como mucho un 2 % de piezas dobles en 200 | Nivel A o B |
| **P2** | ¿Dosifica el trómel? | Tubo de 200 mm, aletas de 15 y 25 mm, de 15° a 35°, motor paso a paso | Entre 1 y 6 piezas por impulso y ningún atasco en 30 minutos | Trómel o C1 |
| **P3** | ¿Es tolerable el ruido? | El mismo tubo, con y sin forro | 60 dB(A) o menos a 1 m | Trómel o C1 |
| **P4** | ¿Funciona la tolva sin compuerta? | Tolva a 30°, 35° y 40° con 12 vasos | 196 de 200 piezas en su vaso | Altura de la máquina |
| **P5** | ¿Basta una cámara barata? | OV9732, webcam del equipo e IMX415 ante las mismas 100 piezas | Como mucho 3 aciertos menos que la 4K | 89 USD |
| P6 | ¿Puede con ello un portátil corriente? | Detectores de V2 sin aceleración | 10 imágenes por segundo por cámara o más | Ordenador |
| P7 | ¿Se descartan bien las piezas? | Parche de la caja de revisión | 50 de 50 descartes en su caja | Seguridad de los datos |
| P8 | ¿Arranca con 4 motores? | SKR Pico con el parche de motores | Homing y giro de los cuatro, 100 arranques | Placa |
| P9 | ¿Aguantan las salidas? | Lámparas en HB y motor en HE0, 1 hora | Menos de 60 °C | Cableado |
| P10 | ¿Basta un NEMA 17 en la tolva? | Tolva con carga simulada | 1.000 movimientos sin perder pasos | Motor |
| P11 | ¿Es rígido el tablero? | Placa de 560 mm con 10 kg | Menos de 0,5 mm de flecha | Espesor |
| P12 | ¿Aguanta el taladro del estator? | Cilindros de prueba a Ø2,40 y Ø2,80 | 10 montajes sin rajarse | Fallo P0 |
| P13 | ¿Pasa un set real? | Set SPIKE Prime completo, preparado según la sección 3 | Menos de 3 paradas por set | Validación final |
| P14 | ¿Es seguro el arrastre? | Bloquear el tubo con una varilla de madera | El rodillo patina sin romperla | Protecciones |

P1 y P4 no necesitan electrónica nueva. P2 y P3 comparten montaje. **Este primer bloque cuesta unos 80 USD para el trómel, más dos canales impresos**, y puede evitar rediseñar la máquina entera.

## 10. Límites del análisis

- No hay ningún prototipo. Las cifras de rendimiento son de V2 o de sus variantes.
- El volumen por pieza, el llenado de los bolsillos, los umbrales y las alturas de la máquina nueva son estimaciones.
- El reparto por tamaños depende de un inventario publicado por terceros. Conviene contar un set real.
- La clasificación necesita internet. Las fotos de cada pieza se envían a un servicio externo `[F]`; muchos centros filtran la red.
- Los precios cambian. Los del catálogo son de septiembre y octubre de 2026.

Las decisiones que se derivan de este análisis se proponen en el [ADR 0001](../adr/0001-fll-scope-and-design-principles.md).

[preparing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/preparing-lego.md
[binlayout]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/irl/bin_layout.py
[positioning]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/distribution/positioning.py
[motorspy]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/hardware_settings/motors.py
[bins]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/install-bins.md
[skrh]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/firmware/sorter_interface_firmware/hwcfg_skr_pico.h
[v12h]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/firmware/sorter_interface_firmware/hwcfg_basically_v1_2.h
[firmware]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/firmware/sorter_interface_firmware/sorter_interface_firmware.cpp
[pico]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/pico.md
[floating]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/concepts/floating-chute-stack.md
[motorsdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/motors.md
[globalcfg]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/global_config.py
[singulation]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/c-channel-singulation/index.md
[variants]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/variants.md
[flow]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/feeder/pulse_perception/flow.py
[flowcfg]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/feeder/pulse_perception/config.py
[sorterdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/sorter.md
[feederexp]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/feeder-experiments/index.md
[kvdd]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/notes/kvdd.md
[linux]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/installation/linux-generic.md
[printed]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[swreadme]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/README.md
[detector]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/object-detection/index.md
