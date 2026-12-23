# Atribución y licencias

`tinysorter` parte del estudio de **basically Sorter**, el proyecto de **Basically Technologies LLC** y su comunidad. La singulación por canales C, la lámpara de cámara, la tolva giratoria, el software de clasificación y casi todos los datos de coste que analizamos son trabajo suyo.

`tinysorter` es un proyecto independiente. No está afiliado a Basically Technologies LLC ni cuenta con su respaldo.

## Repositorios consultados

Todos son de la organización [`basicallysource`](https://github.com/basicallysource). Se clonaron en local, solo para leerlos, en estos commits:

| Repositorio | Commit | Para qué lo usamos | Licencia declarada |
|---|---|---|---|
| [`sorter-v2`](https://github.com/basicallysource/sorter-v2) | `767e94b1789fe7e40f5cbba011f35b667406f727` | Referencia principal: catálogo de piezas, documentación, firmware y software | Sí, ver abajo |
| [`sorter`](https://github.com/basicallysource/sorter) (V1) | `f4a5680cbf1bf9b47c0db270ad34de6c70205d50` | Antecedentes | Sí, ver abajo |
| [`sorter-wiring`](https://github.com/basicallysource/sorter-wiring) | `dc1e1ad0ba536c92e7f3e2607d486399fb08bfd3` | Cableado | **Ninguna** |
| [`foldable-bin-generator`](https://github.com/basicallysource/foldable-bin-generator) | `faa5ea66f8225fc7ef64875f9258972a6e69794f` | Cajas de cartón plegables | **Ninguna** |
| [`yolo-trainer`](https://github.com/basicallysource/yolo-trainer) | `6a41a99075d665fd673483a6b266dc3df6817733` | Entrenamiento de detectores | **Ninguna** |
| [`labeler`](https://github.com/basicallysource/labeler) | `caf98ef6a98b05f7329b99941baf91093831d68e` | Etiquetado de imágenes | **Ninguna** |

## Qué licencias aplican

`sorter` y `sorter-v2` declaran estas licencias en su `CONTRIBUTING.md` y en su carpeta `licenses/`:

| Material | Licencia | En la práctica |
|---|---|---|
| Hardware: CAD, listas de materiales, esquemas, diseño mecánico | CC BY-NC-SA 4.0 | Hay que citar la fuente, no se permite el uso comercial y lo derivado se comparte con la misma licencia |
| Documentación: guías, imágenes, vídeos y textos | CC BY-NC-SA 4.0 | Igual que el hardware |
| Software: firmware, programa del ordenador e interfaz web | MIT + Commons Clause | Se puede usar, modificar y compartir, pero no vender. No es una licencia de código abierto según la definición de la OSI |

Los otros cuatro repositorios **no incluyen archivo de licencia ni mención alguna**. Mientras no la añadan, lo prudente es tratarlos como «todos los derechos reservados»: se pueden leer, pero hay que pedir permiso antes de copiar o adaptar su contenido.

## Qué publicamos aquí y qué no

- **No redistribuimos archivos de Basically**: ni STL, ni STEP, ni DXF, ni código, ni imágenes. Las carpetas `reference/` y `step/` están en `.gitignore`. El [README](README.md#recrear-el-material-de-referencia) explica cómo obtener el material de sus fuentes originales.
- Sí publicamos análisis propio: medidas, recuentos, cálculos y citas breves con su fuente.
- Los documentos públicos de Onshape se descargaron a mano. Las condiciones de su API prohíben extraer datos de documentos públicos por medios automatizados ([límites de la API](https://onshape-public.github.io/docs/auth/limits/)), así que aquí no hay ni habrá herramientas para hacerlo.

## Uso educativo, FLL y uso comercial

Según el [`CONTRIBUTING.md` de `sorter-v2`](https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/CONTRIBUTING.md):

| Uso | ¿Permitido sin licencia comercial? |
|---|---|
| Construir una máquina para un proyecto personal | Sí |
| Usarla en un aula o en un equipo de FLL, con fines educativos | Sí |
| Investigar y desarrollar a partir de los diseños | Sí |
| Vender máquinas o piezas fabricadas con sus diseños | No |
| Cobrar por clasificar piezas de otros con una máquina construida a partir de ellos | No |

Una unidad comprada a Basically o a un distribuidor autorizado sí se puede usar comercialmente. Para una licencia comercial, el contacto es `contact@basically.website`.

Hay una zona gris que conviene consultar antes de actuar: que un equipo recaude fondos clasificando piezas de terceros.

## Piezas derivadas

Cualquier pieza de `tinysorter` que reutilice geometría de V2, como un estator modificado, hereda **CC BY-NC-SA 4.0**. Debe citar a Basically Technologies LLC, indicar los cambios, mantenerse sin fines comerciales y publicarse con la misma licencia. Los parches al software o al firmware de V2 conservan MIT + Commons Clause.

`tinysorter` todavía no declara licencia para su contenido original. Es una de las decisiones abiertas del [ADR 0001](docs/adr/0001-fll-scope-and-design-principles.md).

## Marcas

LEGO, SPIKE y MINDSTORMS son marcas de LEGO Group. FIRST y FIRST LEGO League son marcas de sus titulares. Las demás marcas citadas pertenecen a sus dueños. Ninguno patrocina ni avala este proyecto.
