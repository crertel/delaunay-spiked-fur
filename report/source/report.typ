// Delaunay spike fur. Build with:  typst compile --font-path fonts report.typ
#let ink = rgb("#1d0b2e")
#let plum = rgb("#6a2aa3")
#let yellow = rgb("#f2b632")
#let pale = rgb("#f3ecf9")
#let sans = "Schibsted Grotesk"

#set document(title: "Delaunay spike fur", keywords: ("fur", "Delaunay", "GLSL", "WebGL2"))
#set text(font: "Libertinus Serif", size: 11pt, fill: ink, lang: "en", region: "GB")
#set par(justify: true, leading: 0.68em, spacing: 1.05em)
#show math.equation: set text(font: "New Computer Modern Math")
#show link: set text(fill: plum)
#show raw: set text(font: "JetBrains Mono", size: 0.86em, ligatures: false, features: (calt: 0))

// ------------------------------------------------------------ cover
#page(margin: 0pt, fill: yellow, background: image("fig/cover.jpg", width: 100%, height: 100%))[
  #place(top + left, dx: 22mm, dy: 24mm, block(width: 165mm)[
    #set par(justify: false, leading: 0.35em)
    #text(font: sans, weight: 700, size: 58pt, tracking: -1.6pt)[Delaunay\ spike fur]
    #v(5mm)
    #text(font: sans, size: 17pt)[Growing a coat of fur from a triangulation,\ one step at a time]
    #v(4mm)
    #text(font: sans, size: 10.5pt)[December 2026]
  ])
]

#set page(
  paper: "a4", margin: (x: 22mm, top: 22mm, bottom: 22mm), numbering: "1",
  footer: context text(font: sans, size: 9pt)[Delaunay spike fur #h(1fr) #counter(page).display()],
)
#counter(page).update(2)

#show heading: set text(font: sans, fill: ink)
#show heading: set par(justify: false)
#set heading(numbering: (..n) => if n.pos().len() == 1 { "Step " + str(n.pos().first()) + "." })
#show heading.where(level: 1): it => block(above: 1.9em, below: 0.9em, sticky: true, text(size: 21pt, weight: 700, tracking: -0.3pt)[
  #if it.numbering != none [#text(fill: plum)[Step #counter(heading).display("1")] #h(0.25em)]#it.body])
#show heading.where(level: 2): it => block(above: 1.5em, below: 0.7em, sticky: true, text(size: 13pt, weight: 700, it.body))
#set figure(gap: 0.8em)
#show figure: set block(above: 1.5em, below: 1.6em)
#show figure.caption: it => block(width: 100%, align(left, {
  set text(font: sans, size: 9.2pt)
  set par(justify: false, leading: 0.55em)
  [*#it.supplement #context it.counter.display(it.numbering).* #it.body]
}))
#show figure.where(kind: table): set figure.caption(position: top)
#set table(align: left + top, stroke: none, inset: (x: 0pt, y: 5.5pt), column-gutter: 14pt)
#show table: set text(font: sans, size: 9.4pt)
#show table: set par(justify: false, leading: 0.5em)
#show table.cell.where(y: 0): set text(weight: 700)
#let rules = (table.hline(y: 1, stroke: 0.8pt + ink), table.hline(stroke: 0.5pt + ink.lighten(55%)))

// A row of pictures with a label under each.
#let row(..items, gap: 4mm, cols: auto) = {
  let it = items.pos()
  grid(columns: if cols == auto { it.len() } else { cols }, column-gutter: gap, row-gutter: 3mm,
    ..it.map(((src, lab)) => stack(spacing: 2mm, image(src, width: 100%), align(center, text(font: sans, size: 9.2pt, lab)))))
}
// What the step leaves unsolved.
#let next(body) = block(fill: pale, inset: (x: 5mm, y: 3.6mm), radius: 2.5mm, width: 100%, above: 1.5em, breakable: false)[
  #set par(justify: false)
  #text(font: sans, size: 10pt)[*What is still missing.* #body]]

