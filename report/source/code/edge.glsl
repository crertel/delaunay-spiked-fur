// Curvature as a strand feels it. Look ahead along the comb direction by about the
// strand's own length and see how far the skin has turned away: 0 = flat or hollow,
// 1 = turned a right angle. A short hair ignores a bend that a long one flies off.
// field(p).xyz = direction away from the surface, from a distance field.
float edgeTurn(vec3 p, vec3 comb, float L) {
  float ahead = 0.8 * max(L, 0.12);
  float near = dot(field(p + comb * ahead * 0.5).xyz, comb);
  float far  = dot(field(p + comb * ahead).xyz, comb);
  return smoothstep(0.22, 0.75, max(near, far));
}

// Over an edge, leave along the tangent and stay straight instead of bending round.
vec3 edgeLaunch(vec3 d, vec3 normal, vec3 comb, float edge) {
  return mix(d, comb * 1.3 + normal * 0.14, 0.85 * edge);
}