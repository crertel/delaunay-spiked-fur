# Delaunay spike fur

A WebGL2 fur shader you can paint, pet and comb. Every tuft grows from one cell of a Delaunay triangulation.

**[Open the live page](https://crertel.github.io/delaunay-spiked-fur/)** · [Read the report (PDF)](report/delaunay-spike-fur.pdf)

![The shader on a ball, a wolf head, a tetrahedron and a sitting cat](images/shapes.jpg)

## The idea

The length of each strand depends on where its root sits inside a Delaunay triangle:

```
x      = 3 * min(a, b, c)          // barycentric weights: 0 on the edges, 1 at the centre
length = undercoat + spike * x * exp(k * (x - 1))
```

From there the shader adds:

- **Paint:** undercoat, spike length, spikiness and droop come from one RGBA texture.
- **Colour and shine:** optional maps colour the undercoat and the guard hairs separately, and set how glossy each is.
- **Pet:** a ping-pong texture presses and splays the fur, then fades so it springs back.
- **Comb:** a direction map says which way the fur lies.
- **Edge flick:** where the skin turns away faster than a strand can follow, the strand flies off along the tangent.

The report develops each step, explains the maths and covers related work. Its addendum covers how the shader became faster and learned to follow a moving mesh.

## Run it locally

There is no build step. Start any static server in this folder and open the address it prints:

```
python3 -m http.server
```

Opening `index.html` directly also works, but only for the ball, because browsers block loading the other meshes from disk.

You need a browser with WebGL2. If frames take too long, the page lowers its strand count by itself.

## Use it on a moving mesh

Press *Move* on the page to see it. Cells, painted maps, comb and petting are all worked out on the mesh at rest and stored relative to its triangles. One pass per strand, `F_POSE`, then finds each root on the mesh as it is now.

- **Skinning in script:** call `setPose(P, N)` with new positions and normals for every vertex. That is all. `sway()`, behind the *Move* button, is a short example.
- **Skinning on the GPU:** every frame, call `poseTexture()` and draw into the texture it returns: positions in the top half, normals in the bottom half, 512 vertices to a row. Touching the fur also needs a pose in `SF.now` from time to time, because `aim()` runs in script.
- **Trailing:** fur lags behind the movement and settles afterwards, by itself, with either kind of skinning. `F_LAG` keeps one spring per vertex, the only thing remembered from frame to frame. The *Trailing* slider sets how much, and 0 turns it off. `TIPS` is how far out from the skin the springs sit, about the length of long fur, so change it if your mesh is much larger or smaller than these. Moving a vertex more than 1 unit in one frame counts as a cut and leaves no trail.
- **Distance:** far from the camera, fewer and wider strands are drawn, so a root is never thinner than .6 of a pixel. See `keep` in `render()`. It works per mesh, so several animals can each have their own.
- **What you need:** a triangle mesh with UVs, at most 65,535 vertices and as many triangles, and the same triangles throughout.
- **What to expect:** fur is only pushed aside by the skin it grows from, so a tail against a leg will overlap it. Eyes are the exception: fur next to one is kept too short to cross it.

`tools/verify_pose.py` checks that turning the mesh looks the same as turning the camera, that petting and painting land on the same fur either way, that both ways of posing agree, and that trailing fur settles and looks much the same at any frame rate. It also bends the cat and wolf so you can look at the result.

## Give it your own colours

Under *Colour and shine maps* the page loads three images, each optional, on the mesh's own UVs. In code, call `setLook(kind, image)`.

| Kind | Holds |
|---|---|
| `under` | Colour of the undercoat, and of the skin below it |
| `guard` | Colour of the guard hairs: the part of each strand that stands out past the undercoat |
| `shine` | Red: undercoat shine. Green: guard hair shine. Blue: roughness. Half means unchanged |

Without a map, that part keeps the colours of the chosen coat. *Leopard*, *Tiger*, *Silver fox* and *Satin* are examples with all three. The page can save their maps, so you can paint over one and load it back.

## What is here

| Path | Contents |
|---|---|
| `index.html` | The whole page: shaders, interface and renderer |
| `meshes/` | The wolf, cat and tetrahedron, with UVs, fur flow and natural coats |
| `report/` | The report as a PDF, with its Typst source |
| `tools/meshes/` | Python scripts that sculpt, unwrap and groom the meshes |
| `tools/verify.py` | Compares the shader's triangulation with SciPy's |
| `tools/bench.py`, `tools/bench_input.py` | Time each render pass, and what the main thread does under the pointer |
| `tools/verify_pose.py` | Checks that the fur follows a mesh that moves |
| `tools/verify_events.py` | Plays the same interactions on two versions of the page and compares the frames |

To rebuild the meshes:

```
pip install -r tools/requirements.txt
python tools/meshes/build.py
```

To measure a change against an old commit (with Nix, `nix-shell tools/` provides everything):

```
python tools/bench.py --rev e14f186 --rev .
python tools/verify_events.py --rev e14f186 --rev .
```

To rebuild the report, from `report/source`:

```
typst compile --font-path fonts report.typ
```

## License

Licensed under the [Apache License 2.0](LICENSE), except for the two fonts in `report/source/fonts`, which are under the SIL Open Font License, included beside them.