// ------------------------------------------------------------ overview
#heading(numbering: none, outlined: false)[The whole idea on one page]

Give every strand of a fur coat the same length and it looks like carpet. Real fur breaks into tufts: hairs gather to points, with darker gaps between them. This report builds a fur shader around that one observation. It scatters points over a surface, joins them into a Delaunay triangulation, and lets each triangle raise a single tuft.

The length of a strand is the whole trick, and it fits on a line:

$ L = "undercoat" + "spike length" times x e^(k(x - 1)), quad x = 3 min(a, b, c), $

where $a, b, c$ are the strand's barycentric weights inside its Delaunay triangle. The value $x$ is 0 on the edges of the triangle and 1 at its centre, and $k$ sets how sharply the tuft rises.

Everything else follows from asking what that line leaves out. Each step below fixes one problem and exposes the next.

#v(1mm)
#[
  #show outline.entry: it => {
    let el = it.element
    link(el.location(), block(above: 1em, text(font: sans, size: 11pt, fill: ink)[
      #box(width: 17mm, if el.numbering != none { text(fill: plum, weight: 700)[Step #counter(heading).at(el.location()).first()] })#el.body #box(width: 1fr) #it.page()]))
  }
  #outline(title: none, depth: 1)
]

#v(1fr)
#figure(
  grid(columns: 4, gutter: 0pt, ..("ball", "wolf", "tetra", "cat").map(n => image("fig/pl_" + n + ".jpg", width: 100%))),
  caption: [The same shader on four shapes. Only the mesh, the painted maps and the colours change.],
)
#v(6mm)

// ------------------------------------------------------------ 1
#pagebreak()
= Give every strand a length

We need a pattern that is tall in the middle of each tuft, low between tufts, and has no visible grid. Start from scattered points, called _sites_, and join them into triangles. Each triangle is one tuft.

Many triangulations would do. The Delaunay triangulation is the one where no site falls inside the circle through any triangle's corners, and it suits fur for two reasons. It avoids long, thin triangles, which would make squashed tufts. And it is _local_: the triangle over a point depends only on nearby sites, so a shader can find it from scratch, with no mesh stored anywhere.

#figure(
  block(width: 94%, row(("fig/uniform.jpg", [One length everywhere]), ("fig/cells.jpg", [Delaunay cells on the skin]), ("fig/final.jpg", [One tuft per cell]))),
  caption: [Where this step starts, the pattern it adds, and where it ends up.],
)

== Find the triangle over a point

Let $p$ be the root of a strand and $d_i$ the offset from $p$ to site $i$. Lift every site to a height equal to its squared distance, $|d_i|^2$. The sites now sit on a bowl, and the Delaunay triangle over $p$ is the _lowest_ triangle of lifted sites that still covers $p$ @brown. Written as an optimisation, it is

$ min_lambda sum_i lambda_i |d_i|^2 quad "subject to" quad sum_i lambda_i d_i = 0, quad sum_i lambda_i = 1, quad lambda_i >= 0. $

In general the best answer uses exactly three sites. Those are the triangle, and their $lambda$ values are the barycentric weights $a, b, c$, so one solve returns everything we need. The solver is a short loop:

+ Start with a huge triangle around $p$ whose corners sit very high.
+ Fit a plane through the three lifted corners and find the site furthest below it.
+ If there is none, stop. Otherwise swap that site in for whichever corner keeps $p$ inside, and repeat.

#figure(
  image("fig/lift.svg", width: 134mm),
  caption: [The solve in one dimension, where cells are intervals instead of triangles. Each swap lowers the line over $p$. When no site lies below the line, its two ends are the cell.],
)

Every swap lowers the height over $p$, so the loop cannot go round in circles. In 20,000 random lookups it took 6.9 swaps on average and never more than 12; the shader allows 24.

