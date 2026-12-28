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

#v(3mm)
#block(fill: pale, inset: (x: 5mm, y: 3.6mm), radius: 2.5mm, width: 100%)[
  #set par(justify: false)
  #text(font: sans, size: 10pt)[*Reading this beside the code?* The steps describe the shader as first written. It has since become faster and now works on moving meshes, which changed how some steps are carried out but not what they do. The #link(<addendum>)[addendum] on page #context counter(page).at(<addendum>).first() covers every difference.]]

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

Strands don't jump to a new length. Each keeps its current length in a texture and moves toward the target by a factor $1 - e^(-7 Delta t)$ per frame, so fur grows and shrinks as you paint. The same easing hides the moment when drifting sites cause a triangulation to flip.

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

So each strand looks ahead. Let $hat(c)$ be the unit direction in which it is combed. Step along it by about the strand's own length and read the surface normal $n$ there from the distance field:

$ tau = max(n(P + 1/2 h hat(c)) dot hat(c), thick n(P + h hat(c)) dot hat(c)), quad h = 0.8 max(L, 0.12). $

At the root, the normal is perpendicular to $hat(c)$, so $tau$ starts at 0. It is the sine of the angle by which the skin has turned away. Flat or hollow skin gives 0 or less. An edge gives up to 1.

The strand launches by the amount $e = "smoothstep"(0.22, 0.75, tau)$:

$ d arrow.l "mix"(d, thick 1.3 hat(c) + 0.14 N, thick 0.85 e), quad L arrow.l L + e (0.45 L + 0.1). $

Launched strands run along the tangent, straighter and a little longer. (The 0.1 is reduced on fine, short fur such as a muzzle.) Away from edges the opposite happens: strands are drawn closer to the skin, which makes the contrast stronger.

#figure(
  stack(spacing: 2mm, image("fig/edge.svg", width: 100%),
    grid(columns: (1fr, 1fr, 1fr), align: center, ..([Looking ahead], [Off], [On]).map(t => text(font: sans, size: 9.2pt, t)))),
  caption: [Fur combed to the right over a rounded edge. Left: from the same root, a short strand sees flat skin and a long one sees it turned away. Teal strands are the ones that launch.],
)

The measure scales correctly. On a bend of radius $R$, the look-ahead gives $tau = h \/ sqrt(R^2 + h^2)$, so only the ratio of strand length to radius counts. Putting the two thresholds into that expression, a strand starts to lift when $L$ is about $0.28 R$ and is fully launched at about $1.4 R$.

_The current code no longer uses a distance field. It walks over the triangles instead: see #link(<walk>)[the addendum]._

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

- *Speed is unmeasured.* Every picture here came from a software renderer. The shader lowers its strand count by itself if frames take too long, but frame rates on real graphics hardware still need testing. _Since measured: see #link(<results>)[the addendum]._
- *Strands ignore each other.* They respond to the skin, the hand and the floor, but not to other hair.
- *Thin parts are blurred.* The distance field has 64 cells per side, so contact on the thinnest parts of an ear is approximate. _The field is gone from the current code, and #link(<limits>)[other limits] have taken its place._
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

// ------------------------------------------------------------ addendum
#pagebreak()
#heading(numbering: none, level: 1)[Addendum: faster, and on the move] <addendum>

_27 and 28 December 2026_

The steps above were written for a shape that holds still, and nobody had timed them on a graphics card. This addendum covers what happened next. The shader now takes less than half the time, stops working when nothing changes, and follows a mesh that bends. It also takes separate colour maps for the undercoat and the guard hairs. Fur now trails behind movement, stays full at a distance and glows with the light behind it.

The idea is untouched. Length still comes from a Delaunay cell, and the painting, petting, combing and edge flick behave as described.

== Two things stood in the way

*The cells were found again every frame.* On a Radeon RX 6900 XT a frame took 2.4 to 3.0 ms, and about two thirds of that was one pass: finding each strand's triangle. The answer only changes if the sites do, and the sites only moved because they drifted slowly for show.

