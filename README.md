# tinysorter

**Una clasificadora de piezas LEGO pequeña y barata, para robótica educativa, clubes y aficionados.**

> **Estado: investigación previa al CAD** (diciembre de 2026). Todavía no hay máquina construida ni piezas que imprimir. Aquí están el análisis, los números y las decisiones pendientes.

## Qué es

Al acabar la temporada, un equipo de robótica tiene una caja de piezas mezcladas. `tinysorter` quiere devolver cada una a su sitio: se echan en un depósito, la máquina las separa de una en una, las fotografía, las identifica y las deja caer en su caja.

Parte de [Sorter V2](https://github.com/basicallysource/sorter-v2), la clasificadora de Basically, que ya funciona con miles de piezas. La pregunta es cuánto se puede simplificar sin perder lo que ya funciona.

El proyecto tiene dos objetivos:

1. **Una máquina que un equipo pueda pagar, montar y reparar.**
2. **Un experimento de ingeniería física con agentes de IA.** Anotamos qué hacen bien, qué hay que corregirles y qué sigue necesitando manos humanas. Lo contamos en la [metodología](docs/agents/methodology.md).

## La idea: que giren las cajas

![Boceto a mano. Arriba, la torre de Sorter V2 y una flecha hacia tinysort: un tambor redondo de cajas junto a un marco de aluminio. Abajo, la sección con la bajante, cuatro compuertas y el nivel inferior para piezas grandes](docs/concepts/idea-tinysorter.png)

En Sorter V2, una tolva gira en el centro de una torre y lleva encima servos, placas y cables. Aquí es al revés: **gira el tambor de cajas, que no lleva nada eléctrico, y todo lo demás se queda quieto**.

1. Los canales C de V2 separan las piezas y las sueltan de una en una por una bajante vertical.
2. El tambor gira por el camino más corto hasta poner delante la columna correcta.
3. Se abre la aleta del nivel que toca y la pieza entra en su caja.
4. Si no se abre ninguna, la pieza llega al nivel inferior, reservado para las más grandes.

Así caben cuatro o cinco niveles sin que gire un solo cable. El [boceto original](docs/concepts/idea-tinysorter.pdf) ocupa una página. El [análisis](docs/research/03-inverted-drum-architecture-and-cost.md) comprueba su física y su coste.

## Para quién

- **Robótica educativa:** equipos de FIRST LEGO League (FLL), la [LEGO League](https://education.lego.com/en-us/lego-league/program-update/) que empezará en 2027, equipos de WRO que construyan con LEGO y clubes escolares.
- **Particulares y aficionados.**
- **Pequeñas tiendas de BrickLink, en cuanto se aclare la licencia.** Los diseños de V2 no permiten usar la máquina para obtener ingresos sin permiso de Basically.

| | Sorter V2 | `tinysorter` |
|---|---|---|
| Pensado para | Grandes volúmenes | Ordenar los sets y las piezas sueltas de un equipo o una casa |
| Qué gira | La tolva, con un servo y una placa por capa | El tambor de cajas, sin nada eléctrico |
| Giro | Hasta 350°, con tope | Continuo |
| Cajas | 12 o 18 por capa, hasta diez capas | 30 o 40, en cuatro niveles y uno para piezas grandes |
| Altura de carga | 1,13 m con una capa y 1,45 con tres | 1,31 m, o unos 0,88 si funciona el tubo helicoidal |
| Ordenador | Propio y dedicado | Un portátil que ya se tenga |

De un set SPIKE Prime, unas 490 piezas (el 88 %) pueden pasar por la máquina. La goma, la electrónica y las piezas de más de 80 mm se apartan a mano.

## Los siete principios

1. **Separar función y estructura.** El perfil de aluminio y los tableros planos llevan las cargas. Solo se imprimen piezas pequeñas que guían o mueven.
2. **Reducir lo que se mueve.** Un motor para el tambor y un servo fijo por nivel.
3. **No poner nada móvil sobre algo móvil.** Ningún cable gira.
4. **Conservar lo que ya separa bien.** Los canales C de V2, rotores que dejan caer las piezas de uno a otro, no se tocan.
5. **Cargar desde abajo.** Un tubo giratorio con un tornillo de Arquímedes inverso en su interior subiría las piezas. Antes hay que demostrar que funciona.
6. **Hacerla más pequeña.** Ocupa menos suelo que V2. Salvo el estator y las cajas grandes, se imprime en una cama de 220 × 220 mm.
7. **Usar piezas simples y procesos baratos.** Los mismos que V2 y ninguno más difícil: cortes rectos, dos diámetros de tornillo y cajas de cartón o impresas.

## Cuánto podría costar

| | Cajas | Todo nuevo | Por caja | Reutilizando | Por caja |
|---|---:|---:|---:|---:|---:|
| Sorter V2, 1 capa | 12 o 18 | 1.568 USD<br>1.728 EUR | 131 u 87 USD<br>144 o 96 EUR | 983 USD<br>1.051 EUR | 82 o 55 USD<br>88 o 58 EUR |
| Sorter V2, 3 capas | 36 o 54 | 1.915 USD<br>2.125 EUR | 53 o 35 USD<br>59 o 39 EUR | 1.272 USD<br>1.373 EUR | 35 o 24 USD<br>38 o 25 EUR |
| Propuesta de la sesión 1, una capa | 12 | 601 USD<br>647 EUR | 50 USD<br>54 EUR | 345 USD<br>378 EUR | 29 USD<br>31 EUR |
| **Tambor, Económico** | 30 | **647 USD<br>705 EUR** | **21,6 USD<br>23,5 EUR** | **437 USD<br>468 EUR** | **14,6 USD<br>15,6 EUR** |
| **Tambor, Ergonómico** | 40 | 876 USD<br>999 EUR | 21,9 USD<br>25,0 EUR | 629 USD<br>697 EUR | 15,7 USD<br>17,4 EUR |

- **Todo nuevo** significa comprar paquetes enteros. **Reutilizando** supone portátil propio, retales, filamento genérico y tres equipos que compran juntos.
- V2 incluye sus cajas impresas y, todo nuevo, su propio ordenador.
- El **Económico** lleva cajas de cartón y los cuatro canales de V2. El **Ergonómico**, cajas impresas, cámara 4K y tubo helicoidal.
- Son estimaciones con un margen de ±20 %, sin impresora, herramientas ni envíos. Los USD no llevan impuestos; los EUR incluyen IVA.

**¿Por qué no baja más?** El tambor, la bajante y las 30 cajas cuestan unos 130 USD. El resto son el alimentador de V2, la electrónica y el bastidor, que hacen falta con 12 cajas o con 40. La [factura completa](docs/research/03-inverted-drum-architecture-and-cost.md#12-cuánto-cuesta-y-por-qué) está desglosada línea a línea.

## Por dónde empezar a leer

| Si quieres… | Documento |
|---|---|
| Ver qué se propone y qué falta por decidir | [ADR 0002 · Tambor invertido](docs/adr/0002-inverted-drum-architecture.md) |
| Entender la física, el tubo helicoidal y la factura | [Tambor invertido: arquitectura, física y coste](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Conocer Sorter V2 por dentro | [Auditoría de Sorter V2](docs/research/01-sorter-v2-audit.md) |
| Ver la propuesta anterior, de una sola capa | [ADR 0001](docs/adr/0001-fll-scope-and-design-principles.md) y [su análisis](docs/research/02-design-principles-and-cost-impact.md) |
| Saber qué pasó en cada sesión | [Devlog 001 · Arranque](docs/devlog/001-kickoff-and-research.md) y [Devlog 002 · El tambor invertido](docs/devlog/002-inverted-drum-concept-and-redesign.md) |
| Seguir el experimento con agentes | [Metodología](docs/agents/methodology.md) |

## Estructura del repositorio

```text
tinysorter/
├── README.md
├── ATTRIBUTION.md      créditos y licencias de terceros
├── docs/
│   ├── concepts/       bocetos originales
│   ├── research/       auditoría de V2, física y coste
│   ├── adr/            decisiones de diseño
│   ├── devlog/         diario de sesiones
│   └── agents/         metodología del experimento
├── reference/          solo en local: material de Basically
├── step/               solo en local: CAD exportado de Onshape
└── private/            solo en local: diseños reales de un equipo
```

`reference/`, `step/` y `private/` no se publican. Las dos primeras contienen archivos de terceros. La tercera es para dos años de diseños reales de un equipo de FLL, que servirán para estudiar qué piezas se usan más. **Nunca se subirán al repositorio.**

## Recrear el material de referencia

Solo hace falta para repetir la auditoría. Se necesitan Git, `curl` y `unzip`. En Windows, los comandos funcionan en Git Bash.

**1. Repositorios**, en las versiones que analizamos:

```bash
mkdir -p reference/cad/stl-v2 step
while read -r repo commit; do
  git clone "https://github.com/basicallysource/$repo.git" "reference/$repo"
  git -C "reference/$repo" checkout --quiet "$commit"
done <<'EOF'
sorter-v2 767e94b1789fe7e40f5cbba011f35b667406f727
sorter f4a5680cbf1bf9b47c0db270ad34de6c70205d50
sorter-wiring dc1e1ad0ba536c92e7f3e2607d486399fb08bfd3
foldable-bin-generator faa5ea66f8225fc7ef64875f9258972a6e69794f
yolo-trainer 6a41a99075d665fd673483a6b266dc3df6817733
labeler caf98ef6a98b05f7329b99941baf91093831d68e
EOF
```

**2. Piezas STL.** Son 107 y proceden del catálogo público de V2:

```bash
curl -L -o reference/cad/stl-v2.zip https://assets.basically.website/sorter-parts/all-parts-plain-86c69895209f.zip
unzip -q reference/cad/stl-v2.zip -d reference/cad/stl-v2
```

**3. CAD en STEP.** Hay que abrir cada documento en el navegador y exportarlo a mano en formato STEP AP242. No lo automatices: las [condiciones de la API de Onshape](https://onshape-public.github.io/docs/auth/limits/) prohíben extraer datos de documentos públicos por medios automáticos.

| Documento de Onshape | Archivo en `step/` |
|---|---|
| [001 · Main](https://cad.onshape.com/documents/9137894c36f07dfc4dea695d/w/dde194facf5a22be951251c3/e/f2836f5be58758df6057b7e8) | `0001_Main.step` |
| [100 · Distribution System](https://cad.onshape.com/documents/a4a1965bbaf3a15aff2b13ed/w/5eef5fa43d2d793c7ea14aeb/e/028bf07f733fb0aee8935b55) | `000_distribution_system_reference_assembly.step` |
| [200.2 · Interface Layer](https://cad.onshape.com/documents/36d65973fe08f685f790dc8b/w/63d9095d8167813360e7753c/e/5601c85033b1138a18f935d9) | `000_interface_layer_assembly.step` |
| [302 · C-Channel](https://cad.onshape.com/documents/60aa51fc61d18f2155b99910/w/95f28d157e2e06c115b488fe/e/66109ce96b305bf318354f93) | `01_c_channel.step` |
| [400 · Electronics](https://cad.onshape.com/documents/d8339d00eaef603e65e5e050) | `Orange Pi 5 Pro housing.step` |
| [Support block for stepper](https://cad.onshape.com/documents/238eb36f4ee3382c5a50a32b) | `Chute stepper support block.step` |

Los cuatro primeros se exportan dos veces: una normal y otra con las piezas ocultas, que se guarda con el prefijo `with_hidden_`. En el canal C es imprescindible, porque el archivo normal no contiene el estator ni los rotores.

Los documentos de Onshape siguen cambiando. Una exportación nueva puede no coincidir con la nuestra, que es del 23 de diciembre de 2026.

## Atribución y licencias

`tinysorter` estudia y adapta el trabajo de **Basically Technologies LLC** y su comunidad. Es un proyecto independiente: ni Basically, ni LEGO Group, ni FIRST, ni WRO lo patrocinan o avalan.

- El hardware y la documentación de V2 tienen licencia **CC BY-NC-SA 4.0**. Su software usa **MIT + Commons Clause**.
- El uso personal, educativo y en equipos de FLL está permitido. Vender máquinas, cobrar por clasificar o usarla en una tienda, no, salvo con una licencia comercial de Basically.
- El contenido propio de este repositorio aún no tiene licencia. Es una de las [preguntas abiertas](docs/adr/0001-fll-scope-and-design-principles.md#preguntas-abiertas).

Los detalles están en [ATTRIBUTION.md](ATTRIBUTION.md).