On a flat surface the sites are a jittered grid: one random point per unit square, hashed from the square's coordinates @hash, with the 5 × 5 squares around $p$ as candidates. We compared the shader's result with SciPy's Delaunay triangulation at 262,144 points. The largest difference in length was 0.00002.

One detail matters. The loop stops when no site is more than a small tolerance below the plane. With that tolerance at $10^(-4)$, four sites lying almost on one circle let neighbouring points pick different diagonals, which left a ragged patch. At $10^(-5)$ the mismatches were gone.

== Turn the weights into a height

Inside a triangle the smallest of the three weights is 0 on the edges and at most $1\/3$, which it reaches at the centroid. So

$ x = 3 min(a, b, c) $

is a pyramid: 0 on every edge, 1 at the centre. Two triangles that share an edge both give 0 there, so the length never jumps from one tuft to the next.

A pyramid is not a tuft, though. Multiply it into an exponential:

$ s(x) = x e^(k(x - 1)). $

The peak stays at 1 and the edges stay at 0 for every $k$. What changes is everything in between.

#figure(
  grid(columns: (88mm, 1fr), column-gutter: 8mm, align: horizon,
    image("fig/profile.svg", width: 88mm),
    table(columns: (auto, 1fr, 1fr), align: (left, right, right), column-gutter: 8pt,
      [$k$], [Average strand], [Area above half height],
      [0], [33%], [25%],
      [1], [21%], [9.9%],
      [3.2], [8.6%], [2.6%],
      [8], [2.4%], [0.6%], ..rules)),
  caption: [Left: the profile from the edge of a cell to its centre. Right: how much fur each $k$ leaves, as a share of the full spike and of the cell. The shader's default is $k = 3.2$.],
)

== How spiky is a given $k$?

This has an exact answer. The part of a triangle where all three weights exceed $t\/3$ is a copy of the triangle scaled by $1 - t$, so the share of the area with $x > t$ is $(1 - t)^2$, whatever the triangle's shape. Averaging the spike over that distribution gives

$ overline(s)(k) = integral_0^1 x e^(k(x-1)) thin 2(1 - x) dif x = (2 [(k - 2) + (k + 2) e^(-k)]) / k^3. $

At $k = 3.2$ the average strand is only 8.6% as long as the tallest one. That is why the formula needs an undercoat: without it, a spiky coat is mostly bare skin.

#figure(
  row(("fig/k0.jpg", [$k = 0$]), ("fig/final.jpg", [$k = 3.2$]), ("fig/k8.jpg", [$k = 8$])),
  caption: [The same cells and the same spike length with three values of $k$.],
)

Finally, a random number $r$ per cell, hashed from its three sites, varies the tufts so they don't all reach the same height. With variation $v$, the full length is $L = u + ell thin s(x) (1 - v r)$ for undercoat $u$ and spike length $ell$.

#next[We have a length for every root, but no strands. Drawn straight up, they make tall fuzz, not tufts.]

// ------------------------------------------------------------ 2
= Turn lengths into fur

There are two usual ways to draw fur in real time. _Shells_ stack many semi-transparent copies of the surface @shells. _Strands_ draw each hair as a thin ribbon. Shells need extra help at silhouettes, where the gaps between layers start to show, and silhouettes are where tufts matter most. So we draw strands: 150,000 of them, each a tapered ribbon with 8 segments that turns to face the camera.

== Bend each strand toward its peak

A strand of length $L$ leaves its root $P$ along a direction that changes with $t$, from 0 at the root to 1 at the tip:

$ p(t) = P + t L dot "normalize"(N + f + j + (0.3 + 0.7 t) thin b - 1.7 thin g L t thin hat(y)). $

Here $N$ is the surface normal, $j$ a small random tilt, and $g$ the droop, which grows with length so that long hair hangs and short hair doesn't. The combing direction $f$ is zero until Step 7.

The term that makes tufts is the clump, $b$. The triangle lookup already knows where the cell's centre is, so each strand leans toward it by $b = C c \/ L$, where $c$ is the offset from root to centre and $C$ the clump setting. Dividing by $L$ makes all tips travel about the same distance sideways, so they meet.