*The distance field was the mesh, baked.* Steps 4 to 6 read a 64#super[3] grid holding the distance to the skin. Bend the mesh and every value in it is wrong. Building one took a good part of the loading time, so making a new one each frame was out of the question.

== Solve once

The drift is gone. Each strand's cell is found once and kept until the seed, the number or irregularity of the cells, the shape or the strand count changes. A _Wind_ setting brings back the life that drift gave, by bending the strands and leaving the cells alone. With no wind and no hand on it, the page draws nothing at all.

== Pack tightly

Every direction the shader stores has length 1, so two numbers are enough and the third can be rebuilt. Normals are folded onto an octahedron and flattened to a square. The comb direction always lies along the skin, so it is stored as two numbers in the plane of the skin.

#figure(
  table(columns: (auto, 1fr, 1fr, 1fr, 1fr),
    [Texture], [R], [G], [B], [A],
    [Root], [triangle, marking, fineness], [place in the triangle], [map $u, v$], [longest it may grow],
    [Cell], [lean], [$x$, cell's random number], [–], [–],
    [Groom], [length, height in the spike], [lean], [comb], [droop, tint],
    [Pose 1], [position $x$], [position $y$], [position $z$], [normal],
    [Pose 2], [tangent], [curvature], [curvature, edge $e$, pressure], [petting push],
    [Pose 3], [trailing $x, y$], [trailing $z$], [–], [–],
    [Skin point], [position $x$], [position $y$], [position $z$], [normal],
    [Triangle], [corners 1, 2], [corner 3, neighbour 1], [neighbours 2, 3], [–],
    [Vertex], [$x$], [$y$], [$z$], [–],
    [Spring], [$x$], [$y$], [$z$], [–], ..rules),
  caption: [What is stored now. The first six have one texel per strand. _Skin point_ has one per texel of the maps and is used for petting. _Vertex_ holds positions, then normals. _Spring_ is three textures, for offset, speed and last place, with one texel per vertex. Each channel is 32 bits, usually split into two 16-bit numbers or smaller.],
)

Packing did not make anything faster, because reading textures was never the bottleneck. It did save memory and fix a flaw: lean used to be kept in 8 bits and then divided by the strand's length, which magnified the rounding on short hair.

== Follow the mesh

The rule is that nothing may be stored that depends on where the mesh is. So everything is kept _relative to a triangle_:

- *A root* is a triangle and a place inside it, not a position.
- *Lean and comb* are measured along an edge of that triangle, so they turn with the skin.
- *Cells, painted maps and petting* are worked out on the mesh at rest. They describe the coat, not the pose.

One texture says where every vertex is now. A new pass, run once per strand, reads it, finds the root and works out how the skin lies around it. Everything drawn afterwards uses that result. To animate the fur, change that one texture, from a script or on the graphics card.

#figure(
  grid(columns: 3, gutter: 3mm, ..("cat0", "cat1", "cat2", "wolf0", "wolf1", "wolf2").map(n => image("fig/add_" + n + ".jpg", width: 100%))),
  caption: [At rest on the left, then twisted and bent. Only the vertices change between the pictures.],
)

== Walk instead of looking up <walk>

Without the distance field, a strand needs another way to know the skin nearby. There are two parts.

*Close to the root*, the skin is treated as a curved patch. Its curvature comes from how the normals differ between the triangle's three corners. That is enough to lay a strand along the skin, or press it down under a hand.

*Further along*, for the edge flick, the strand walks. It starts at its root, heads in the comb direction $hat(c)$, and crosses from triangle to triangle, bending its path onto each one. Writing $n(s)$ for the normal after walking a distance $s$, Step 6 becomes

$ tau = max(n(h\/2) dot hat(c), thick n(h) dot hat(c)), quad h = 0.8 max(L, 0.12). $

The path now follows the skin instead of leaving it in a straight line. On a bend of radius $R$ this gives $tau = sin(h\/R)$ for turns up to a right angle, so a strand still starts to lift when $L$ is about $0.28 R$, but is fully launched at about $1.1 R$ instead of $1.4 R$. The walk needs only the current vertices and a list of which triangles touch, and that list never changes.

