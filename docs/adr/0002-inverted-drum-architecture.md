# ADR 0002 · Tambor invertido

- **Estado:** `Proposed`
- **Fecha:** 2026-12-24
- **Decide:** la persona responsable del proyecto
- **Sustituye a:** el [ADR 0001](0001-fll-scope-and-design-principles.md) en la arquitectura, la placa de control y el público
- **Evidencia:** [boceto original](../concepts/idea-tinysorter.pdf) y [análisis del tambor invertido](../research/03-inverted-drum-architecture-and-cost.md)

## Resumen

Proponemos invertir la cinemática de Sorter V2: **gira el tambor de cajas, que es pasivo, y se quedan quietos la bajante, las aletas, los servos y los cables**.

Con eso la máquina tiene cuatro niveles de cajas y uno para piezas grandes, da vueltas completas sin tope y no lleva nada móvil sobre algo móvil. El material costaría unos 647 USD todo nuevo, o unos 437 reutilizando lo habitual, para 30 cajas.

El primer prototipo sería el más sencillo: **6 columnas, 4 niveles con aleta, una bandeja inferior fija y cajas de cartón**, con los canales C1–C4 de V2 encima. Son 25 cajas.

No hay nada construido. Los ensayos D1 a D3 pueden tumbar la idea y solo necesitan cartón.

## Contexto

- **El ADR 0001 recortaba.** Para que nada móvil viajara sobre algo móvil, se quedaba con una sola capa y 12 cajas. Bajaba el coste total, pero cada caja salía a 50 USD, cuando en una V2 de tres capas con 54 cajas sale a 35.
- **La persona responsable dibujó otra salida.** Su [boceto](../concepts/idea-tinysorter.pdf) hace girar las cajas en lugar de la tolva. La restricción desaparece sin renunciar a los niveles.
- **El público crece.** Ya no son solo equipos de FLL.
- **La electrónica y el programa no deben mandar todavía.** La persona responsable no quiere atarse a una placa y da el software por encaminado con `sorter-v2`.

## Decisión propuesta

### Arquitectura

| Parte | Decisión |
|---|---|
| Tambor | Pasivo, sobre un plato giratorio abajo y un rodamiento radial arriba. Mástil 2020 fijo. Un NEMA 17 con correa |
| Bajante | Vertical, fija y junto al tambor, de 90 × 90 mm por dentro |
| Aletas | Una por nivel superior, con bisagra abajo y servo fijo. Cerradas por defecto; solo se abre una |
| Nivel inferior | Sin aleta. Recibe las piezas grandes y todo lo que no se desvía |
| Bastidor | Perfil 2020 y tablero. La viga superior sujeta el mástil; cuatro apoyos sostienen el alimentador |
| Alimentador | C1–C4 de V2 sin cambios. El tubo giratorio con tornillo de Arquímedes inverso queda como alternativa a C1 |
| Cajas | Se sacan con una mano y sin herramientas |

Son cinco reglas que se pueden comprobar en una revisión de diseño:

1. Ningún cable, sensor ni actuador gira.
2. El tambor puede dar cualquier número de vueltas, en los dos sentidos.
3. La bajante se puede desmontar sin que se afloje el bastidor.
4. Sin corriente, una pieza cae al nivel inferior.
5. Todo el perfil se corta a 90° y todo el tablero, en línea recta.

### Qué cambia en los siete principios

| # | Principio | ADR 0001 | Ahora |
|---:|---|---|---|
| 1 | Separar función y estructura | Tableros planos | Igual, con bastidor de perfil 2020. La bajante no sostiene nada |
| 2 | Reducir lo que se mueve | Una capa y 0 servos | 4 servos **fijos** a cambio de 4 niveles |
| 3 | Nada móvil sobre algo móvil | Con una excepción en el nivel C | **Sin excepciones** |
| 4 | Conservar los canales C | C2, C3 y C4 | También C1, al menos en el primer prototipo |
| 5 | Cargar desde abajo | «Trómel» | Tubo giratorio con tornillo de Arquímedes inverso. Entra si supera los ensayos T1 a T6 |
| 6 | Hacerla más pequeña | Base de 560 × 560 mm, sobre una mesa | ≈ 680 × 680 mm, o ≈ 560 × 600 con bandeja fija, y va al suelo. En una cama de 220 mm no caben el estator ni las cajas grandes |
| 7 | Piezas simples y baratas | Solo M3 y M5. SKR Pico | Solo M3 y M5. **La placa queda abierta** |

