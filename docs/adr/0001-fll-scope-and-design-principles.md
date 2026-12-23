# ADR 0001 · Alcance FLL y principios de diseño

> **Sustituido en arquitectura, placa de control y público por el [ADR 0002 · Tambor invertido](0002-inverted-drum-architecture.md)** (2026-12-24, `Proposed`). El resto del documento se conserva tal como se escribió en la sesión 1. Lo que aquí se llama «trómel» es ahora el tubo giratorio con tornillo de Arquímedes inverso.

- **Estado:** `Proposed`
- **Fecha:** 2026-12-23
- **Decide:** la persona responsable del proyecto
- **Evidencia:** [auditoría de Sorter V2](../research/01-sorter-v2-audit.md) y [análisis de las siete ideas](../research/02-design-principles-and-cost-impact.md)

## Resumen

Proponemos diseñar `tinysorter` para equipos de FIRST LEGO League (FLL). Sería una máquina de **una capa, 12 cajas y ningún servo**, sobre una estructura plana y barata, que conserva los canales C de Sorter V2.

El primer prototipo sería el **nivel A**, con el tablero y la electrónica preparados para pasar al nivel B sin rehacer nada.

No hay nada construido. Antes de dibujar la máquina hay que responder las [preguntas abiertas](#preguntas-abiertas) y pasar los ensayos P1 a P5.

## Contexto

- **V2 responde a otra necesidad.** Está pensado para clasificar grandes volúmenes, con hasta diez capas y un ordenador propio. Con una sola capa cuesta unos 1.534 USD, porque lo caro es la base fija y no las capas.
- **Un equipo de FLL clasifica poco y variado.** De un set SPIKE Prime, unas 490 piezas (el 88 %) pueden pasar por la máquina, y se reparten bien en 11 categorías más una caja de revisión.
- **La estructura de V2 pesa demasiado.** El 46 % del plástico solo sujeta. Todos los cables que giran existen para mover compuertas que una sola capa no necesita.
- **FLL termina en su formato actual.** La temporada 2026–2027 será la última. FIRST prepara programas nuevos, compatibles con SPIKE hasta 2028–2029. Los sets SPIKE se retiraron de la venta en junio de 2026, así que conservarlos completos importa más.

## Decisión propuesta

### Alcance

| | Dentro | Fuera, por ahora |
|---|---|---|
| Público | Equipos de FLL, sus sucesores y robótica escolar con LEGO | Venta de piezas y clasificación para terceros |
| Piezas | Rígidas, sueltas y de hasta 80 mm en cualquier dirección | Goma, electrónica, piezas más largas y piezas unidas |
| Reparto | 11 categorías y una caja de revisión por pasada | Separar cada referencia y color en una sola pasada |
| Ritmo | Entre 4 y 7 piezas por minuto | Ganar en velocidad a una persona |
| Uso | Sobre una mesa, con un adulto cerca y conexión a internet | Dejarla sola en marcha |

### Los siete principios

Cada principio tiene una regla que se puede comprobar en una revisión de diseño.

| # | Principio | Regla | Excepción aceptada |
|---:|---|---|---|
| 1 | Separar función y estructura | Ninguna pieza impresa sostiene otro módulo | El estator, que sujeta su motor y su lámpara |
| 2 | Reducir lo que se mueve | Una capa y 0 servos. Como mucho, 4 motores paso a paso y 1 de corriente continua | Ninguna |
| 3 | Nada móvil sobre algo móvil | Ningún cable, sensor ni ajuste cruza una unión giratoria | La compuerta del nivel C, sin parte eléctrica |
| 4 | Conservar los canales C2, C3 y C4 | Mismo rotor, estator, lámpara y caída de 80 mm que en V2 | Los taladros del estator (fallo P0) y las patas |
| 5 | Trómel como carga baja | Solo entra en la máquina si supera P2 y P3 | Si falla, vuelve C1 |
| 6 | Hacerla más pequeña | Todo lo nuevo cabe en una cama de 220 × 220 mm. La base mide 560 × 560 mm, sin contar el trómel | El estator, de 240 mm |
| 7 | Piezas simples y baratas | Solo M3 y M5, en 5 medidas. Placa y fuente de catálogo. Ordenador que ya exista | La cámara 4K, si P5 lo exige |

Un cambio que incumpla una regla necesita su propio ADR.

### Motores y placa

Usaríamos una **SKR Pico**, que controla cuatro motores paso a paso. El trómel llevaría un **motor de corriente continua**.

El motivo es la cuenta de motores. Trómel, C2, C3, C4 y tolva son cinco, uno más de los que admite la placa. Con el trómel en corriente continua quedan cuatro, y tres si no se monta C3. Así se puede añadir C3 más adelante sin cambiar de placa.

La alternativa es un trómel paso a paso sin C3. También suma cuatro, pero ocupa todas las salidas y cierra el paso al nivel B.

## Opciones de arquitectura

Costes de materiales con un margen de ±20 %, sin impresora ni herramientas. V2 incluye su Orange Pi; A, B y C suponen un portátil que ya existe. El presupuesto prudente suma un 15 % de imprevistos y 40 de envíos.

| | V2, 1 capa | A · Lite | B · Core | C · 2 capas |
|---|---|---|---|---|
| Coste | 1.534 USD · 1.689 EUR | **601 USD · 647 EUR** | 732 USD · 782 EUR | 904 USD · 953 EUR |
| Presupuesto prudente | 1.804 USD · 1.982 EUR | **731 USD · 784 EUR** | 881 USD · 940 EUR | 1.079 USD · 1.136 EUR |
| Alimentador | C1 a C4 | Trómel, C2 y C4 | Trómel, C2, C3 y C4 | Como B |
| Caídas que separan | 3 | 2 | 3 | 3 |
| Cajas | 12 o 18 | 12 | 12 o 18 | 24 a 36 |
| Servos | 1, giratorio | 0 | 0 | 1, fijo |
| Motores paso a paso | 5 | 3 | 4 | 4 |
| Impresión | 351 h | Unas 100 h | Unas 130 h | Unas 160 h |
| Riesgo principal | Coste y tamaño | Que dos caídas no basten, además del trómel | Que el trómel no dosifique | Que la palanca no quepa en 20 mm |
| Conviene si | Se quiere clasificar ya, sin desarrollar nada | Se quiere aprender rápido y gastar poco | P1 demuestra que hacen falta tres caídas | Dos pasadas resultan incómodas en la práctica |

### Recomendación: nivel A, preparado para B

1. **Es la opción más barata** y pone a prueba pronto las dos mayores dudas: las dos caídas y el trómel.
2. **Pasar a B es añadir, no rehacer.** El tablero reserva el hueco de C3 y la placa, un motor libre. B cuesta unos 131 USD más, y 89 de ellos son la cámara 4K.
3. **C puede esperar.** Una segunda pasada con la caja de los pasadores ofrece más de 20 categorías sin añadir piezas.

## Postura de licencias

- **No subimos archivos de terceros.** El material de Basically se consulta en local. Ver [atribución](../../ATTRIBUTION.md).
- **La geometría derivada de V2 hereda CC BY-NC-SA 4.0**: se cita la fuente, no se usa con fines comerciales y se comparte igual.
- **Los parches al software o al firmware de V2 conservan MIT + Commons Clause.**
- **De los cuatro repositorios sin licencia no copiamos nada** hasta tener permiso escrito.
- **Falta elegir licencia para el contenido propio.** Proponemos CC BY-NC-SA 4.0 para diseños y documentos, por compatibilidad con V2, y MIT para el código que no derive de él.

Este resumen no es asesoramiento legal.

## Riesgos aceptados

| Riesgo | Por qué lo aceptamos | Señal de alarma y respuesta |
|---|---|---|
| Dos caídas pueden no separar bien | V2 dice que probablemente bastan, y una variante con cinta ya funciona así | Más de un 2 % de piezas dobles en P1: se añade C3 |
| El trómel no tiene ensayos que lo respalden | El ensayo cuesta unos 80 USD y C1 sigue disponible | Falla P2 o P3: vuelve C1, y la boca de carga sube unos 40 cm |
| El estator no cabe en 220 mm | Son 2 o 3 piezas por máquina | Se encargan a quien tenga una cama de 256 mm |
| Se pierde la detección de bloqueos | La placa de V2 la ofrece, pero cuesta unos 100 USD más | Errores de posición: referencia más frecuente y, si no basta, puentes DIAG de la SKR Pico |
| Se pierde la bandeja de descarte | Sin compuerta, la tolva siempre termina en una caja | La caja 12 hace ese papel. Exige un parche, que se valida en P7 |
| Hay que mantener un parche sobre V2 | Sin él, la máquina no arranca con menos de cinco motores | Fijamos una versión de V2 y solo actualizamos a propósito |
| Depende de internet y de un servicio externo | Entrenar un modelo propio se sale del proyecto | La red del centro lo bloquea: se comprueba antes de comprar |
| El público puede reducirse | Los sets SPIKE seguirán en las aulas varios años | Se revisa el alcance cuando se publiquen los programas de 2027–2028 |
| Los precios pueden variar un 20 % | Mezclan catálogo, tiendas y estimaciones, de fechas y países distintos | Se vuelven a pedir antes de cada compra |

## Preguntas abiertas

Si no hay respuesta, trabajaremos con el valor por defecto. Las ocho primeras bloquean el CAD.

| # | Pregunta | Valor por defecto | Qué cambia |
|---:|---|---|---|
| 1 | ¿Qué sets hay que clasificar? | SPIKE Prime 45678 | EV3 o los modelos de misión obligan a repetir el análisis de tamaños |
| 2 | ¿Bastan 12 cajas por pasada? | Sí | Con 18 se pierden las piezas de más de 50 mm |
| 3 | ¿Empezamos por el nivel A? | Sí, preparado para B | Coste, impresión y orden de los ensayos |
| 4 | ¿El trómel es imprescindible o un objetivo opcional? | Opcional | Con trómel, la boca queda a 1,05–1,15 m del suelo en una mesa de 75 cm. Con C1, a 1,50 m |
| 5 | ¿Qué impresora hay disponible? | Una de 220 × 220 mm; los estatores se encargan | Con 256 mm se imprime todo. Con 180 mm hay que encargar también rotores y engranajes |
| 6 | ¿Hay forma de cortar y taladrar tableros? | Corte en tienda y taladro doméstico | Sin ella, conviene perfil 2020 |
| 7 | ¿Qué portátil se usará, con qué sistema y qué red? | Uno que pueda arrancar Ubuntu 24.04, con internet | Si no lo hay, vuelve el Orange Pi: unos 245 USD más |
| 8 | ¿Cuál es el presupuesto máximo? | 784 EUR, el prudente del nivel A | Decide si B es posible |
| 9 | ¿Quién la usará y con qué supervisión? | De 9 a 16 años, con un adulto | Protecciones, altura de la mesa y botón de parada |
| 10 | ¿El público es solo FLL? | No: también sus sucesores y robótica escolar | Duración y comunicación del proyecto |
| 11 | ¿Qué licencia tendrá el contenido propio? | La propuesta en este ADR | Sin licencia, nadie más puede reutilizarlo |
| 12 | ¿Escribimos a Basically? | Sí, antes de reutilizar nada de los cuatro repositorios sin licencia | También aclararía si un equipo puede recaudar fondos clasificando piezas |

## Consecuencias

Si se acepta:

- El CAD empieza por la base, la tolva sin compuerta y el soporte de los canales. El trómel se dibuja como módulo aparte.
- Los módulos de capa, la interfaz superior y la electrónica giratoria de V2 no serán compatibles.
- Hay que mantener cuatro cambios sobre el software de V2: aceptar menos de cinco motores, dirigir los descartes a la caja de revisión, enlazar C2 con C4 cuando falte C3 y añadir un perfil de firmware que reúna alimentador y tolva en la SKR Pico.

Si se rechaza, la alternativa más segura es construir una V2 de 1 capa tal como está publicada.

## Condiciones para pasar a `Accepted`

1. Respuesta a las preguntas 1 a 8, o aceptación expresa de sus valores por defecto.
2. Resultados de los [ensayos P1 a P5](../research/02-design-principles-and-cost-impact.md#9-pruebas-antes-del-cad), registrados en el diario.
3. Aprobación de la persona responsable del proyecto.

Mientras tanto se puede dibujar lo que necesitan los propios ensayos: la cuna y las aletas del trómel, la tolva de prueba y los soportes de los canales.