*Next to an eye*, each root also stores how long its strand may grow. The skin runs on behind the eyeballs, and the distance field used to push that fur out of the way. An eye moves with the skin around it, so one number per root holds in every pose.

== Colour the layers

Length is undercoat plus spike, so the shader knows where on each strand the undercoat ends. The part that stands out past it plays the role of a _guard hair_. Three optional maps use this: one colours the undercoat, one colours the guard hairs, and one sets the shine of each and how rough they are. The change happens between 0.6 and 1.3 times the undercoat's length.

#figure(
  block(width: 82%, grid(columns: 3, gutter: 3mm, ..("look0", "look1", "look2", "look3", "look4", "look5").map(n => image("fig/add_" + n + ".jpg", width: 100%)))),
  caption: [Top left: a plain blue undercoat map and a plain red guard hair map. The rest are example coats from the page. Beside it: _Leopard_, with dark guard hairs over a paler undercoat. Bottom: _Tiger_, striped in both layers, then _Silver fox_ and a close-up of it. One texel of its guard hair map covers about one hair, so single white hairs stand among the black.],
)

== Let it trail

Fur that turns rigidly with the body looks like carpet. So every vertex now carries a point on a spring, 0.2 out from the skin, where the ball has a radius of 1. With $x$ the place where that point belongs and $y$ the place where it is,

$ dot.double(y) = omega^2 (x - y) + 1/2 omega (dot(x) - dot(y)) - a dot(y). $

The first term pulls the point back, the second damps the swing, and the last is the drag of the air, which holds fur back while the body moves on. One setting, _Trailing_, lowers $omega$ from 18 to 5.5 per second and raises $a$ from 0 to 5.

A strand blends the offset $y - x$ of its triangle's three corners and leans by it, more toward the tip and more if it is long. No two strands lean quite alike.

These springs are the one thing remembered from one frame to the next. They hold no picture of the mesh, only how far behind the fur is, so any animation works without preparation. A frame is cut into steps of at most 1/480 s, as long as it is no longer than 1/20 s, so fur swings much the same at 30 and at 144 frames per second. A jump of more than 1 counts as a cut and starts the springs afresh. Three seconds after the last movement they stop, exactly at rest.

#figure(
  block(width: 82%, row(gap: 3mm, ("fig/add_trail0.jpg", [Trailing 0]), ("fig/add_trail1.jpg", [0.5, the default]), ("fig/add_trail2.jpg", [1]))),
  caption: [The same instant of a wolf shaking its head. Only the fur differs.],
)

== Fewer strands, far away

A strand thinner than a pixel can only be drawn as a scatter of dots. From far away every strand is that thin, so the coat dissolved into a pattern, while still costing nearly as much as close up.

Now strands are left out and the rest made wider to cover for them. If half a strand's width at the root would come to $w$ pixels, the share that is kept is

$ p = min(1, w \/ 0.6), $

and each is drawn $1\/p$ times as wide. The first strands in the list are always spread evenly over the skin, so leaving some out means stopping early. The last ones before the stop get thinner and thinner, so that none pops in or out as the distance changes.

#figure(
  block(width: 82%, row(gap: 3mm, ("fig/add_far0.png", [Every strand]), ("fig/add_far1.png", [Fewer, wider]), ("fig/add_far2.png", [Reference]))),
  caption: [The wolf from four times as far, enlarged. The reference has every strand, drawn at four times the resolution and averaged down.],
)

Compared with such references at 2, 4 and 8 times the distance, the average error in tone falls by 45 to 79%. On the cat, graphics time falls from 0.91 to 0.48 ms at 4 times the distance, and from 1.00 to 0.32 ms at 8 times.

== Light through the fur

Hair lets light through. This is the third path that measurements of hair describe @marschner, beside the two highlights of Step 2. It shows when the light is behind the animal, so the page now has a setting that moves the light around.

