# Devlog 001 · Arranque e investigación

Fecha: 2026-12-23. Fase: investigación previa al CAD.

**Resumen.** Estudiamos Sorter V2, la clasificadora de LEGO de Basically, y cambiamos el objetivo del proyecto: una máquina pequeña y barata para equipos de FIRST LEGO League (FLL). Salimos con siete principios de diseño, un análisis de costes y una propuesta de arquitectura. No se ha construido ni ensayado nada.

## Qué hicimos

1. **Elegir las fuentes.** Clonamos seis repositorios de `basicallysource`: `sorter-v2`, que es la referencia principal; `sorter`, la primera versión; y `sorter-wiring`, `foldable-bin-generator`, `yolo-trainer` y `labeler` como apoyo. Anotamos el commit de cada uno para que el análisis se pueda repetir.
2. **Reunir la geometría.** Del catálogo público de V2 salieron 107 STL, 3 DXF y 5 STEP de cajas.
3. **Conseguir el CAD.** La primera idea fue exportar los documentos públicos de Onshape con su API. Sus [condiciones](https://onshape-public.github.io/docs/auth/limits/) prohíben extraer datos de documentos públicos por medios automáticos, así que se descargaron a mano.
4. **Exportar dos veces.** Cuatro documentos se descargaron en versión normal y con las piezas ocultas. Mereció la pena: el archivo normal del canal C pesa 133 KB y no contiene ni el estator ni los rotores. El completo pesa 21 MB.
5. **Auditar.** Reconstruimos el coste de una V2 de una capa: 1.534 USD, dentro del rango que declara V2. También medimos qué piezas caben en camas de 180, 220 y 256 mm.

## El cambio de rumbo

Los números mostraron que quitar capas apenas abarata la máquina: pasar de tres a una ahorra unos 79 USD. Lo caro es la base fija, pensada para clasificar grandes volúmenes.

El proyecto se centró entonces en un caso concreto: un equipo de FLL que quiere devolver las piezas de sus sets a su sitio. Para un set SPIKE Prime bastan 12 cajas, es decir, una sola capa. Y con una sola capa sobran la compuerta, el servo y todos los cables que giran.

## Los siete principios y el trómel

La persona responsable propuso siete ideas de diseño. El [análisis](../research/02-design-principles-and-cost-impact.md) las respalda, con matices:

- **Las que más ahorran** son usar una sola capa sin servos, llevar las cargas a tableros planos y aprovechar una placa comercial y un ordenador que ya exista.
- **El trómel**, un tubo inclinado con una hélice en su interior, baja la boca de carga unos 40 cm. Pero cuesta unos 45 USD más que el canal al que sustituye y no hay ningún ensayo que lo respalde. Hay que hacer un prototipo antes de dibujar la máquina.
- **Dos ideas chocan.** No tocar los canales C y diseñar para camas de 220 mm no es posible a la vez: el estator mide 240 mm. Lo aceptamos como única excepción.

El nivel más sencillo se estima en 601 USD, un 61 % menos que V2, si el equipo ya tiene un portátil.

## Qué corregimos por el camino

- **Motores.** Trómel, C2, C3, C4 y tolva suman cinco, no cuatro. La SKR Pico solo mueve cuatro. O se quita C3, o el trómel lleva un motor de corriente continua.
- **Descartes.** Sin compuertas, el programa de V2 dejaría cada pieza descartada en la última caja usada. Hace falta un parche.
- **Lámparas.** La salida `FAN0` no sirve para alimentarlas, porque el firmware la enciende en cada arranque.
- **Licencias.** Solo dos de los seis repositorios declaran una.
- **FLL.** La temporada 2026–2027 será la última. Ampliamos el público a sus sucesores y a la robótica escolar con LEGO.

La lista completa, con los errores propios, está en la [metodología](../agents/methodology.md#sesión-1-qué-observamos).

## Qué queda abierto

- Doce preguntas en el [ADR 0001](../adr/0001-fll-scope-and-design-principles.md#preguntas-abiertas). Ocho bloquean el CAD.
- Todas las cifras de la máquina nueva son estimaciones, con un margen de ±20 % en los costes.

## Siguiente paso

1. Responder esas ocho preguntas o aceptar sus valores por defecto.
2. Ensayar la separación con dos caídas (P1) y la tolva sin compuerta (P4), que no necesitan electrónica nueva.
3. Montar un trómel a escala real y medir dosificación y ruido (P2 y P3).
4. Comparar una cámara barata con la 4K (P5).
5. Aceptar o cambiar el ADR 0001 con esos resultados.
