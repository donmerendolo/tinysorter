# 03 · Tambor invertido: arquitectura, física y coste

Fecha: 2026-12-24. Analiza el [boceto `idea-tinysorter`](../concepts/idea-tinysorter.pdf). Parte de la [auditoría de V2](01-sorter-v2-audit.md) y del [análisis de los siete principios](02-design-principles-and-cost-impact.md). Donde contradice a este último, vale lo que se dice aquí: los cambios están en la [sección 16](#16-correcciones-a-la-sesión-1).

**Etiquetas de evidencia**

- `[F]`: leído directamente en un archivo o una página.
- `[C]`: calculado por nosotros a partir de esos datos.
- `[E]`: estimación de ingeniería. Se indican los supuestos.

Los importes en USD no llevan impuestos y los importes en EUR incluyen un 21 % de IVA. El cambio es el de la sesión 1: 1 EUR = 1,0678 USD.

## 1. Resultado

La idea central aguanta los números. En V2 gira la tolva, cargada de servos, placas y cables. Aquí **gira el tambor de cajas, que es pasivo, y todo lo demás está quieto**. Así se consiguen a la vez dos cosas que la sesión 1 dio por incompatibles: varios niveles y nada móvil sobre algo móvil.

| Pregunta | Respuesta corta | Detalle |
|---|---|---|
| ¿Funciona la cinemática? | Sí, sobre el papel: 30 o 40 cajas, ningún cable que gire y giro continuo de 360° | [Sección 3](#3-la-arquitectura) |
| ¿Qué motor hace falta? | Un NEMA 17 con correa. Con 5 kg de LEGO da media vuelta en 3 s y le sobra par: entre 2,8 y 3,4 veces el necesario | [Sección 4](#4-el-tambor-masa-inercia-y-motor) |
| ¿Rebotarán las piezas? | Sí, si no se hace nada. Al cuarto nivel llegan a 3,2 m/s. Hacen falta forros blandos y un labio en cada caja | [Sección 5](#5-la-bajante-caída-aletas-y-rebote) |
| ¿Rechaza el tubo helicoidal las piezas grandes? | **Solo las anchas.** Una viga larga se tumba a lo ancho, cabe en el surco y sube | [Sección 9](#9-el-tubo-giratorio-con-tornillo-de-arquímedes-inverso) |
| ¿Cuánto cuesta? | **647 USD** todo nuevo y **437 USD** reutilizando lo habitual | [Sección 12](#12-cuánto-cuesta-y-por-qué) |
| ¿Y por caja? | **21,6 y 14,6 USD.** Todo nuevo, la V2 de 1 capa sale a 87 como poco, la de 3 capas a 35 y la propuesta de la sesión 1 a 50 | [Sección 12](#coste-por-caja) |

Lo que el boceto no evita: el alimentador de V2 encima, una máquina de 1,31 m de alto si se conserva C1 y unos 390 USD de suelo por debajo del cual no vemos camino.

No hay nada construido. Las cifras de coste tienen un margen de ±20 % `[E]`.

## 2. El boceto

![Boceto a mano: arriba, la torre hexagonal de V2 y una flecha hacia tinysort, un tambor redondo junto a un marco de aluminio. Abajo, la sección con el mástil, las cajas, la bajante con cuatro compuertas y el nivel inferior para piezas grandes](../concepts/idea-tinysorter.png)

[Original en PDF](../concepts/idea-tinysorter.pdf). Dice, literalmente `[F]`:

- «Estructura de aluminio extruido»: un portal rectangular cuya pata izquierda es el eje del tambor.
- «Piezas funcionales no son estructurales»: señala la bajante, que cuelga del portal y no lo sostiene.
- «Compartimentos que se pueden quitar y diseño ergonómico».
- «Nivel para piezas más grandes», debajo del todo.

El alimentador no aparece a propósito: se conservan los canales C de V2, fijos sobre la entrada de la bajante.

**Lo que el dibujo deja abierto.** Hemos trabajado con la lectura de la derecha, y conviene confirmarla:

| Duda | Lectura usada |
|---|---|
| ¿Cuántas columnas? Se ven cinco divisiones radiales | 6. Comparamos también 8 |
| ¿El mástil gira o está fijo? El tramo central se dibuja separado de sus extremos | Fijo. El tambor gira a su alrededor sobre rodamientos |
| ¿Cuatro o cinco cajas pequeñas por columna? Hay cuatro compuertas y cinco compartimentos; el último se estrecha | Cuatro niveles con compuerta |
| ¿Gira el nivel inferior? Está dibujado a los dos lados del eje | Sí, pero analizamos también una bandeja fija |

## 3. La arquitectura

### Quién gira y quién no

```text
                                                pieza, desde C4
        viga superior, perfil 2020                    |
 +----------------------------------------------------|-------------+
 |                        ||                          v             |
 |                        ||                    |          |        |
 |        +-----------+   ||   +-----------+    |          |        |
 |        |  nivel 1  |   ||   |  nivel 1  |    #          |        |  aleta 1, cerrada
 |        +-----------+   ||   +-----------+    |          |        |
 |        |  nivel 2  |   ||   |  nivel 2  |    #          |        |  aleta 2, cerrada
 |        +-----------+   ||   +-----------+    |        / |        |
 |        |  nivel 3  |   ||   |  nivel 3  |          /    |        |  aleta 3, abierta:
 |        |           |   ||   |           | <--    /      |        |  la pieza entra aquí
 |        +-----------+   ||   +-----------+    | /        |        |
 |        |  nivel 4  |   ||   |  nivel 4  |    #          |        |  aleta 4, cerrada
 |        +-----------+   ||   +-----------+    |          |        |
 |                        ||                                        |
 |   +----------------+   ||   +----------------------------+       |
 |   |     grande     |   ||   |           grande           |       |  sin aleta
 |   +----------------+   ||   +----------------------------+       |
 |                        ||                                        |
 +------------------------++----------------------------------------+
        base 2020      mástil fijo

     <-------- tambor: gira -------->           <- bajante: fija ->
```

Cada aleta tiene la bisagra en el borde inferior de su ventana. Cerrada, tapa la ventana y la pieza sigue bajando. Abierta, se apoya en la pared exterior y forma una rampa hacia la caja.

En el boceto, el mástil es la pata izquierda del portal. Aquí hemos añadido un apoyo exterior por el motivo que se explica en [Lo que se paga](#lo-que-se-paga).

```mermaid
flowchart LR
  subgraph FIJO["Fijo al bastidor: todo lo que lleva cable"]
    AL["Alimentador<br/>C1–C4 de V2"] --> BA["Bajante vertical"]
    BA --> A1["Aletas 1 a 4<br/>con servo fijo"]
    BA --> SA["Salida inferior<br/>sin aleta"]
    MO["NEMA 17 y correa"]
    SE["Sensor de referencia"]
  end
  subgraph GIRA["Gira: nada eléctrico"]
    CA["Cajas de los<br/>niveles 1 a 4"]
    GR["Cajas grandes"]
  end
  A1 --> CA
  SA --> GR
  MO -. mueve .-> GIRA
  SE -. lee una marca .-> GIRA
```

### Comparación

| | V2, 1 capa | V2, 3 capas | Sesión 1, nivel A | **Sesión 2, tambor invertido** |
|---|---|---|---|---|
| Qué gira | Tolva con compuerta, servo, placa y cable | Tres de ellas | Tolva sin compuerta | **Tambor con las cajas y su carga** |
| Niveles | 1 | 3 | 1 | **4 + 1 grande** |
| Cajas | 12 o 18 | 36 o 54 | 12 | **30** (6 columnas) **o 40** (8) |
| Servos | 1, giratorio | 3, giratorios | 0 | 4, **fijos** |
| Elementos móviles sobre algo móvil `[C]` | 5 | 15 | 0 | **0** |
| Cables planos que giran con la pila | 1 | 3 | 0 | **0** |
| Giro máximo | 350°, con tope `[F]` | 350° `[F]` | Continuo | **Continuo, por el camino corto** |
| Recorrido medio y máximo `[C]` | 119° y 330–340° | 119° y 330–340° | 90° y 180° | **90° y 180°** |
| Motores paso a paso | 5, uno de ellos NEMA 23 | 5 | 3, más 1 de continua | 5 NEMA 17, o 4 más 1 de continua |
| Planta | 784 × 836 mm `[C]` | 784 × 836 mm | 560 × 560 mm, más 450 del tubo | ≈ 680 × 680 mm; ≈ 560 × 600 con bandeja inferior fija `[E]` |
| Boca de carga sobre el suelo | 1,13 m `[C]` | 1,45 m `[C]` | 1,05–1,15 m, en una mesa | 1,31 m con C1; ≈ 0,88 m con tubo `[C]` `[E]` |
| Perfil 2020 | 10,9 m `[C]` | 18,5 m `[C]` | Ninguno | 7–10 m `[E]` |
| Orden de montaje | Torre cerrada y tolvas después `[F]` | Igual | Módulos | Tambor y bajante se montan y prueban en la mesa; se unen al final |
| Cambiar algo en el banco | Abrir la torre | Abrir la torre | Un solo nivel | Se cambia una aleta o una caja sin tocar el resto |
| Añadir un nivel | +12 o 18 cajas, 100–150 USD `[F]`, otro servo y otra placa que giran | Igual | Imposible sin compuerta | +6 u 8 cajas, ≈ 20 USD, 140 mm más de alto y otro servo fijo `[E]` |
| Evidencia | Construida y en uso | Construida y en uso | Ninguna | **Ninguna** |

En V2 contamos servo, compuerta, placa y embudo por capa, más los cables planos: uno hasta la base y otro entre cada dos tolvas. El recorrido medio es entre dos cajas al azar.

### Lo que se paga

La inversión no es gratis. Estos son los inconvenientes que no tiene V2:

1. **Gira la carga.** La tolva de V2 pesa siempre lo mismo. El tambor pesa más cuantas más piezas lleva, y puede quedar descompensado.
2. **La bajante está descentrada.** Queda a unos 230 mm del eje, así que hay que desplazar el alimentador o acercar la salida de C4.
3. **Cada nivel sube el alimentador** 140 mm.
4. **Un portal plano no sostiene el alimentador.** El boceto dibuja un marco de un solo plano. Con unos 6 kg encima hacen falta cuatro apoyos `[E]`. Por eso contamos 7–10 m de perfil y no los ≈ 2,8 m del portal.
5. **Hay un punto de corte** entre el borde fijo de cada ventana y los tabiques que pasan delante. El anillo llega a 0,6 m/s y empuja con entre 11 y 22 N `[C]`. Con menores cerca, necesita una pantalla y que el tambor se pare al abrirla `[E]`.

El concepto [`floating-chute-stack`][floating] de V2 busca lo mismo, sacar la electricidad de la pila giratoria, pero conserva la tolva que gira y su autor marca el accionamiento como de alto riesgo por falta de espacio `[F]`. Aquí ese problema desaparece porque el servo está al lado de su aleta.

Fuentes: [cómo está hecho el sorter][sorterdoc], [concepto de tolva flotante][floating], [primeros pasos][getting].

## 4. El tambor: masa, inercia y motor

### ¿6 u 8 columnas?

Dimensiones de partida `[E]`: tambor de 180 mm de radio con núcleo de 45 mm, cuatro niveles cada 140 mm y un anillo inferior de 190 a 300 mm de radio. La bajante mide 90 × 90 mm por dentro y 96 por fuera. Resultados `[C]`:

| | 6 columnas | 8 columnas |
|---|---:|---:|
| Ancho de la boca | 180 mm | 138 mm |
| Margen a cada lado de la bajante | 42 mm | 21 mm |
| Caja pequeña, con 60 mm de llenado | 0,95 L | 0,72 L |
| Caja grande, con 100 mm de llenado | 2,8 L | 2,1 L |
| Total de cajas | 30 | 40 |
| Caja pequeña, impresa de una pieza | Cama de 220 mm (justa en 180) | Cama de 180 mm |
| Caja grande, impresa de una pieza | No cabe ni en 256 mm | Solo en 256 mm |

**Recomendamos empezar con 6.** Tiene el doble de margen lateral, que es justo lo que perdona errores de posición, y menos piezas. Con 11 categorías y una de revisión, como pide un set SPIKE Prime, 30 cajas ya sobran.

### Masa e inercia

Fórmula del cilindro hueco: *I* = ½·*M*·(*R*² + *r*²). Supuestos `[E]`: placas y núcleo, 1,7 kg; cajas de cartón de 35 g y 90 g; cajas impresas de 80–100 g y 200–250 g; LEGO a granel, 0,40 kg/L. «En uso» son 5 kg de piezas, 1,8 de ellos en el anillo.

| Caso | Masa que gira | Inercia (kg·m²) | Par para 180° en 3 s | Par para 180° en 2 s |
|---|---:|---:|---:|---:|
| 6 columnas, cartón, vacío | 3,1 kg | 0,10 | 0,14 N·m | 0,32 N·m |
| 6 columnas, cartón, en uso | 8,1 kg | 0,27 | 0,38 N·m | 0,85 N·m |
| 6 columnas, impresas, en uso | 10,6 kg | 0,36 | 0,50 N·m | 1,12 N·m |
| 8 columnas, cartón, vacío | 3,5 kg | 0,12 | 0,16 N·m | 0,37 N·m |
| 8 columnas, cartón, en uso | 8,5 kg | 0,29 | 0,40 N·m | 0,90 N·m |
| 8 columnas, impresas, en uso | 10,9 kg | 0,37 | 0,51 N·m | 1,15 N·m |
| Todas las cajas llenas, impresas | ≈ 22 kg | 0,78 | 1,09 N·m | 2,46 N·m |

El par es el de un arranque y una frenada simétricos: α = 4θ/*t*². Dos conclusiones:

- **El número de columnas casi no influye** en la inercia. Influye la carga.
- **El anillo inferior aporta dos tercios.** Por cada kilo, cuesta 3,7 veces más mover el anillo que el tambor. Sin él, la inercia en uso baja a 0,09–0,12.

### Motor y transmisión

El NEMA 17 de V2 da 0,42 N·m parado `[F]`. Contamos con la mitad en movimiento `[E]`. Con una polea de 20 dientes y una rueda impresa de 188 (Ø120 mm), la reducción es de 9,4:1 y llegan **1,97 N·m** al tambor `[C]`. Al par de la tabla sumamos 0,2 N·m de rozamiento `[E]`.

| Situación | Media vuelta en 3 s | Media vuelta en 2 s |
|---|---|---|
| En uso, 5 kg | Sobra par: entre 2,8 y 3,4 veces el necesario | Entre 1,5 y 1,9 veces |
| Todas las cajas llenas | 1,5 veces | **No llega** |

**Un NEMA 17 basta.** V2 eligió el NEMA 23 para mover diez capas y dar una vuelta en menos de 3 s `[F]`. Aquí el giro típico es de 90° y tarda unos 2,1 s. El tambor no pasa de 20 rpm y el motor, de 190.

- **Precisión.** Un paso del motor son 0,19°, es decir, 0,6 mm en el borde `[C]`.
- **Oscilación al parar.** Motor y tambor forman un muelle de unos 11 Hz `[C]`. Hay que medir cuánto tarda en calmarse.
- **Referencia.** Como gira sin tope, puede pasar por el sensor en cualquier vuelta y corregir los pasos perdidos.

### Rodamientos, desequilibrio y mástil

- **Abajo, un plato giratorio** de 200 mm como el de V2 soporta todo el peso. V2 pide que aguante al menos 22,7 kg `[F]`: el doble de la masa en uso, pero sin margen con todas las cajas llenas. Un plato de 300 mm da margen y cuesta unos 20 USD.
- **Arriba, un rodamiento solo radial**, libre para deslizar en vertical. El 6806 que V2 compra en paquetes de 10, y del que gasta 4, tiene un agujero de 30 mm: por él pasa un perfil 2020, cuya diagonal mide 28,3 mm `[C]`. Sale de las sobras.
- **Una columna llena y las demás vacías** es el peor caso: 4,4 N·m de vuelco, que son 5,9 N en el rodamiento superior `[C]`.
- **La viga superior del boceto no es decorativa.** Con esa fuerza, un mástil 2020 sujeto solo por abajo se dobla 2,1 mm; apoyado en los dos extremos, 0,13 mm `[C]`.
- **También evita el cabeceo.** En V2, la pila sube y baja cerca de 1 mm por vuelta `[F]`. Ese milímetro, en un plato de 200 mm y sin guía superior, son 3,5 mm de vaivén a 0,7 m de altura `[C]`.

Fuentes: [motores de V2][motorsdoc], [plato giratorio][lazy], [cómo está hecho el sorter][sorterdoc].

## 5. La bajante: caída, aletas y rebote

### A qué velocidad llegan

*v* = √(2·*g*·*h*), desde la entrada de la bajante `[C]`. El primer nivel está a 100 mm.

| Nivel | Caída (paso 140) | Tiempo | Velocidad, paso 120 | **Paso 140** | Paso 160 |
|---|---:|---:|---:|---:|---:|
| 1 | 0,10 m | 0,14 s | 1,4 m/s | **1,4 m/s** | 1,4 m/s |
| 2 | 0,24 m | 0,22 s | 2,1 m/s | **2,2 m/s** | 2,3 m/s |
| 3 | 0,38 m | 0,28 s | 2,6 m/s | **2,7 m/s** | 2,9 m/s |
| 4 | 0,52 m | 0,33 s | 3,0 m/s | **3,2 m/s** | 3,4 m/s |
| Inferior | 0,70 m | 0,38 s | 3,5 m/s | **3,7 m/s** | 3,9 m/s |

El aire resta entre un 2 % (un ladrillo) y un 12 % (una placa plana de 6 × 6) `[C]`. El roce con las paredes resta algo más. No conviene contar con ninguno de los dos.

### El paso entre niveles lo fija la aleta

La aleta tiene que cruzar 90 mm de bajante y caber plegada dentro de su nivel, con 8 mm para la bisagra `[C]`:

| Paso | Largo de la aleta | Pendiente al abrir | Alto total del tambor |
|---:|---:|---:|---:|
| 120 mm | 112 mm | 37° | 730 mm |
| **140 mm** | **132 mm** | **47°** | **810 mm** |
| 160 mm | 152 mm | 54° | 890 mm |

V2 fijó sus rampas en 30° porque a 25° algunas piezas se paraban `[F]`. Los tres pasos lo superan. **Proponemos 140 mm.** V2 usa 160 porque inclina sus cajas `[F]`; aquí el fondo es plano.

### Reglas para las aletas

1. **La aleta se apoya, el servo no aguanta.** Una pieza de 15 g que se frena en 5 ms en el cuarto nivel aplica cerca de 1 N·m `[C]`, cinco veces el par de un micro servo. Ese golpe debe ir a la pared exterior.
2. **Dos posiciones estables.** Con la bisagra abajo, la gravedad mantiene la aleta cerrada contra el marco o abierta contra la pared. El servo solo la cambia de lado: unos 0,2 kgf·cm para 45 g `[C]`, la décima parte de lo que da un MG90S. Puede descansar sin corriente.
3. **Cerradas por defecto.** Si algo falla, la pieza acaba abajo.
4. **Solo una abierta a la vez.**
5. **La bajante mide más que la pieza.** Con 90 mm de ancho, una pieza de 80 mm no puede atascarse entre dos paredes. El embudo de V2 está pensado para piezas de 64 mm con 12 cajas y de 48 con 18 `[F]`.

V2 empezó con servos de 9 g y a veces se calaban con el peso de la compuerta `[F]`. Aquí la aleta es más ligera y se equilibra sola, pero por eso presupuestamos el MG995: cuatro cuestan 17,49 USD, unos 3 más que cuatro MG90S, y V2 ya compra ese paquete para usar uno.

### El rebote

| | Plástico duro (*e* = 0,6) | Forro blando (*e* = 0,3) |
|---|---:|---:|
| Rebote vertical tras caer 0,52 m | 187 mm | 47 mm |
| Velocidad con que vuelve del fondo de la caja | 1,0 m/s | 0,5 m/s |

Cálculo `[C]` con coeficientes de restitución supuestos `[E]`: no encontramos medidas para LEGO.

Los números explican lo que ya vio V2: al principio acertaba el 78 % de las caídas, y pasó a **20 de 20** con paredes más altas y una compuerta blanda `[F]`. No publica cifras de su geometría actual. Así que:

- Forro de goma EVA o TPU en la aleta **y en la pared del fondo** de cada caja. La pieza sale por la rampa a 2,3 m/s y cruza la caja en menos de una décima de segundo.
- Labio delantero de 45 mm como mínimo.
- Una pantalla curva y fija delante de las columnas vecinas, para que nada salte a la caja de al lado.
- En la salida inferior, una cortina de tiras flexibles.

### La rendija

Una placa LEGO mide 3,2 mm de grosor. Una holgura de 5 mm con ±2 mm de descentrado llega a 7: por ahí cae una placa de 1 × 1. **No se puede cerrar la rendija; hay que esconderla.** El borde de cada ventana pasa por encima del labio de la caja, como una teja, entre 10 y 15 mm. El descentrado cambia cuánto se solapan, no el hueco. Los tabiques entre columnas se retrasan 20 mm a esa altura para no chocar.

El error de posición preocupa menos: 1° son 3 mm, y hay 42 o 21 de margen.

**Regla:** el tambor no se mueve hasta que la pieza ha caído. Entre preparar (3 s como mucho), caer (0,4 s) y asentarse (0,5 s) pasan unos 4 s. A 4–7 piezas por minuto hay entre 8,6 y 15 s por pieza `[C]`, así que **el tambor no será el cuello de botella**.

Fuentes: [caídas y ángulos de V2][sorterdoc], [servos][servos].

## 6. El nivel para piezas más grandes

La pieza llega sola, sin compuerta: si ninguna aleta se abre, cae hasta abajo. Queda decidir qué la recoge.

| | Anillo giratorio de cajas (boceto) | Bandeja fija única |
|---|---|---|
| Categorías grandes | 6 u 8 | 1 |
| Cajas en total | 30 o 40 | 25 o 33 |
| Inercia en uso | 0,27–0,37 kg·m² | **0,09–0,12 kg·m²** |
| Diámetro | 600 mm | 360 mm, más la bandeja |
| Pieza sin identificar | Hay que girar antes hasta la caja de descarte | **Cae sin mover nada** |
| Corte de luz o fallo | La pieza cae en la caja que esté debajo | Cae en la bandeja |

La última diferencia pesa. V2 descarta así: abre todas las compuertas y deja caer la pieza al fondo **sin mover la tolva** `[F]`. La sesión 1 había perdido esa función y necesitaba un parche. **Una bandeja fija la recupera**, y en el programa solo cambia qué ángulo del servo significa «dejar pasar» `[E]`.

**Propuesta:** hacer el primer prototipo con bandeja fija y dejar el anillo como ampliación. Es un cambio de una pieza y no afecta al resto. Se aparta del boceto, así que la decisión queda abierta.

**Un límite que no cambia:** las cajas grandes no permiten piezas mayores. El tope de 80 mm lo ponen los canales C `[F]`. Este nivel sirve para lo que llena enseguida una caja pequeña, como marcos 5 × 7, ruedas o vigas de 7 a 9 módulos.

Fuentes: [`positioning.py`][positioning], [preparar el LEGO][preparing].

## 7. Las cajas

V2 gasta 2,1 kg y entre 55 y 60 horas en imprimir las cajas de una capa, y las ofrece también en cartón, con láser o a cuchilla `[F]`. Para 30 cajas (24 pequeñas y 6 grandes):

| | Impresas | Cartón plegado | Comerciales | **Mixtas** |
|---|---|---|---|---|
| Material | 3,9 kg · 70 USD `[E]` | ≤ 20 USD `[E]` | 65 EUR por 25 pequeñas | 0,9 kg y cartón · ≈ 36 USD `[E]` |
| Horas de impresora | ≈ 105 | 0 | 0 | ≈ 25 |
| Trabajo manual | Poco | 10–15 min por caja `[E]` | Ninguno | 10–15 min por caja |
| Encaje en el tambor | Perfecto | Bueno | **Malo** | Bueno |
| Ergonomía | La que se quiera | Básica | Correcta | La que se quiera en el frente |
| Duración | Alta | Las esquinas se gastan | Alta | Alta donde se agarra |

Con 40 cajas (32 y 8) las impresas suben a 4,2 kg y unas 115 horas.

- **Las cubetas comerciales no encajan** porque son rectangulares. En una columna de 60° cabe una de 100 × 86 mm, poco más de la mitad del sitio. Las de 100 × 150 mm obligan a un tambor de 242 mm de radio (6 columnas) o 275 (8), en lugar de 180 `[C]`. Cuestan 2,60 EUR cada una en paquetes de 25.
- **La caja mixta** es un cuerpo de cartón con un frente impreso de unos 30 g: asa, labio, etiqueta y borde curvo que encaja con el tambor. Pone el plástico solo donde toca la mano.
- **Qué entendemos por ergonómica:** se saca con una mano, se apoya plana en la mesa, tiene el fondo delantero curvo para recoger piezas con el dedo y lleva etiqueta.

**Propuesta:** empezar con cartón, imprimir una o dos cajas ergonómicas y decidir con ellas en la mano. En cualquiera de los casos, el interior trasero va forrado.

Fuente: [cajas de V2][bins].

## 8. El alimentador y la altura

Los canales C1–C4 se conservan como están en V2 y van fijos encima. C4 debe dejar caer la pieza sobre un embudo de unos 130 mm que termina en la bajante `[E]`. No hay ninguna junta giratoria entre los dos.

| Niveles | Alto hasta la placa del alimentador | Boca de carga con C1 | Boca con el tubo |
|---|---:|---:|---:|
| 2 + 1 | 0,53 m | 1,03 m | ≈ 0,60 m |
| 3 + 1 | 0,67 m | 1,17 m | ≈ 0,74 m |
| **4 + 1** | **0,81 m** | **1,31 m** | **≈ 0,88 m** |
| *V2 de 1 capa* | *0,63 m* | *1,13 m* | — |
| *V2 de 3 capas* | *0,95 m* | *1,45 m* | — |

Paso de 140 mm, 190 para el nivel inferior y 60 de entrada. C1 añade 0,50 m `[C]`; el tubo, unos 0,07 m, como en la sesión 1 `[E]`.

**Con cuatro niveles deja de ser una máquina de mesa.** Va al suelo. Con el tubo se carga a la altura de una encimera; con C1, a la altura del pecho de un adulto. Tres salidas si resulta alta:

- Quitar un nivel: 140 mm menos y 24 cajas.
- Bajar el paso a 120 mm: 80 mm menos, con rampas de 37°.
- Apoyar el alimentador en una mesa corriente de 72–75 cm y poner el tambor en el suelo, a su lado. Caben 3 + 1 niveles, o 4 + 1 con paso de 120. Ahorra unos 4 m de perfil, pero hay que unir bien las dos partes `[E]`.

## 9. El tubo giratorio con tornillo de Arquímedes inverso

### Por qué no es un trómel

La sesión 1 lo llamó «trómel», y es un error. Un trómel es un tambor perforado que criba. Este tubo no tiene agujeros: lleva una hélice pegada por dentro y sube las piezas al girar. Lo llamamos **tubo giratorio con tornillo de Arquímedes inverso** o **alimentador helicoidal de tambor**. Sustituye solo a C1.

### Por qué costaba 45 USD más, y cuánto cuesta de verdad

| Concepto | Sesión 1 | Qué pasaba | Ahora |
|---|---:|---|---:|
| Tubo de PVC de 200 mm | +44,7 | Una barra de 3 m a 41,90 EUR para usar medio metro. Además se contó con IVA | +13,9: la misma medida a 15,70 EUR |
| Rodillos y arrastre | +12,0 | Correcto | +12,0 |
| Motorreductor | +17,4 | Correcto | +17,4 |
| Motor de C1, que sobra | −11,0 | **Es lo único que se deja de comprar.** El resto de C1 sale de paquetes ya abiertos | −11,0 |
| Filamento | −18,0 | Una bobina | −18,0 |
| **Diferencia frente a C1, USD** | **+45** | | **+14** |

Con otras fuentes `[C]`:

| Cómo se consigue el tubo | Diferencia frente a C1 |
|---|---:|
| Barra nueva y motorreductor | +14 USD |
| Barra nueva, movida por el mismo NEMA 17 que movía C1 | +8 USD |
| Retal y motorreductor, en compra conjunta | +12 USD |
| Retal y NEMA 17 de C1, en compra conjunta | +6 USD |
| Tubo impreso por tramos con la hélice incluida: 1,3 kg y unas 35–40 h `[E]` | +18 USD |

**El precio deja de ser un argumento.** Lo que decide es si funciona.

### La geometría de una viga en un tubo

Una viga de longitud *L* tumbada a lo ancho toca la pared con sus dos extremos. Su centro queda separado una distancia llamada sagita: *s* = *R* − √(*R*² − (*L*/2)²). En milímetros `[C]`:

| Viga | *L* | Tubo Ø125 (*R* = 60) | Tubo Ø160 (*R* = 77) | Tubo Ø200 (*R* = 96) |
|---|---:|---:|---:|---:|
| 9 módulos, válida | 72 | 12,0 | 9,0 | 7,0 |
| Límite de V2 | 80 | 15,3 | 11,2 | 8,7 |
| **11 módulos** | **88** | 19,2 | 13,9 | **10,7** |
| **13 módulos** | **104** | 30,1 | 20,3 | **15,3** |
| **15 módulos** | **120** | No cabe a lo ancho | 28,9 | **21,1** |

La hipótesis de partida es que las piezas pequeñas viajan en el surco y las grandes, que no caben, resbalan hacia abajo. Con una aleta de 9 mm parece cumplirse: la sagita de una viga de 88 mm es mayor. **Pero la aleta no empuja el centro de la viga, empuja los extremos, y esos sí están dentro del surco.**

- **A lo ancho, sube.** En un tubo de 200 mm con aletas de 9 mm, el 61 % de una viga de 88 mm queda por debajo de la cresta; en una de 120 mm, el 26 % `[C]`. Basta para arrastrarla. Para saltar la aleta tendría que levantarse entre 10,3 y 11,9 mm, **más que un pasador, que solo necesita 9**.
- **A lo largo, resbala, si no se engancha.** Una viga más larga que el surco se apoya en las crestas y baja cuando la inclinación supera el rozamiento: entre 17° y 22° para plástico sobre plástico `[E]`. V2 vio piezas paradas hasta 25° `[F]`, así que tomamos 30°. Para que ningún extremo caiga en un surco, la viga debe apoyarse siempre en dos crestas: el paso tiene que ser **como mucho *L*/2**, o sea 44, 52 y 60 mm para las tres vigas.
- **De una orientación pasa a otra** rodando con las demás.

**El surco mide la segunda dimensión de la pieza, no la primera.** Una viga de 15 módulos tiene 120 mm de largo, pero solo 8 de ancho. Es la misma limitación que la sesión 1 encontró en los [agujeros de criba](02-design-principles-and-cost-impact.md#puede-cribar-las-piezas-grandes): en un set SPIKE Prime solo rechazarían 6 de las 32 piezas largas.

La sesión 1 agravaba el problema: pedía un paso de 100 mm o más para que cupiera cualquier pieza válida. En ese surco una viga de 88 mm entra **incluso a lo largo**, y las de 104 y 120, en diagonal.

Tampoco hay un paso que lo arregle todo. Con 44 mm se expulsan bien las vigas atravesadas, pero también se devuelven marcos 5 × 7 y placas de 6 de ancho, que son válidos. Con 55 mm estos suben, y las vigas de 88 y 104 pueden engancharse de punta.

### Caso por caso

Geometría ajustada: Ø200, paso 55 mm (50 útiles), aleta de 9 mm y 30° `[C]`, salvo lo marcado:

| Pieza | Medidas (mm) | Hélice de la sesión 1 | Hélice ajustada | Hélice ajustada y rasero a 16 mm |
|---|---|---|---|---|
| Pasadores, ejes cortos y ladrillos | < 72 | Suben | Suben | Suben |
| Marco 5 × 7, válido | 40 × 56 | Sube | Sube | Sube |
| Vigas de 11, 13 y 15 a lo ancho | 88–120 × 8 | **Suben** | **Suben** | Las frena |
| Las mismas, a lo largo | 88–120 × 8 | **Suben** | Resbalan; a veces se enganchan | Las frena, por solo 1 mm |
| Marco 7 × 11 | 56 × 88 | **Sube** | Se rechaza | Se rechaza |
| Marco 11 × 15 | 88 × 120 | **Sube** | Se rechaza | Se rechaza |
| Placa 6 × 12 | 48 × 96 | **Sube** | **Sube** | Dudoso: mide 16,1 |
| Placa 8 × 8, válida | 64 × 64 | Sube | Se devuelve sin motivo | Se devuelve |
| Rueda con neumático | Ø56 × 14 | **Sube** | **Puede subir rodando de canto** `[E]` | La frena; la goma puede trabarse |
| Neumático suelto | Varias | Sube | **Imprevisible** `[E]` | Riesgo de atasco |

**La goma va al revés de lo que se quiere.** Los valores para goma que vimos en un buscador van de 0,6 a 1,16 según la superficie, que equivalen a entre 31° y 49° `[C]`. A 30° un neumático no resbala: trepa. V2 ya avisa de que la goma se agarra y para la máquina `[F]`. Hay que apartarla a mano, con tubo o sin él.

**Las repeticiones juegan en contra.** Lo que resbala vuelve al depósito y lo intenta otra vez. Si una viga tiene un 5 % de posibilidades de subir en cada intento, tras 20 intentos habrá subido el 64 % de las veces, y tras 50, el 92 % `[C]`. No sirve que el rechazo sea probable; tiene que ser casi seguro.

### Cómo mejorar la idea

- **Añadir un rasero:** una lengüeta fija dentro del tubo, cerca de la salida, que aprovecha la sagita. En un tubo de 200 mm, una viga de 72 pasa por debajo de 15,0 mm y una de 88 necesita 16,9 en cualquier postura. Son 1,9 mm de ventana. En uno de 125 mm son 3,6: **el tubo pequeño distingue mejor** `[C]`. Debe ser flexible, para no trabar la goma. **Tiene un precio:** también frena piezas válidas más altas que la rendija, como un conector de 3 módulos (24 mm).
- **Aletas bajas**, de unos 9 mm, con la cresta redondeada y de 6 mm o más, para que no entre en los agujeros de las vigas (4,8 mm).
- **Una ventaja inesperada:** con aletas de 9 mm cada vuelta sube unos 3 cm³, más o menos una pieza `[C]` `[E]`. Podría dosificar solo, a 5–7 rpm, y eso era justo lo que más preocupaba en la sesión 1.

### Veredicto y ensayo

La hipótesis es **cierta para marcos, placas anchas y cuerpos voluminosos, falsa para vigas y peligrosa para la goma**. El tubo sigue mereciendo un prototipo por la altura de carga, unos 40 cm menos, pero **no sustituye a la plantilla de 80 mm**.

Montaje: cuna de tablero con ángulo ajustable, un tubo de 200 mm y otro de 125, hélices impresas intercambiables y un motor paso a paso. Entre 40 y 60 USD `[E]`.

| # | Ensayo | Cómo | Se acepta si |
|---:|---|---|---|
| T1 | Vigas | 10 de 88, 10 de 104 y 10 de 120 mm entre 200 piezas válidas. 30 min por hélice: paso 100 y aleta 15; paso 55 y aleta 9; paso 44 y aleta 9 | No sube ninguna viga |
| T2 | T1 con rasero | Rígido y de cepillo, a 16 mm (Ø200) y a 21 mm (Ø125) | No sube ninguna y no hay atascos |
| T3 | Válidas | 200 piezas de hasta 72 mm, con marcos 5 × 7 y placas 8 × 8 | El 95 % sube en menos de 3 min |
| T4 | Goma | Ruedas Ø56 y Ø88 con neumático y neumáticos sueltos | Ningún atasco en 30 min; se anota si suben |
| T5 | Dosificación | Contar piezas por vuelta entre 3 y 8 rpm, a 25°, 30° y 35° | De 0 a 2 por vuelta, el 90 % de las veces |
| T6 | Ruido | A 1 m, con y sin forro | 60 dB(A) o menos |

**Regla de decisión.** Si falla T1 pero se cumple T2, el rasero se queda. Si T2 también falla, el tubo es solo un cargador bajo y las vigas se apartan a mano. Si fallan T3 o T5, vuelve C1.

Fuentes: [ángulos de V2][sorterdoc], [piezas problemáticas][preparing], [rozamiento de la goma](https://us.misumi-ec.com/blog/coefficient-of-friction/).

## 10. Procesos de fabricación

**¿Los mismos que V2? Sí, y ninguno más difícil.** El único material nuevo es el tubo comercial, y solo si el alimentador helicoidal supera sus ensayos.

| Proceso | V2 | Tambor invertido | Regla |
|---|---|---|---|
| Perfil 2020 | 45 cortes y 10,9 m, 1 capa `[C]` | Unos 20 cortes, 7–10 m `[E]` | Solo cortes a 90°, pedidos a medida |
| Impresión 3D | 263 piezas, 10,6 kg y 351 h sin cajas; cama de 256 mm `[C]` `[F]` | 4,6 kg y unas 145 h: 3,7 del alimentador y 0,9 nuevos `[C]` `[E]` | Solo piezas que guían, giran o encajan |
| Tablero | Placa superior de unos 672 × 770 mm `[F]` | Placa del alimentador de 9 mm; discos y bajante de 3 mm | Cortes rectos. Un octógono es un cuadrado sin esquinas |
| Cartón | Cajas, con láser o a cuchilla `[F]` | Igual | El láser es opcional |
| Láser o CNC | Opcionales: jaula de cable, placa y cajas `[F]` | Opcionales | **Nunca obligatorios** |
| Tubo comercial | No | PVC de 125 o 200 mm, si pasa los ensayos | Un corte recto |
| Tornillería | 18 medidas y 115 insertos `[C]` | M3 en 3 largos, M5 en 1 y tuercas | Sin insertos térmicos ni soldador para la mecánica |
| Torno, soldadura o moldes | No | No | — |

**Qué cabe en cada impresora** `[C]`:

| Cama | Lo nuevo | El alimentador de V2 |
|---|---|---|
| 180 mm | Todo, con 8 columnas y cajas grandes de cartón | **No**: ni estatores, ni rotores, ni engranajes |
| 220 mm | Todo, salvo las cajas grandes impresas | Todo, menos los 4 estatores (Ø240) y el soporte de motor, que se puede rediseñar |
| 256 mm | Todo, salvo las cajas grandes de 6 columnas | Todo |

Conservar los canales C hereda ese límite. Un equipo con una cama de 220 mm tendrá que encargar los estatores.

Fuentes: [imprimir las piezas][printing], [por qué cada pieza se hace así][printed].

## 11. Electrónica: decisión abierta

**No elegimos placa.** La mecánica no depende de ella: basta con reservar un hueco de 200 × 120 mm y llevar cada cable con conector.

Lo que cualquier opción debe cubrir:

| Necesidad | Cantidad |
|---|---|
| Motores paso a paso | **5**: C1, C2, C3, C4 y tambor. Son 4 si el tubo lleva un motor de continua |
| Servos fijos | 4, uno por aleta |
| Lámparas LED de 24 V | 3, unos 27 W en total |
| Entradas | 1 sensor de referencia, y 1 de reserva |
| Deseable | Detección de bloqueo (StallGuard) |

| Familia | Ejes | Servos en la placa | Salidas de potencia | Detección de bloqueo | Placa sola | Con drivers | A tener en cuenta |
|---|---:|---|---|---|---:|---:|---|
| **SKR Pico** (RP2040) | 4 | 1 | Cama, calentador y ventiladores | Sí, con puentes compartidos con los finales de carrera | 35 EUR | Trae 4 | Falta un eje para C1–C4 y tambor |
| **Dos SKR Pico** | 8 | 2 | El doble | Igual | 71 EUR | Trae 8 | Así funcionaron las primeras V2, y su firmware conserva el perfil `[F]` |
| **MKS TinyBee** (ESP32) | 5 | 1 | 3 calentadores y 2 ventiladores | No: solo STEP/DIR | 17,50 EUR | 52 EUR | Tiene WiFi. Es la que usa nuestro presupuesto Económico |
| **BTT Manta M5P** (STM32G0) | 5 | 1 | 3 calentadores y 3 ventiladores regulables | Sí, con puentes | 71 EUR | 106 EUR | Pensada para llevar además un pequeño ordenador |
| **BTT SKR 3** (STM32H7) | 5 | 1 | 3 calentadores y 3 ventiladores regulables | Con drivers TMC | ≈ 76 EUR | ≈ 111 EUR | [3DJake](https://www.3djake.com/bigtreetech/skr-3) ya no la vende `[F]` |
| **BTT Octopus V1.1** (STM32F4) | 8 | 1 | Cama, 4 calentadores y 6 ventiladores regulables | Sí | 67 EUR | 101 EUR | Sobran tres ejes. Es la más grande |
| **Arduino Mega + RAMPS 1.4** | 5 | Varios | 3 | No con los drivers del kit | — | ≈ 30 EUR | Diseñada para 12 V: a 24 V hay que modificarla. Muy documentada |
| **Placa propia de V2** (RP2040) | 5 | 16, integrados | 2 para lámparas | Sí, en los 5 ejes | Sin precio publicado | — | Es la que usa hoy el firmware de V2 |
| **Micro y módulos sueltos** | Los que se quieran | Los que se quieran | Módulos MOSFET | Opcional | — | ≈ 50 USD `[E]` | La más didáctica y la que más puede fallar por cableado |

«Con drivers» suma cinco TMC2209 a 6,99 EUR. Los servos los resuelve en todas un módulo **PCA9685** de 16 canales, el mismo chip que usa V2 `[F]`, por unos 9 USD.

Especificaciones leídas en la página de cada producto o en su repositorio `[F]`. Los precios marcados con «≈» y el de la TinyBee se vieron en resultados de buscador, y no incluyen envío.

**Cómo elegir, sin prisa**

1. Contar ejes, después de decidir entre C1 y el tubo.
2. Ver quién va a programarla y con qué se siente cómodo. El firmware de V2 está escrito para RP2040; otra familia obliga a adaptarlo.
3. Decidir si la detección de bloqueo es imprescindible.
4. Mirar el precio al final. Con drivers, entre la TinyBee y la SKR 3 hay unos 60 EUR: menos del 10 % de la máquina.

**Los solenoides** quedan descartados de momento. V2 los pensó y no llegó a probarlos: necesitan muelle de retorno y cuestan más `[F]`.

Fuentes: [SKR Pico](https://www.3djake.com/bigtreetech/skr-pico), [Manta M5P](https://www.3djake.com/bigtreetech/manta-m5p) y [Octopus](https://www.3djake.com/bigtreetech/octopus) en 3DJake, [SKR 3](https://github.com/bigtreetech/SKR-3), [MKS TinyBee](https://github.com/makerbase-mks/MKS-TinyBee), [RAMPS 1.4](https://reprap.org/wiki/RAMPS_1.4), [placa de V2][pico], [servos de V2][servos].

## 12. Cuánto cuesta y por qué

### Por qué la sesión 1 daba 601 USD

La sospecha era razonable. Hemos abierto esa cifra partida a partida:

| Qué había dentro de los 601 USD del nivel A | USD |
|---|---:|
| Lo que la máquina lleva puesto | 422 |
| Tablero entero, del que se usa un tercio | 43 |
| Cable, LED y conectores que sobran | 39 |
| Barra de tubo de 3 m, de la que se usa medio metro | 37 |
| Tornillos que sobran | 34 |
| Rodamientos, ventiladores y filamento que sobran | 25 |
| **Total** | **601** |

El reparto es `[C]`, con redondeo; las fracciones de cable y tornillería son `[E]`. **El 30 % no estaba en la máquina, sino en una caja de sobras.** El nivel B sumaba otros 131 USD, y 89 eran una cámara 4K nueva. El presupuesto prudente añadía 130 más de imprevistos y envíos.

Además había un error nuestro: el tablero y el tubo se convirtieron a dólares **con el IVA incluido**. Son 19 USD de más en los niveles A y B.

Pero hay una parte que no baja. Una clasificadora lleva cinco motores con sus drivers, una fuente, tres cámaras, un bastidor y casi 5 kg de plástico. La fuente de 43 USD es cara a propósito: está certificada y evita que un equipo de menores manipule tensión de red. Ahí no conviene recortar.

### Dos configuraciones

| | **Económico** | **Ergonómico** |
|---|---|---|
| Cajas | 30: 6 columnas × (4 + 1), de cartón | 40: 8 columnas × (4 + 1), impresas |
| Alimentador | C1–C4 de V2 | Tubo helicoidal y C2–C4 |
| Cámaras | 3 OV9732 | 3 OV9732 y una IMX415 4K |
| Placa | De 5 ejes, gama baja | De 5 ejes, gama media |
| Plástico `[C]` `[E]` | 4,6 kg · unas 145 h | 8,1 kg · unas 245 h |

Las dos llevan perfil 2020 cortado, tambor pasivo, bajante con 4 servos fijos y el portátil del equipo.

### Dos formas de comprar

- **(a) Todo nuevo, en paquetes enteros.** Es la misma base que los 1.400–1.700 USD de V2.
- **(b) Aprovechando lo habitual.** Tres equipos compran juntos. Ya se tienen hub USB, cable, retales de tablero y de tubo, y cartón. Solo se paga el filamento gastado, a precio de marca genérica. **Todo lo demás se paga**: motores, drivers, cámaras, fuente, perfil y servos.

| Partida | Económico (a) USD | EUR | Económico (b) USD | EUR | Ergonómico (a) USD | EUR | Ergonómico (b) USD | EUR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Motores y servos | 72 | 47 | 72 | 42 | 61 | 47 | 61 | 37 |
| Placa, drivers y ventilador | 60 | 73 | 54 | 73 | 90 | 119 | 84 | 119 |
| Hub y cables USB | 21 | 24 | 0 | 0 | 21 | 24 | 0 | 0 |
| Cámaras | 30 | 32 | 30 | 32 | 119 | 121 | 119 | 121 |
| Fuente de 24 V y reductor | 64 | 78 | 57 | 66 | 64 | 78 | 57 | 66 |
| Rodamientos y plato | 41 | 52 | 31 | 43 | 41 | 63 | 33 | 50 |
| Tornillería | 55 | 48 | 34 | 33 | 55 | 48 | 34 | 33 |
| Perfil, tableros y pantalla | 117 | 132 | 71 | 81 | 117 | 132 | 71 | 81 |
| Tambor, bajante y correa | 30 | 34 | 16 | 18 | 30 | 34 | 16 | 18 |
| Cable y LED | 47 | 61 | 22 | 25 | 72 | 102 | 37 | 42 |
| Tubo helicoidal | — | — | — | — | 43 | 49 | 29 | 33 |
| Cajas de cartón | 20 | 23 | 0 | 0 | — | — | — | — |
| Filamento | 90 | 102 | 49 | 56 | 162 | 184 | 86 | 97 |
| **Total** | **647** | **705** | **437** | **468** | **876** | **999** | **629** | **697** |
| Con 15 % de imprevistos y 40 USD de envíos | 784 | 856 | 543 | 584 | 1.047 | 1.195 | 763 | 847 |

Entre el 12 % y el 18 % de los totales (a) es estimado `[E]`; el resto son precios de catálogo o de tienda. Los totales pueden variar en una o dos unidades por el redondeo. No incluyen impresora ni herramientas. **Los envíos pueden pesar más de 40 USD** si se compra en seis o siete tiendas.

### Coste por caja

| Configuración | Cajas | (a) USD | EUR | **USD/caja** | EUR/caja | (b) USD | EUR | **USD/caja** | EUR/caja |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V2, 1 capa | 12 o 18 | 1.568 | 1.728 | **131 u 87** | 144 o 96 | 983 | 1.051 | **82 o 55** | 88 o 58 |
| V2, 3 capas | 36 o 54 | 1.915 | 2.125 | **53 o 35** | 59 o 39 | 1.272 | 1.373 | **35 o 24** | 38 o 25 |
| Sesión 1, nivel A | 12 | 601 | 647 | **50** | 54 | 345 | 378 | **29** | 31 |
| **Económico** | 30 | 647 | 705 | **21,6** | 23,5 | 437 | 468 | **14,6** | 15,6 |
| **Ergonómico, 8 columnas** | 40 | 876 | 999 | **21,9** | 25,0 | 629 | 697 | **15,7** | 17,4 |
| Ergonómico, 6 columnas | 30 | 858 | 979 | 28,6 | 32,6 | 626 | 694 | 20,9 | 23,1 |

- V2 incluye aquí sus cajas impresas, que la sesión 1 dejaba fuera. En la vista (b) también le quitamos el Orange Pi, para comparar en igualdad; V2 documenta la instalación en un Linux corriente `[F]`.
- V2 de 3 capas está reconstruida con su catálogo `[C]`. El perfil y las placas de capa añadidas son `[E]`. V2 declara 1.400–1.700 USD con una capa y 100–150 más por cada una `[F]`, es decir, entre 1.600 y 2.000 con tres: nuestro total cae dentro.
- **La sesión 1 abarató la máquina, pero no tanto cada caja:** 50 USD, casi lo mismo que una V2 de 3 capas con 36 cajas y más que con 54. Lo caro es la base, y repartirla entre 12 cajas es un mal negocio. Por 46 USD más que el nivel A, el Económico da 30 cajas y conserva las tres caídas que separan las piezas. El nivel A figura como se publicó; sin el error de IVA serían 582 USD, 48,5 por caja.
- Las cajas no son iguales. La de tercio de V2 es mayor (184 × 105 × 147 mm por fuera, la central) `[C]`. El coste por caja favorece a quien las hace pequeñas.
- Con bandeja inferior fija son 25 cajas: 25,9 USD cada una en (a) y 17,5 en (b).

### Adónde va cada dólar

```mermaid
pie showData
    title Económico, todo nuevo: 647 USD
    "Alimentador C1–C4" : 203
    "Electrónica, fuente y cables" : 169
    "Bastidor y pantalla" : 145
    "Tambor, bajante y cajas" : 130
```

**La idea nueva es la parte más barata: 130 USD por 30 cajas.** Casi un tercio es el alimentador que hemos decidido no tocar. No hay una partida culpable: ninguna línea pasa de 90 USD.

<details>
<summary>Lista del Económico, línea a línea, en paquetes enteros</summary>

| Artículo | Se usan | Se compra | USD | EUR | Etiqueta |
|---|---:|---|---:|---:|---|
| Motor NEMA 17 | 5 | Sueltos; en Europa, de 3 en 3 | 54,95 | 28,70 | `[C]` |
| Servo MG995 | 4 | Paquete de 4 | 17,49 | 17,99 | `[C]` |
| Placa de 5 ejes, gama baja | 1 | 1 | 15,44 | 17,50 | `[F]` |
| Driver TMC2209 | 5 | Paquete de 5 | 26,99 | 34,95 | `[C]` |
| Módulo PCA9685 | 1 | 1 | 8,89 | 10,07 | `[F]` |
| Ventilador de 24 V | 1 | Paquete de 5 | 8,99 | 9,98 | `[C]` |
| Hub y cables USB | 1 | 1 | 21,00 | 23,80 | `[E]` |
| Cámara OV9732 | 3 | Paquete de 3 | 29,99 | 32,00 | `[C]` |
| Fuente GST120A24, 24 V y 120 W | 1 | 1 | 42,90 | 48,61 | `[F]` |
| Cable de red | 1 | 1 | 6,94 | 11,90 | `[C]` |
| Conector de alimentación | 1 | 1 | 5,00 | 5,67 | `[E]` |
| Reductor de 24 a 5 V | 1 | 1 | 8,99 | 11,79 | `[C]` |
| Rodamiento 6806 | 6 | Paquete de 10 | 16,19 | 16,78 | `[C]` |
| Rodamiento 608 | 4 | Paquete de 20; en Europa, de 10 | 6,99 | 10,30 | `[C]` |
| Plato giratorio de 200 mm | 1 | 1 | 17,99 | 25,38 | `[C]` |
| Tornillo M3 en 3 largos | 98 | 3 cajas | 19,47 | 16,52 | `[C]` |
| Tuerca M3 | 40 | 100 | 8,14 | 4,19 | `[C]` |
| Tornillo M5×12 | 60 | 2 × 50; en Europa, 100 | 17,58 | 11,99 | `[C]` |
| Tuerca en T M5 | 60 | 100; en Europa, 120 | 9,99 | 14,99 | `[C]` |
| Perfil 2020 cortado | 9 m | 9 m a 4,92 EUR/m | 39,11 | 44,28 | `[F]` |
| Escuadras 2020 | 20 | Paquete de 20 | 12,00 | 13,60 | `[E]` |
| Contrachapado de 9 mm | ¼ de hoja | 1 hoja de 122 × 244 cm | 31,77 | 36,00 | `[F]` |
| MDF de 3 mm | 0,4 de hoja | 1 hoja de 122 × 244 cm | 7,67 | 8,69 | `[F]` |
| Pantalla transparente | 1 | 1 | 20,00 | 22,66 | `[E]` |
| Pies | 1 juego | 1 | 6,00 | 6,80 | `[E]` |
| Núcleo del tambor | 1 | 1 | 8,00 | 9,07 | `[E]` |
| Forro y ejes de las aletas | 1 | 1 | 7,00 | 7,93 | `[E]` |
| Polea de 20 dientes | 1 | Paquete de 5 | 10,00 | 11,33 | `[E]` |
| Correa GT2 cerrada, ≈ 560 mm | 1 | 1 | 5,20 | 5,89 | `[F]` |
| Tira LED de 24 V | 3 aros | Rollo | 9,99 | 19,63 | `[C]` |
| Conector de tira | 3 | 3 | 4,77 | 5,97 | `[C]` |
| Final de carrera | 1 | Paquete de 6 | 7,99 | 9,99 | `[C]` |
| Cable de seis colores | 1 juego | 1 | 15,79 | 15,85 | `[C]` |
| Conectores varios | 1 | 1 | 8,00 | 9,07 | `[E]` |
| Cartón y cola | 30 cajas | 1 | 20,00 | 22,66 | `[E]` |
| Filamento | 4,6 kg | 5 bobinas a 18 USD | 90,00 | 101,99 | `[C]` `[E]` |
| **Total** | | | **647** | **705** | |

El precio europeo de los motores es una oferta que recoge V2: tres por 11,86 EUR más IVA. Si no está disponible, la siguiente cuesta 23,99 EUR y el total sube 19.

</details>

### Qué baja la factura y qué no

De 647 a 437 USD hay 210 `[C]`:

| Palanca | Ahorro |
|---|---:|
| Usar lo que ya hay: hub, cable, retales y cartón | 117 USD |
| Comprar entre tres equipos | 52 USD |
| Filamento genérico, y solo los kilos gastados | 41 USD |

Otras cifras útiles:

- **Con el tubo helicoidal** en lugar de C1, el Económico pasa a 661 USD (a) y 450 (b).
- **Con una placa de gama media**, como la Manta M5P, son 30 USD más.
- **La cámara 4K** suma 89 USD al Económico. Depende del ensayo P5.
- **Una webcam que ya se tenga** apenas ahorra aquí, porque las OV9732 se venden de tres en tres a 10 USD cada una. En el Ergonómico podría evitar la 4K.
- **Sin un portátil propio** hay que añadir unos 245 USD, según la sesión 1.
- **Si el filamento ya está pagado**, el Económico (b) baja a unos 388 USD. **Por debajo de ahí no vemos camino** sin quitar canales, cámaras o seguridad eléctrica.
- **Imprimir las cajas** cuesta unos 50 USD más que hacerlas de cartón, y más de 100 horas de impresora.

### De dónde salen los precios

Las partidas `[C]` usan el [catálogo de V2][catalog], con el vendedor más barato en cada región. Los demás:

| Artículo | Precio | Cómo se leyó |
|---|---|---|
| Perfil 2020, ranura 6 | 4,07 EUR/m sin IVA, [Motedis](https://www.motedis.es/en/Profile-20x20-B-type-slot-6) | En la página |
| Correa GT2 de 560 mm | 5,20 USD, [Phidgets](https://www.phidgets.com/?prodid=822) | En la página |
| Manta M5P, para la gama media | 45,50 USD, [TinyMachines](https://www.tinymachines3d.com/products/bigtreetech-manta-m5p); 70,57 EUR, [3DJake](https://www.3djake.com/bigtreetech/manta-m5p) | Buscador; en la página |
| MKS TinyBee, para la gama baja | 17,50 EUR, [TinyTronics](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/makerbase-tinybee-3d-printer-motherboard-esp32) | Buscador |
| PCA9685 | 8,89 USD, [Walmart](https://www.walmart.com/ip/17526473022); 14,95 USD, [Adafruit](https://www.adafruit.com/product/815) | Buscador |
| Tubo de PVC de 200 mm × 3 m | 15,70 EUR, [Obramat](https://www.obramat.es/productos/tubo-200mm-3m-pvc-25073181.html) | Buscador |
| Contrachapado de 9 mm y MDF de 3 mm | 36 EUR y 8,69 EUR, Obramat ([1](https://www.obramat.es/productos/tablero-contrachapado-de-pino-fenolico-244x122x0-9cm-25150650.html), [2](https://www.obramat.es/productos/tablero-mdf-244x122x0-3cm-10001481.html)) | Buscador |
| Cubetas de 100 × 75 × 150 mm | 65,09 EUR las 25, [RS](https://es.rs-online.com/web/p/gavetas/6173176) | Buscador |
| Plato giratorio de 300 mm | 19,99 USD, [VXB](https://smallbearings.com/products/300mm-lazy-susan-aluminum-hardware) | Buscador |
| Cuatro micro servos MG90S | ≈ 14 USD, [eBay](https://ebay.com/itm/144065065892) | Buscador |
| Arduino Mega, RAMPS 1.4 y 5 drivers | 30,36 EUR, [eBay](https://www.ebay.de/itm/162198352704) | Buscador |
| SKR 3 | 66,68 USD en oferta, [BIQU](https://biqu.equipment/products/bigtreetech-btt-skr-3-control-board-for-3d-printer) | Buscador |
| Filamento PLA genérico | 11,99 EUR/kg, [Geizhals](https://geizhals.de/sunlu-pla-a3682828.html) | Buscador |
| Fuente y motorreductor | Los de la [sesión 1](02-design-principles-and-cost-impact.md#precios-nuevos-utilizados) | Buscador |

«Buscador» quiere decir que solo vimos el resultado de búsqueda, no la página. Hay que confirmarlos antes de comprar.

## 13. Para quién

El público se amplía. No todos necesitan lo mismo:

| Público | ¿Encaja? | A tener en cuenta |
|---|---|---|
| Equipos de FLL | Sí | La temporada 2026–2027 es la última en su formato actual `[F]` |
| **LEGO League** | Sí | La anunció LEGO Education. Empieza en agosto de 2027, para edades de 5 a 16 años. Desde 2028–2029 exigirá sus kits de Computer Science & AI, pero **permitirá cualquier pieza LEGO en las construcciones** `[F]` |
| WRO | Los equipos que construyen con LEGO | Desde 2025 su categoría RoboMission admite robots de cualquier material a nivel internacional `[F]` |
| Clubes escolares y particulares | Sí | Con altura y pantalla adecuadas para menores |
| **Pequeñas tiendas de BrickLink** | **Con dos reservas** | Licencia y ritmo |

Sobre las tiendas:

- **Licencia.** Usar una máquina construida con los diseños de V2 para obtener ingresos es un uso comercial y **requiere licencia de Basically** `[F]`. Afecta a cualquiera que conserve los canales C o el programa. Mientras no se aclare con ellos, no podemos presentar la máquina como apta para tiendas.
- **Ritmo.** A 4–7 piezas por minuto, 10.000 piezas son entre 24 y 42 horas `[C]`. Con 30 o 40 cajas sirve para una primera separación, no para dividir por referencia y color.

**Datos reales.** Habrá diseños de dos años de un equipo de FLL en `/private/`, una carpeta que Git ignora y que **nunca se publicará**. Servirán para saber qué piezas y colores se repiten y repartir las cajas con datos. Falta acordar qué estadísticas agregadas se pueden publicar.

Fuentes: [LEGO League](https://education.lego.com/en-us/lego-league/program-update/), [reglas de WRO RoboMission 2026](https://wro-association.org/wp-content/uploads/WRO-2026-RoboMission-General-Rules.pdf), [`CONTRIBUTING.md` de V2][contributing].

## 14. Aparcado para la fase de software

Partimos de `sorter-v2` y no dejamos que el programa condicione la mecánica. Para no olvidarlo:

- Giro continuo por el camino más corto, sin el tope de 350°.
- Abrir la aleta y girar el tambor a la vez; soltar la pieza cuando los dos hayan terminado.
- Esperar a que caiga: *t* = √(2*h*/*g*), hasta 0,38 s, más el tiempo de asentarse.
- Descartes: con bandeja fija vale lo que hace V2. Con anillo giratorio hay que elegir antes una caja.
- Aceleración según la carga estimada del tambor.
- Volver a la referencia en cada vuelta posible.
- Repartir las categorías más frecuentes en columnas vecinas, y un botón para acercar una caja al frente.
- Adaptar el firmware si la placa elegida no lleva RP2040, y el alimentador si entra el tubo.

## 15. Ensayos de la mecánica

Los umbrales son propuestas `[E]`. Sustituyen a [P4, P10 y P11 de la sesión 1](02-design-principles-and-cost-impact.md#9-pruebas-antes-del-cad), y los del tubo (T1–T6), a P2 y P3. P1 deja de hacer falta si se conservan las tres caídas. P8 y P9 esperan a que haya placa. El resto sigue en pie.

| # | Pregunta | Montaje mínimo | Se acepta si |
|---:|---|---|---|
| **D1** | ¿Entran y se quedan? | Bajante de cartón de 0,7 m, una aleta y una caja a cada altura | 196 de 200 en su caja, por nivel |
| **D2** | ¿Cuánto ayuda el forro? | D1 con y sin EVA, grabado a 240 imágenes por segundo | Ninguna pieza sale de la caja |
| **D3** | ¿Se cuela algo por la rendija? | Labio solapado y 100 placas 1 × 1, azulejos y pasadores | Ninguna |
| D4 | ¿Puede el NEMA 17? | Tambor lastrado con 5, 10 y 16 kg | 1.000 giros sin perder pasos; quieto en 0,5 s |
| D5 | ¿Aguanta descompensado? | 2,7 kg en una sola columna | ≤ 2 mm de vaivén en la boca |
| D6 | ¿Es rígido el bastidor? | 10 N de lado sobre la bajante, con 6 kg encima | ≤ 1 mm |
| D7 | ¿Micro servo o MG995? | 10.000 aperturas de cada uno | Ningún bloqueo |
| D8 | ¿Qué caja prefieren? | Cartón, mixta e impresa, usadas por estudiantes | Decide el equipo |

**D1 a D3 se pueden hacer mañana con cartón, cinta y un móvil.** Son los que pueden tumbar la idea.

## 16. Correcciones a la sesión 1

| Decía la sesión 1 | Ahora |
|---|---|
| Para no poner nada móvil sobre algo móvil hay que quedarse con una capa | Basta con hacer girar las cajas en lugar de la tolva |
| Lo llamaba «trómel» | No criba. Es un tubo giratorio con tornillo de Arquímedes inverso |
| El tubo cuesta 45 USD más que C1 | Entre 6 y 18 más |
| El paso de la hélice debe ser de 100 mm o más | Con ese paso suben también las vigas de 88 a 120 mm. Para rechazarlas hay que bajar a unos 44–55 mm |
| Los importes en USD no llevan impuestos | El tablero y el tubo sí los llevaban: 19 USD de más en A y B |
| Comparaba solo totales | El coste por caja cambia la comparación: el nivel A sale a 50 USD y una V2 de 3 capas con 54 cajas, a 35 |
| Se pierde la bandeja de descarte y hace falta un parche | Una bandeja inferior fija la recupera |
| Una SKR Pico | La placa queda abierta |

El documento 02 se conserva como estaba.

## 17. Límites del análisis

- **No hay prototipo.** Restitución, rozamiento, densidad a granel y masas de las cajas son estimaciones.
- Las dimensiones salen de un boceto sin cotas. Cambiarán.
- El modelo de la viga en el tubo es estático. No describe cómo ruedan 200 piezas juntas; para eso está el ensayo T1.
- No hemos calculado la rigidez de las uniones del bastidor, que suele mandar más que la del perfil.
- Muchos precios se vieron solo en un buscador.

Las decisiones que se derivan de este análisis están en el [ADR 0002](../adr/0002-inverted-drum-architecture.md).

[sorterdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/sorter.md
[floating]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/concepts/floating-chute-stack.md
[getting]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/getting-started.md
[motorsdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/motors.md
[servos]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/servos.md
[lazy]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/parts/lazy-susan.md
[positioning]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/distribution/positioning.py
[preparing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/preparing-lego.md
[bins]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/install-bins.md
[printing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/printing.md
[printed]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[pico]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/pico.md
[catalog]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/src/lib/data/catalog.generated.json
[contributing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/CONTRIBUTING.md