The new term is brightest where the light goes almost straight on through the strand. Let $phi$ be the angle between the directions to the light and to the eye, seen along the strand:

$ "through" = e^(-5 (T dot omega_l + T dot omega_v)^2) dot e^(-4 (1 + cos phi)). $

It takes the hair's own colour, because the light has crossed it, and is shadowed less than the rest, because it reaches deeper into the coat. It starts a little above the skin.

Moving the light also uncovered a fault. Only the far side of the skin used to cast a shadow, so light from behind leaked between the hairs and left bright specks on the face. Both sides now block it.

#figure(
  block(width: 100%, row(gap: 3mm, ("fig/add_glow0.jpg", [Without]), ("fig/add_glow1.jpg", [With]), ("fig/add_glow2.jpg", [Without]), ("fig/add_glow3.jpg", [With]))),
  caption: [Light from behind, without and with the light that comes through. It is clearest along the edges and on the ears.],
)

== Results <results>

#figure(
  table(columns: (1fr, auto, auto, auto),
    [Graphics time per frame], [Before], [Now], [Now, mesh moving],
    [Ball], [2.6 ms], [1.1 ms], [1.2 ms],
    [Wolf], [3.0 ms], [1.4 ms], [1.4 ms],
    [Tetrahedron], [2.4 ms], [1.1 ms], [1.1 ms],
    [Cat], [2.8 ms], [1.2 ms], [1.2 ms], ..rules),
  caption: [150,000 strands at 1440 × 900 on a Radeon RX 6900 XT, in Chromium on Linux. Medians, with every pass running. When nothing changes, no frame is drawn.],
)

Bending the mesh and sending its vertices adds about 1 ms of script on the wolf and cat. That part disappears if the graphics card does the posing. Colour maps add no time that could be measured. Light through the fur adds 0.06 to 0.09 ms, and trailing about 0.02 ms while the mesh moves.

What remains is mostly the fur itself, 0.8 to 0.9 ms for 2.7 million vertices.

To check that nothing is left behind in an old pose, trailing was switched off, the mesh was turned under a fixed camera, and the picture compared with one where the camera went round a still mesh. At most 0.13% of pixels differed visibly, on all four shapes, combed and petted. Petting and painting on the turned mesh hit the same fur, posing by script and by shader agree, and a mesh sent back to rest matches one that never moved. With trailing on, that last match is exact too, once the fur has settled.

== What did not work

- *Shorter ribbons.* Six segments per strand instead of eight saved 0.1 ms and visibly changed 2 to 4% of pixels.
- *Walking per vertex.* The first version of the walk ran for all 18 vertices of a ribbon. The wolf went from 1.1 to 5.7 ms. Once per strand, the whole new pass takes 0.2 ms.
- *Smoothing the curvature.* Averaging it over neighbouring triangles looked worse than using each triangle's own.
- *Packing for speed.* It saved memory, not time.

== Limits now <limits>

- *Fur knows only the skin it grows from.* A tail resting on a leg overlaps the leg's fur. Eyes are the one exception.
- *The mesh must keep its triangles.* It can bend and stretch, but not be cut or rebuilt. It can have up to 65,535 vertices and as many triangles.
- *Cells stretch with the skin.* They are worked out at rest, so a strongly stretched patch has wide tufts.
- *One card has been timed.* It also runs in Firefox on the same computer. Phones, Safari and other cards are untested.

- *Only the mesh makes fur trail.* Turning the view moves the camera, not the animal, so the fur stays still.
- *Distant fur flickers slightly more.* Fewer, wider strands leave less to average over: from five times as far, 1.0% of the cat's pixels change visibly per frame while it turns, against 0.75% with every strand.

== The walk

This replaces the listing under _Edges_.

#raw(read("code/walk.glsl"), lang: "c", block: true)

#show bibliography: set heading(numbering: none)
#show bibliography: set par(justify: false, leading: 0.55em, spacing: 0.8em)
#show bibliography: it => { show grid: set text(size: 9.2pt); set text(size: 9.2pt); it }
#bibliography("refs.yml", title: "References", style: "ieee")
