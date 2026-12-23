# tinysorter

**Una clasificadora de piezas LEGO pequeña y barata, pensada para equipos de FIRST LEGO League (FLL).**

> **Estado: investigación previa al CAD** (diciembre de 2026). Todavía no hay máquina construida ni piezas que imprimir. Aquí están el análisis, los números y las decisiones pendientes.

## Qué es

Al acabar la temporada, un equipo de FLL tiene una caja de piezas mezcladas y sets que ya no se venden. `tinysorter` quiere devolver cada pieza a su sitio: se echan en un depósito bajo, la máquina las separa de una en una, las fotografía, las identifica y las deja caer en su caja.

Parte de [Sorter V2](https://github.com/basicallysource/sorter-v2), la clasificadora de Basically, que ya funciona con miles de piezas. La pregunta es cuánto se puede simplificar cuando solo hay que ordenar los sets de un equipo.

El proyecto tiene dos objetivos:

1. **Una máquina que un equipo pueda pagar, montar y reparar.**
2. **Un experimento de ingeniería física con agentes de IA.** Anotamos qué hacen bien, qué hay que corregirles y qué sigue necesitando manos humanas. Lo contamos en la [metodología](docs/agents/methodology.md).

## Para quién

| | Sorter V2 | `tinysorter` |
|---|---|---|
| Pensado para | Grandes volúmenes, como la venta de piezas en BrickLink | Equipos de FLL, sus sucesores y robótica escolar con LEGO |
| Tamaño | Hasta diez capas de 12 o 18 cajas | Una capa de 12 cajas, sobre una mesa |
| Compuertas y servos | Uno por capa, y giran con la tolva | Ninguno |
| Ordenador | Propio y dedicado | El portátil del equipo |
| Materiales, 1 capa | 1.400–1.700 USD, según V2 | Unos 620–730 USD, estimados |

De un set SPIKE Prime, unas 490 piezas (el 88 %) pueden pasar por la máquina. La goma, la electrónica y las piezas de más de 80 mm se apartan a mano.

## Los siete principios

1. **Separar función y estructura.** Los tableros planos llevan las cargas. Solo se imprimen piezas pequeñas que guían o mueven.
2. **Reducir lo que se mueve.** Una capa, ninguna compuerta y ningún servo.
3. **No poner nada móvil sobre algo móvil.** Ningún cable gira.
4. **Conservar lo que ya separa bien.** Los canales C de V2, rotores que dejan caer las piezas de uno a otro, no se tocan.
5. **Cargar desde abajo.** Un trómel, un tubo inclinado con una hélice en su interior, sube las piezas. Antes hay que demostrar que funciona.
6. **Hacerla más pequeña.** Cabe en una mesa y, salvo el estator, se imprime en una cama de 220 × 220 mm.
7. **Usar piezas simples y procesos baratos.** Una placa de impresora 3D, dos diámetros de tornillo y cajas de cartón o vasos.

## Cuánto podría ahorrar

| | V2, 1 capa | A · Lite | B · Core | C · 2 capas |
|---|---:|---:|---:|---:|
| Materiales, USD | 1.534 | **622** | **732** | **904** |
| Materiales, EUR | 1.689 | **671** | **782** | **953** |
| Diferencia | — | −59 % | −52 % | −41 % |
| Horas de impresión | 351 | 100 | 130 | 160 |
| Motores paso a paso | 5 | 3 | 4 | 4 |
| Servos | 1 | 0 | 0 | 1, fijo |

Son estimaciones con un margen de ±20 %. No incluyen impresora, herramientas ni envíos. V2 cuenta su propio ordenador; A, B y C suponen que el equipo ya tiene un portátil. El [análisis](docs/research/02-design-principles-and-cost-impact.md) explica cada cifra y separa lo leído, lo calculado y lo estimado.

Proponemos empezar por el nivel A y dejarlo preparado para pasar al B.

## Por dónde empezar a leer

| Si quieres… | Documento |
|---|---|
| Ver qué se propone y qué falta por decidir | [ADR 0001 · Alcance y principios](docs/adr/0001-fll-scope-and-design-principles.md) |
| Entender los números y el trómel | [Principios de diseño e impacto en coste](docs/research/02-design-principles-and-cost-impact.md) |
| Conocer Sorter V2 por dentro | [Auditoría de Sorter V2](docs/research/01-sorter-v2-audit.md) |
| Saber qué pasó en cada sesión | [Devlog 001 · Arranque e investigación](docs/devlog/001-kickoff-and-research.md) |
| Seguir el experimento con agentes | [Metodología](docs/agents/methodology.md) |

## Estructura del repositorio

```text
tinysorter/
├── README.md
├── ATTRIBUTION.md      créditos y licencias de terceros
├── docs/
│   ├── research/       auditoría de V2 y análisis de coste
│   ├── adr/            decisiones de diseño
│   ├── devlog/         diario de sesiones
│   └── agents/         metodología del experimento
├── reference/          solo en local: material de Basically
└── step/               solo en local: CAD exportado de Onshape
```

`reference/` y `step/` no se publican. Contienen archivos de terceros.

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

`tinysorter` estudia y adapta el trabajo de **Basically Technologies LLC** y su comunidad. Es un proyecto independiente: ni Basically, ni LEGO Group, ni FIRST lo patrocinan o avalan.

- El hardware y la documentación de V2 tienen licencia **CC BY-NC-SA 4.0**. Su software usa **MIT + Commons Clause**.
- El uso personal, educativo y en equipos de FLL está permitido. Vender máquinas o cobrar por clasificar, no, salvo con una licencia comercial de Basically.
- El contenido propio de este repositorio aún no tiene licencia. Es una de las [preguntas abiertas](docs/adr/0001-fll-scope-and-design-principles.md#preguntas-abiertas).

Los detalles están en [ATTRIBUTION.md](ATTRIBUTION.md).