Hair is thinner than a pixel at most distances. A ribbon that would fall below about 1.2 pixels is held at that width and made transparent in proportion, using multisample coverage, so no sorting is needed.

#figure(
  stack(spacing: 3mm, image("fig/clump.png", width: 100%),
    grid(columns: (1fr, 1fr), column-gutter: 10mm, align: center, image("fig/noclump.jpg", width: 53mm), image("fig/final.jpg", width: 53mm))),
  caption: [Clump off (left) and on (right). Top: three cells in cross-section, drawn with the shader's own formulas; the marks are cell edges. The lengths are identical. Only the lean differs.],
)

== Light it

A strand has no useful surface normal, so it is lit from its direction $T$. We use the model of Kajiya and Kay @kajiya. For unit vectors $omega_l$ toward the light and $omega_v$ toward the eye,

$ "diffuse" = sin(T, omega_l), quad "highlight" = max(0, thin sin(T, omega_l) sin(T, omega_v) - cos(T, omega_l) cos(T, omega_v))^n. $

There are two highlights, as measurements of real hair suggest @marschner: a tight white one shifted toward the root ($n = 90$) and a broad coloured one shifted toward the tip ($n = 18$).

Two more things do most of the visual work. A shadow map gives the depth $Delta$ of fur between a point and the light, and the light fades as $e^(-13 Delta)$ instead of switching off. And colour runs from dark at the skin to pale at full height, so a tuft reads as a tuft even in flat light.

#figure(
  row(gap: 3mm, ("fig/sh1.jpg", [Flat colour]), ("fig/sh2.jpg", [Kajiya–Kay]), ("fig/sh3.jpg", [With soft shadows]), ("fig/final.jpg", [With colour by height])),
  caption: [Shading, one ingredient at a time. The geometry is the same in all four.],
)

#next[The coat is the same everywhere, on a muzzle as on a ruff.]

// ------------------------------------------------------------ 3
= Paint it

The four numbers that shape the fur become a texture, one per channel. Each strand reads it once, at its root.

#figure(
  table(columns: (auto, auto, auto, 1fr),
    [Channel], [Setting], [0 to 1 means], [What it does],
    [Red], [Undercoat $u$], [0 to 0.3], [Length everywhere, tuft or not],
    [Green], [Spike length $ell$], [0 to 0.9], [Extra length at the centre of a cell],
    [Blue], [Spikiness $k$], [0 to 10], [How sharply the tuft rises],
    [Alpha], [Droop $g$], [0 to 1.5], [How much gravity bends long hair], ..rules),
  caption: [The control map. Lengths are in units of the ball's radius.],
)

A dab of the brush blends each texel $q$ toward the chosen value, with a weight that depends on its distance from the brush centre $c$:

$ w = "strength" times (1 - "smoothstep"(0.35, 1, |q - c| \/ R)). $

The distance is measured _in 3D, on the surface_, not in the texture. A brush stays round where the texture is stretched, as at the poles of the ball, and that choice pays off again in Step 5.

#figure(
  grid(columns: (78mm, 1fr), column-gutter: 7mm, align: horizon, image("fig/painted.jpg", width: 100%),
    grid(columns: 2, gutter: 4mm, ..(("0", "Undercoat"), ("1", "Spike length"), ("2", "Spikiness"), ("3", "Droop")).map(((i, n)) => stack(spacing: 1.6mm, image("fig/map" + i + ".png", width: 100%), text(font: sans, size: 9.2pt, n))))),
  caption: [Three strokes on the ball: _Spikes_ above, _Shave_ across the middle, _Shag_ below. Right: the same strokes in the four channels, with pale meaning high.],
)

Strands don't jump to a new length. Each keeps its current length in a texture and moves toward the target by a factor $1 - e^(-7 Delta t)$ per frame, so fur grows and shrinks as you paint. The same easing carries the fur from one set of cells to the next when their number or layout changes.

