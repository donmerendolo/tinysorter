# Attribution and licenses

`tinysorter` started as a study of **basically Sorter**, by **Basically Technologies LLC and the `basically Sorter` community contributors**. C-channel singulation, the camera lamp, the rotating chute, the sorting software and almost all of the cost data we analyze are their work.

`tinysorter` is an independent project. It is not affiliated with or endorsed by Basically Technologies LLC.

## Who is behind basically Sorter

- **Basically Technologies LLC** is the licensor and copyright holder. V2 names it in [`CONTRIBUTING.md`][v2-contributing] and in [`licenses/MIT-COMMONS-CLAUSE.txt`][v2-mitcc] ("Licensor: Basically Technologies LLC"). Its official site is [basically.website](https://basically.website/). Do not confuse it with unrelated sites with similar names, such as `basicallytechnologies.com`.
- **The community** drives much of the development. Contributors talk daily on [Discord](https://discord.gg/6PZtqkwtaS), send pull requests, claim tasks from a bounty board and join a weekly engineering meeting ([how to contribute][v2-contribute]). Contributors keep the copyright to what they contribute.

Thank you to all of them. If you want to build a complete, documented machine today, build theirs.

## Repositories we studied

All of them belong to the [`basicallysource`](https://github.com/basicallysource) organization. We cloned them locally, only to read them, at these commits:

| Repository | Commit | What we use it for | Declared license |
|---|---|---|---|
| [`sorter-v2`](https://github.com/basicallysource/sorter-v2) | `767e94b1789fe7e40f5cbba011f35b667406f727` | Main reference: parts catalog, documentation, firmware and software | Yes, see below |
| [`sorter`](https://github.com/basicallysource/sorter) (V1) | `f4a5680cbf1bf9b47c0db270ad34de6c70205d50` | Background | Yes, see below |
| [`sorter-wiring`](https://github.com/basicallysource/sorter-wiring) | `dc1e1ad0ba536c92e7f3e2607d486399fb08bfd3` | Wiring | **None** |
| [`foldable-bin-generator`](https://github.com/basicallysource/foldable-bin-generator) | `faa5ea66f8225fc7ef64875f9258972a6e69794f` | Foldable cardboard bins | **None** |
| [`yolo-trainer`](https://github.com/basicallysource/yolo-trainer) | `6a41a99075d665fd673483a6b266dc3df6817733` | Detector training | **None** |
| [`labeler`](https://github.com/basicallysource/labeler) | `caf98ef6a98b05f7329b99941baf91093831d68e` | Image labeling | **None** |

## Which licenses apply

`sorter` and `sorter-v2` declare these licenses in `CONTRIBUTING.md` and in their `licenses/` folder:

| Material | License | In practice |
|---|---|---|
| Hardware: CAD, bills of materials, schematics, mechanical design | CC BY-NC-SA 4.0 | Credit the source, no commercial use, share derivatives under the same license |
| Documentation: guides, images, videos and text | CC BY-NC-SA 4.0 | Same as the hardware |
| Software: firmware, host software and web interface | MIT + Commons Clause | You can use, modify and share it, but not sell it |

> **Four companion repositories have no license.** `sorter-wiring`, `foldable-bin-generator`, `yolo-trainer` and `labeler` include no license file and mention none. Until they do, the safe reading is "all rights reserved": you can read them, but ask before copying or adapting anything.

### Why we say "source-available" and not "open source"

Basically describes its project as "source-available", and we use the same term. The [Open Source Definition](https://opensource.org/osd) does not allow a license to restrict selling or any field of use, and both licenses do:

- **MIT + Commons Clause** (code) removes the right to "Sell" the software. That includes charging for a product or service whose value comes substantially from it.
- **CC BY-NC-SA 4.0** (hardware and documentation) allows only non-commercial use.

This takes nothing away from hobbyists and schools. Anyone can **fork, modify and share the project freely for non-commercial use**. **Commercial use** needs a license from Basically Technologies LLC.

## Education, FLL and commercial use

According to [`CONTRIBUTING.md` in `sorter-v2`][v2-contributing]:

| Use | Allowed without a commercial license? |
|---|---|
| Building a machine for a personal project | Yes |
| Using it for education, such as in a classroom or an FLL team | Yes |
| Research and development based on the designs | Yes |
| Selling machines or parts made from the designs | No |
| Charging to sort other people's parts with a machine built from the designs | No |
| Running a machine built from the designs as part of a business, such as a commercial BrickLink shop | No |

A unit bought from Basically or from an authorized distributor can be used commercially. For a commercial license, contact `contact@basically.website`.

There is one gray area to clear up with Basically before acting: a team that raises funds by sorting other people's parts.

**Our position.** `tinysorter` honors this work and the terms it comes with. It is for educational robotics, clubs and personal use. We do **not** present V2-derived builds as a tool for commercial shops unless the shop has a license from Basically Technologies LLC.

## Data sources

### Rebrickable

[Document 04](docs/research/04-part-distributions-and-bin-sizing.md) uses the public [Rebrickable](https://rebrickable.com/downloads/) database. **LEGO catalog data: [Rebrickable](https://rebrickable.com/).**

- The daily CSV downloads are free for personal and commercial use, provided Rebrickable is acknowledged as the data source ([downloads](https://rebrickable.com/downloads/)).
- Scraping the website is against its [terms of use](https://rebrickable.com/terms/). We only used the bulk CSV files.
- Neither the CSV files nor the [API](https://rebrickable.com/api/v3/docs/) contain MOC data (designs by fans). The database covers official sets.
- We publish aggregate figures, not the CSV files.

### LDraw

The part dimensions in document 04 were computed from the [LDraw.org](https://www.ldraw.org/) Parts Library, by the LDraw.org community. Each part file states its own license: CC BY 4.0, or both CC BY 2.0 and CC BY 4.0 ([license details](https://www.ldraw.org/article/398.html)).

- We publish derived dimensions only. **No LDraw geometry files are redistributed here.**
- LDraw™ is a trademark of the Estate of James Jessiman, which does not sponsor or endorse this project.

## What we publish here, and what we don't

- **We do not redistribute Basically's files**: no STL, STEP, DXF, code or images. The `reference/` and `step/` folders are listed in `.gitignore`. See [`docs/reproducing-audit.md`](docs/reproducing-audit.md) for how to fetch the material from its original sources.
- We do publish our own analysis: measurements, counts, calculations and short quotations with their source.
- The public Onshape documents were downloaded by hand. The terms of the Onshape API forbid extracting data from public documents by automated means ([API limits](https://onshape-public.github.io/docs/auth/limits/)), so there are no tools for that here, and there won't be.
- **Private team designs never leave the local `private/` folder.** Document 04 only publishes anonymized aggregates, under the rule it describes.

## Derived parts

Any `tinysorter` part that reuses V2 geometry, such as a modified stator, inherits **CC BY-NC-SA 4.0**. It must credit Basically Technologies LLC, state the changes, stay non-commercial and be published under the same license. Patches to V2's software or firmware keep MIT + Commons Clause.

Original `tinysorter` content is dual-licensed in [`LICENSE`](LICENSE): **CC BY-NC-SA 4.0** for hardware designs, CAD outputs, images and documentation, and **MIT** for original non-derived software and scripts.

## Trademarks

LEGO, SPIKE and MINDSTORMS are trademarks of the LEGO Group. FIRST and FIRST LEGO League are trademarks of their owners. BrickLink, Rebrickable and all other marks mentioned belong to their owners. None of them sponsors or endorses this project.

[v2-contributing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/CONTRIBUTING.md
[v2-mitcc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/licenses/MIT-COMMONS-CLAUSE.txt
[v2-contribute]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/contribute.md
