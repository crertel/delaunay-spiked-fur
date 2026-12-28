// The mesh as two textures. uTri never changes: a triangle's three corners and the triangle
// over each edge, 16 bits each (65535 = none). The vertex texture says where every vertex is
// now: positions in the top half, normals in the bottom half. To animate, change only that one.
uniform usampler2D uTri;
vec3 vtx(sampler2D s, uint i, int half_) {
  int row = int(i) / 512 + half_ * textureSize(s, 0).y / 2;
  return texelFetch(s, ivec2(int(i) % 512, row), 0).xyz;
}
void corners(int t, out uvec3 v, out uvec3 next) {
  uvec4 c = texelFetch(uTri, ivec2(t % 512, t / 512), 0);
  v = uvec3(c.x & 65535u, c.x >> 16, c.y & 65535u);
  next = uvec3(c.y >> 16, c.z & 65535u, c.z >> 16);
}

// Walk over the skin from q in triangle t, a distance s along d, crossing from triangle to
// triangle. Returns the normal there; t, q and d come back ready to walk on.
vec3 walk(sampler2D verts, inout int t, inout vec3 q, inout vec3 d, float s) {
  for (int k = 0; ; k++) {
    uvec3 v, next;
    corners(t, v, next);
    vec3 a = vtx(verts, v.x, 0), b = vtx(verts, v.y, 0), c = vtx(verts, v.z, 0);
    vec3 g = cross(b - a, c - a), f = normalize(g);
    d = normalize(d - f * dot(d, f));                    // bend the path onto this triangle
    vec3 e0 = cross(f, b - a), e1 = cross(f, c - b), e2 = cross(f, a - c);
    vec3 speed = -vec3(dot(d, e0), dot(d, e1), dot(d, e2));
    vec3 room = max(vec3(dot(q - a, e0), dot(q - b, e1), dot(q - c, e2)), 0.0);
    vec3 far = mix(vec3(1e9), room / max(speed, 1e-12), greaterThan(speed, vec3(1e-9)));
    float go = min(far.x, min(far.y, far.z));            // distance to the edge we leave by
    uint to = go == far.x ? next.x : go == far.y ? next.y : next.z;
    if (go >= s || to == 65535u || k > 48) {
      q += d * min(go, s);
      float wa = dot(cross(c - b, q - b), g), wb = dot(cross(a - c, q - c), g);
      float wc = dot(g, g) - wa - wb;
      return normalize(vtx(verts, v.x, 1) * wa + vtx(verts, v.y, 1) * wb
                     + vtx(verts, v.z, 1) * wc);
    }
    q += d * go;
    s -= go;
    t = int(to);
  }
}

// Curvature as a strand feels it. Look ahead along the comb direction by about the strand's
// own length and see how far the skin has turned away: 0 = flat or hollow, 1 = turned a right
// angle. A short hair ignores a bend that a long one flies off.
float lookAhead(float L) { return 0.8 * max(L, 0.12); }
float edgeTurn(float near, float far) { return smoothstep(0.22, 0.75, max(near, far)); }

// Over an edge, leave along the tangent and stay straight instead of bending round.
vec3 edgeLaunch(vec3 d, vec3 normal, vec3 comb, float edge) {
  return mix(d, comb * 1.3 + normal * 0.14, 0.85 * edge);
}