#next[The fur can be shaped, but it doesn't react to anything.]

// ------------------------------------------------------------ 4
= Pet it

Petting should press the fur flat, splay it out from under the hand, comb it along the stroke, and then let it recover. That needs memory, so we add a second texture that is rewritten every frame. For each texel it stores a push direction $v$, as a 3D vector along the surface, and a pressure $a$.

Two copies take turns: read one, fade it, stamp the hand into it, write the other. This is the usual _ping-pong_ arrangement, needed because a shader can't read the texture it is writing.

*Fade.* With a spring-back time $T$,

$ v arrow.l v e^(-3 Delta t \/ T), quad a arrow.l a e^(-6 Delta t \/ T). $

Pressure goes twice as fast as direction. The fur stands up first and stays combed a while longer.

*Stamp.* Let $c$ be the closest point to $q$ on the path the hand took since the last frame, so a fast hand leaves no gaps. Inside the hand's radius $R$, the push is

$ v^* = "stroke" + 1.5 thin sigma thin (q - c) / R, $

with the part along the normal removed. A still hand gives only the second term, which points outward: splay. A moving hand is dominated by the first. Behind a moving hand the outward term would push fur backwards, so that component is dropped.

#figure(
  image("fig/petmap.svg", width: 100%),
  caption: [What the petting pass writes, computed with the shader's formulas. Left: a hand held still. Centre: a hand moving right. Shading is pressure, arrows are direction, and the circle is the hand. Right: the fade after release.],
)

*Use it.* In the strand shader, pressure removes most of the normal from the growth direction and the push is added:

$ d arrow.l d - 0.92 thin a N + 1.9 thin v thin (0.35 + 0.65 t). $

Pressed strands also let go of their tuft, losing up to 85% of the clump, and are held in a thin layer over the skin.

After the fade, the image matches the starting image in every pixel. The map is 16-bit float where the device can render to it. The 8-bit fallback has to round toward zero at each step, because otherwise small values never quite fade out.

#figure(
  block(width: 92%, grid(columns: 4, column-gutter: 3mm, row-gutter: 2.2mm,
    ..(1, 2, 3, 4).map(i => image("fig/pet" + str(i) + ".jpg", width: 100%)), ..(1, 2, 3, 4).map(i => image("fig/pet" + str(i) + "m.jpg", width: 100%)),
    ..([Press and hold], [Stroke], [1.2 seconds later], [4 seconds later]).map(t => align(center, text(font: sans, size: 9.2pt, t))))),
  caption: [Petting with $T = 4$ seconds. Below each frame is its petting map. Colour is direction, brightness is strength.],
)

#next[Every step so far leans on the ball. Roots, cells, both maps and the hand all assume a sphere.]

// ------------------------------------------------------------ 5
= Put it on any surface

Four assumptions have to go. In each case the general version contains the ball as a special case.

*Roots.* Sample the triangles of the mesh in proportion to their area. The samples follow an evenly spreading sequence, so any first part of the list covers the whole shape evenly. Changing the number of strands then needs no new roots.

*Cells.* Pick sites spread over the surface, then run the same solve on each root's tangent plane. The offsets $d_i$ become 2D coordinates in that plane, but the heights stay the true 3D distances. Geometrically, this asks which triangle of sites the normal line through $p$ passes through. On a ball that is exactly the convex hull of the sites, which is the Delaunay triangulation on a sphere @brown.