**Es un retroceso en el principio 6**, y lo aceptamos a cambio de más del doble de cajas.

### Procesos de fabricación

Los mismos que V2 y ninguno más difícil: perfil 2020 cortado a 90°, impresión FDM solo en piezas funcionales, tablero con cortes rectos, cartón a láser o a cuchilla y tornillería estándar. Se añade tubo comercial únicamente si entra el alimentador helicoidal. **Sin CNC, sin soldadura y sin insertos térmicos** en lo nuevo.

### Electrónica y software

- **No se elige placa.** El diseño reserva un hueco de 200 × 120 mm y lleva cada cable con conector. Hacen falta 5 ejes, 4 servos, 3 lámparas y 1 o 2 entradas. Las opciones están [comparadas](../research/03-inverted-drum-architecture-and-cost.md#11-electrónica-decisión-abierta) sin recomendar ninguna.
- **El software se aplaza.** Parte de `sorter-v2` y no condiciona la mecánica. Las notas quedan [aparcadas](../research/03-inverted-drum-architecture-and-cost.md#14-aparcado-para-la-fase-de-software).

### Público

Robótica educativa (equipos de FLL, la futura LEGO League, equipos de WRO que construyan con LEGO y clubes escolares), particulares y pequeñas tiendas de BrickLink.

**Las tiendas quedan en suspenso.** Los diseños y el programa de V2 no permiten usar la máquina para obtener ingresos sin una licencia de Basically. Mientras conservemos los canales C o su software, no podemos ofrecerla para ese uso.

### Datos privados

Los diseños reales de un equipo se guardan solo en local, en `/private/`. Git ignora esa carpeta y su contenido **no se publica nunca**. Servirán para decidir el reparto de cajas con datos.

## Opciones consideradas

Costes de materiales con un margen de ±20 %, sin impresora ni herramientas:

| | V2, 3 capas | Nivel A del ADR 0001 | **Tambor, Económico** | Tambor, Ergonómico |
|---|---|---|---|---|
| Cajas | 36 o 54 | 12 | **30** | 40 |
| Todo nuevo | 1.915 USD · 2.125 EUR | 601 USD · 647 EUR | **647 USD · 705 EUR** | 876 USD · 999 EUR |
| Por caja | 53 o 35 USD | 50 USD | **21,6 USD** | 21,9 USD |
| Reutilizando ¹ | 1.272 USD · 1.373 EUR | 345 USD · 378 EUR | **437 USD · 468 EUR** | 629 USD · 697 EUR |
| Por caja ¹ | 35 o 24 USD | 29 USD | **14,6 USD** | 15,7 USD |
| Elementos móviles sobre algo móvil | 15 | 0 | **0** | 0 |
| Impresión | 518 h, sin cajas | Unas 100 h | **Unas 145 h** | Unas 245 h |
| Evidencia | Construida | Ninguna | **Ninguna** | Ninguna |

¹ Portátil propio, retales, filamento genérico y compra conjunta de tres equipos.

**Recomendación:** el Económico, empezando con una bandeja inferior fija. Así son 25 cajas, a 25,9 USD cada una todo nuevo y a 17,5 reutilizando. Pasar al anillo giratorio, a 8 columnas o a cajas impresas es cambiar un módulo, no rehacer la máquina.

## Riesgos aceptados

| Riesgo | Por qué lo aceptamos | Señal de alarma y respuesta |
|---|---|---|
| Las piezas rebotan fuera de la caja | En una prueba de V2, paredes más altas y una compuerta blanda dieron 20 aciertos de 20 | Fallan D1 o D2: más forro, labio más alto o un nivel menos |
| Algo se cuela entre la bajante y el tambor | El borde solapado lo evita sobre el papel | Falla D3: faldón flexible o caja con embudo propio |
| La carga descompensa el tambor | El cálculo da 6 N en el apoyo superior | Más de 2 mm de vaivén en D5: plato de 300 mm |
| La máquina es alta | Con C1, la boca queda a 1,31 m | Resulta incómoda: un nivel menos, alimentador sobre una mesa o tubo |
| Un dedo entre el tambor y la bajante | Gira despacio, pero hay menores cerca | Pantalla y parada al abrirla, antes de la primera prueba con estudiantes |
| El tubo no rechaza vigas largas | El cálculo ya lo indica | Rasero o plantilla de 80 mm; si no dosifica, vuelve C1 |
| Los precios varían | Muchos se vieron solo en un buscador | Se vuelven a pedir antes de comprar |

## Preguntas abiertas

Si no hay respuesta, trabajaremos con el valor por defecto. Las cuatro primeras y la octava bloquean el CAD.

| # | Pregunta | Valor por defecto | Qué cambia |
|---:|---|---|---|
| 1 | ¿6 u 8 columnas? | 6 | 30 o 40 cajas. El margen lateral de la bajante es de 42 o 21 mm |
| 2 | ¿El nivel de piezas grandes gira, dividido en sectores, o es una bandeja fija? | Bandeja fija en el primer prototipo | Sectores: 6 u 8 categorías grandes. Bandeja: un tercio de la inercia y descartes sin girar |
| 3 | ¿El mástil está fijo o gira con el tambor? | Fijo | Rodamientos y transmisión |
| 4 | ¿Cuántos niveles pequeños? El boceto tiene cuatro compuertas y cinco compartimentos | Cuatro | 140 mm de altura y unos 20 USD por nivel |
| 5 | ¿C1–C4 o tubo helicoidal? | C1–C4, y ensayar el tubo aparte | La boca de carga queda a 1,31 o a unos 0,88 m |
| 6 | ¿Cajas de cartón, mixtas, impresas o comerciales? | Cartón primero; después, cartón con frente impreso | Impresas: unas 105 h y 50 USD más. Las comerciales no encajan en el tambor |
| 7 | ¿Qué se puede publicar a partir de `/private/`? | Nada hasta acordarlo. Proponemos solo recuentos agregados por tamaño, categoría y color, revisados antes por una persona; nunca nombres, imágenes ni listas de piezas de un diseño | Permite justificar el reparto de cajas en público |
| 8 | ¿Qué altura es aceptable? ¿El alimentador va sobre el bastidor o en una mesa? | Sobre el bastidor, a 1,31 m | Metros de perfil y forma del bastidor |
| 9 | ¿Interesan las tiendas de BrickLink tanto como para pedir una licencia? | Preguntar a Basically antes de prometer nada | Si no la hay, salen del público |
| 10 | ¿Quién programará la máquina? | Sin decidir | Es el criterio que más pesa al elegir placa |

Del ADR 0001 siguen abiertas las preguntas 1, 5 a 9, 11 y 12: sets, impresora, corte de tableros, portátil, presupuesto, uso, licencia propia y contacto con Basically. El presupuesto por defecto, 784 EUR, no cubre el prudente del Económico todo nuevo, que son 856 EUR. Sí cubre el de reutilizar, 584 EUR.

## Consecuencias

Si se acepta:

- El CAD empieza por la bajante, una aleta y una columna de cajas, que es lo que piden los ensayos.
- La tolva giratoria, los módulos de capa y la torre de V2 no se usan. Tampoco la tolva sin compuerta del ADR 0001.
- Los descartes vuelven a funcionar como en V2: la pieza cae al fondo sin mover nada, si la bandeja es fija.
- Se conservan C1–C4, con su límite de 80 mm y su licencia no comercial.

Si se rechaza, el nivel A del ADR 0001 sigue siendo viable.

## Condiciones para pasar a `Accepted`

1. Respuesta a las preguntas 1 a 4 y 8, o aceptación expresa de sus valores por defecto.
2. Resultados de los [ensayos D1 a D5](../research/03-inverted-drum-architecture-and-cost.md#15-ensayos-de-la-mecánica), registrados en el diario.
3. Aprobación de la persona responsable del proyecto.