#figure(
  grid(columns: (78mm, 1fr), column-gutter: 8mm, align: horizon, image("fig/surface.svg", width: 78mm),
    align(left, text(font: sans, size: 9.6pt)[#set par(justify: false)
      White dots are the 2D offsets that the solver sees. Sites that face away from $p$ are skipped, so the back of an ear doesn't take part in the front.])),
  caption: [The lookup on a curved surface, in cross-section. The cell is the one that the normal line crosses.],
)

*Maps.* Both textures use the mesh's own UVs, plus a third, fixed texture that stores where each texel sits on the surface. Brush and hand work on those 3D positions. A stroke that crosses a UV seam simply reaches the texels on both sides, and never shows a join.

*Contact.* Pressed fur, drooping fur and the pointer all need to know where the skin is. A $64^3$ grid around the mesh stores, at each point, the direction away from the surface and the height above it. One lookup tells a strand how far it is from the skin and which way is out.

#figure(
  grid(columns: 4, column-gutter: 3mm, row-gutter: 2.2mm, align: center + horizon,
    image("fig/wolf_cells.jpg", width: 100%), image("fig/wolf_fur.jpg", width: 100%), image("fig/cat_cells.jpg", width: 100%), image("fig/cat_fur.jpg", width: 100%),
    image("fig/tetra_cells.jpg", width: 100%), image("fig/tetra_fur.jpg", width: 100%), pad(5mm, image("fig/wmap1.png", width: 100%)), pad(5mm, image("fig/wmap4.png", width: 100%)),
    ..([], [], [Wolf: spike length], [Wolf: comb direction]).map(t => text(font: sans, size: 9.2pt, t))),
  caption: [Cells and fur on three meshes, and two of the wolf's maps. The wolf and cat come with a natural coat already painted: short on the face, long on the ruff and tail.],
)

The meshes were sculpted as blended distance functions. Their UVs were cut into a few large pieces (24 for the wolf, 28 for the cat, 4 for the tetrahedron) and flattened with an as-rigid-as-possible method @arap, so that the flat maps are recognisable enough to paint on.

#next[Fur now leaves the skin at the same angle everywhere. At a jaw or an ear tip, real hair doesn't follow the skin round. It carries straight on.]

// ------------------------------------------------------------ 6
= Let it fly off edges

This is a question about curvature, but not the curvature of the surface alone. A short hair barely notices a bend that a long hair flies straight off. What matters is how far the skin turns _within the length of the strand_, _along the way the strand lies_.

So each strand looks ahead. Let $hat(c)$ be the unit direction in which it is combed. Walk over the skin that way for about the strand's own length, crossing from triangle to triangle, and read the surface normal there. Write $n(s)$ for the normal after a distance $s$:

$ tau = max(n(h\/2) dot hat(c), thick n(h) dot hat(c)), quad h = 0.8 max(L, 0.12). $

The walk needs only the mesh's vertices as they are now and a list of which triangles touch, so a moving mesh needs nothing worked out in advance.

At the root, the normal is perpendicular to $hat(c)$, so $tau$ starts at 0. It is the sine of the angle by which the skin has turned away. Flat or hollow skin gives 0 or less. An edge gives up to 1.

The strand launches by the amount $e = "smoothstep"(0.22, 0.75, tau)$:

$ d arrow.l "mix"(d, thick 1.3 hat(c) + 0.14 N, thick 0.85 e), quad L arrow.l L + e (0.45 L + 0.1). $

Launched strands run along the tangent, straighter and a little longer. (The 0.1 is reduced on fine, short fur such as a muzzle.) Away from edges the opposite happens: strands are drawn closer to the skin, which makes the contrast stronger.

#figure(
  stack(spacing: 2mm, image("fig/edge.svg", width: 100%),
    grid(columns: (1fr, 1fr, 1fr), align: center, ..([Looking ahead], [Off], [On]).map(t => text(font: sans, size: 9.2pt, t)))),
  caption: [Fur combed to the right over a rounded edge. Left: from the same root, a short strand sees flat skin and a long one sees it turned away. Teal strands are the ones that launch.],
)

The measure scales correctly. On a bend of radius $R$, the look-ahead gives $tau = sin(h \/ R)$, so only the ratio of strand length to radius counts. Putting the two thresholds into that expression, a strand starts to lift when $L$ is about $0.28 R$ and is fully launched at about $1.1 R$.

Two exceptions keep it honest. A strand under the hand does not launch, and neither does one that would head into the floor.

#figure(
  block(width: 84%, grid(columns: 3, column-gutter: 4mm, row-gutter: 2.2mm,
    ..(0, 1, 2).map(i => box(clip: true, radius: 2.5mm, image("fig/ear" + str(i) + ".jpg", width: 100%))),
    ..([Off], [On], [Launched strands lit]).map(t => align(center, text(font: sans, size: 9.2pt, t))))),
  caption: [The wolf from the side. The effect finds the ear tips, the brow and the cheek ruff by itself.],
)

#next[The flick follows the combing direction, which nobody can change yet.]

// ------------------------------------------------------------ 7
= Comb it

The last map stores the combing direction $f$ itself: a 3D vector per texel, tangent to the skin. Its length says how flat the fur lies, because the growth direction at the root is $"normalize"(N + f)$. A length of 0 stands the fur straight up.

It is painted by dragging. Each dab lays down the direction of the stroke, projected onto the skin at every texel it touches. The direction is averaged over a few dabs, so that a shaky hand still combs straight.

One map now drives three things: the way the fur grows, how closely it hugs the skin, and where Step 6 looks for edges. That is why a single gesture does so much. Comb one stroke across a tetrahedron, apply its direction to the whole shape, and the coat turns windblown, with strands streaming off the edges that face away.

#figure(
  block(width: 84%, row(("fig/comb0.jpg", [No combing]), ("fig/comb1.jpg", [One direction everywhere]), ("fig/comb2.jpg", [Cheeks swept back]))),
  caption: [Combing. The centre picture is one stroke followed by _Fill_. On the right, two strokes sweep the wolf's ruff toward the ear.],
)

// ------------------------------------------------------------ frame
#heading(numbering: none, level: 1)[Putting a frame together]

#figure(
  table(columns: (auto, 1fr, auto),
    [Pass], [Work], [Writes],
    [Sites], [Move the sites along small circles, on the CPU], [Float texture, 2 texels per site],
    [Petting], [Fade and stamp the petting map], [512 × 512, half float, 2 copies],
    [Strands], [Find each root's cell and ease its length and lean], [1 texel per strand, 8-bit, 2 copies],
    [Shadow], [Half the strands, twice as wide], [1024 × 1024 depth],
    [Skin], [Floor, skin, eyes and noses], [Screen],
    [Fur], [150,000 ribbons, 18 vertices each], [Screen, multisampled], ..rules),
  caption: [One frame, in order. The ball's petting map is 512 × 256.],
)

The triangle lookup loops over the nearby sites several times, so it runs once per strand in the third pass. The 2.7 million vertices of the last pass only read its result. When nothing moves, the loop stops.

== What was checked

- *Cells:* against SciPy's triangulation at 262,144 points. Largest difference in length: 0.00002.
- *Average length:* the formula in Step 1 against 20,000 random samples. They agree to within 0.001.
- *Petting:* after the fade, every pixel matches the starting image, in half float and in 8-bit.
- *Maps:* saving and reloading returns every texel unchanged, including colour where droop is 0.

== Limits

- *Speed is measured on one card.* On a Radeon RX 6900 XT, 150,000 strands take about 1 ms a frame, and 1.3 ms while the mesh moves or the fur is petted. Slower hardware still needs testing. The shader lowers its strand count by itself if frames take too long.
- *Strands ignore each other.* They respond to the skin, the hand and the floor, but not to other hair.
- *Strands know only the skin they grow from.* Each treats it as a patch that curves away from its root. Skin elsewhere, such as an eye or a tail resting on a leg, does not push the fur aside.
- *Some tips have no cell.* At the very end of an ear, the normal line may miss every triangle. Those strands fall back to the undercoat.

== Where it could go

Storing a velocity beside the push would let petted fur overshoot and settle, instead of easing back. The same turn $tau$ could drive colour, for sun-bleached edges, or shading, so that light wraps further around tight forms. And because Step 5 needs only a mesh with UVs, other shapes are a matter of supplying one.

// ------------------------------------------------------------ related work
#pagebreak()
#heading(numbering: none, level: 1)[Related work]

Most of the parts in this report have a history. Here is where they come from, and which ones we could not find elsewhere.

*Fur.* Van Gelder and Wilhelms grew individual hairs on a triangle mesh in 1997, with a stiffness setting that decides how far gravity bends them @vangelder. Lengyel and colleagues later drew fur as shells on any surface at interactive rates, with local control over its colour, length and direction @shells.

*Tufts.* Pulling hairs toward a shared centre is standard practice. A patent that Bruderlin filed in 1999 scatters clump centres by density and sets how far each hair's tip moves toward the centre hair's tip @bruderlin. The clump modifier in Maya's XGen also spreads clump points by density and draws the surrounding hairs in @xgen. In this shader the cell sets the _length_ as well as the lean, so each tuft rises to a point by itself.

*Painted maps.* Painting fur settings onto a model, storing them as maps, and combing by dragging the way the fur should lie were all in Maya's fur tools by 2012 @mayafur. Steps 3 and 7 do the same for this shader's own settings.

*Petting.* Games already leave marks in soft surfaces this way. Tran's interactive grass keeps a texture of directions that each blade reads to know which way to bend @tran. Wronski's snow swaps two textures every frame and slowly refills the footprints @wronski. Hosoi and colleagues study the feel of stroking deep fur in virtual reality, with visuals and touch feedback that follow the hand @hosoi. Step 4 brings the grass and snow ideas to fur, and Step 5 moves them from flat ground to any mesh.

*Delaunay cells in a shader.* The lifting idea behind Step 1 dates from 1979 @brown. Shadertoy already has a shader named _Random Delaunay Triangulation_ @tomkh. We have not compared its method with ours.

*Fur that responds to shape.* This is the closest work to Step 6. Bruderlin's patent has artists place extra control hairs along the sharp rim of an ear, so that the fur there lines up properly @bruderlin. PatchLocks, posted in December 2026, trains a generative model on patches of fur together with the height and normals of the skin beneath them, and its strands match better with that information than without it, though not measurably on ears @patchlocks. PatchLocks _learns_ how fur answers the shape below. Step 6 _states_ one such answer as a rule: one measurement, two thresholds.

== What may be new

We found no earlier version of two things:

- *Length from a cell.* A strand length that is an exponential of the strand's position inside a Delaunay triangle, with the exact formula for its average.
- *The edge flick.* Measuring how far the skin turns along the combing direction, over the strand's own length, and launching the strand along the tangent when it turns too far.

That is the result of a short web search, not a proof. Studios often keep their tools to themselves, and the same idea may exist under another name. Anyone who needs either of these to be new should look further than we did.

// ------------------------------------------------------------ appendix
#pagebreak()
#heading(numbering: none, level: 1)[The code]

This is the shader's own source, GLSL ES 3.00. `furLength()` needs only a position and a texel of the control map, so it can also drive a shell-based fur or a height field.

#show raw.where(block: true): it => block(fill: pale, inset: 4.5mm, radius: 2.5mm, width: 100%, text(size: 7.8pt, it))
#show raw.where(block: true): set par(justify: false, leading: 0.48em)
#heading(level: 2, numbering: none)[Length]
#raw(read("code/length.glsl"), lang: "c", block: true)
#heading(level: 2, numbering: none)[Petting]
#raw(read("code/petting.glsl"), lang: "c", block: true)
#heading(level: 2, numbering: none)[Edges]
#raw(read("code/edge.glsl"), lang: "c", block: true)

#show bibliography: set heading(numbering: none)
#show bibliography: set par(justify: false, leading: 0.55em, spacing: 0.8em)
#show bibliography: it => { show grid: set text(size: 9.2pt); set text(size: 9.2pt); it }
#bibliography("refs.yml", title: "References", style: "ieee")
