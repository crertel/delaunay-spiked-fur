const int MAX = 64;
vec4 S[MAX];   // nearby sites: xy = offset from p, z = squared distance, w = random
int  n;

float cross2(vec2 a, vec2 b) { return a.x*b.y - a.y*b.x; }

// Barycentric weights of point x in triangle abc.
vec3 bary(vec2 a, vec2 b, vec2 c, vec2 x) {
  vec2 w = vec2(cross2(b-x, c-x), cross2(c-x, a-x)) / cross2(b-a, c-a);
  return vec3(w, 1.0 - w.x - w.y);
}

// Lift every site to height |d|^2. The Delaunay triangle over p is the lowest
// triangle of lifted sites that still covers p. Start from a huge triangle and
// keep swapping in the site that sits furthest below it.
vec3 delaunay(out vec4 A, out vec4 B, out vec4 C) {
  A = vec4( 0.0,  9.0, 1e3, 0.0);
  B = vec4(-9.0, -6.0, 1e3, 0.0);
  C = vec4( 9.0, -6.0, 1e3, 0.0);
  vec3 w = bary(A.xy, B.xy, C.xy, vec2(0.0));
  for (int k = 0; k < 24; k++) {
    vec3 e = B.xyz - A.xyz, f = C.xyz - A.xyz;
    vec2 g = vec2(e.z*f.y - f.z*e.y, f.z*e.x - e.z*f.x) / cross2(e.xy, f.xy);
    float h = A.z - dot(g, A.xy), low = -1e-5;
    int j = -1;
    for (int i = 0; i < n; i++) {
      float gap = S[i].z - dot(g, S[i].xy) - h;
      if (gap < low) { low = gap; j = i; }
    }
    if (j < 0) break;                       // nothing below: this is the cell
    vec4 D = S[j];
    vec3 u = bary(A.xy, B.xy, C.xy, D.xy);  // drop the corner that keeps p inside
    vec3 r = mix(vec3(1e9), w / max(u, 1e-9), greaterThan(u, vec3(1e-9)));
    if (r.x <= r.y && r.x <= r.z) A = D; else if (r.y <= r.z) B = D; else C = D;
    w = max(bary(A.xy, B.xy, C.xy, vec2(0.0)), 0.0);
  }
  return w;
}

// 0 on the edges of a cell, 1 at its centre.
float cellCentre(vec3 w) { return 3.0 * min(w.x, min(w.y, w.z)); }

// The tessellation multiplied into an exponential. k = 0 is a plain pyramid.
float spike(float x, float k) { return x * exp(k * (x - 1.0)); }

vec3 hash(ivec2 q) {
  uvec3 v = uvec3(uvec2(q + 32768), 77u) * 1664525u + 1013904223u;
  v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y;
  v ^= v >> 16u;
  v.x += v.y*v.z; v.y += v.z*v.x; v.z += v.x*v.y;
  return vec3(v) / 4294967296.0;
}

// One jittered site per unit square, 5x5 squares around p.
void gather(vec2 p, float jitter) {
  n = 0;
  ivec2 c = ivec2(floor(p));
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) {
    ivec2 q = c + ivec2(x, y);
    vec3 r = hash(q);
    vec2 d = vec2(q) + 0.5 + (r.xy - 0.5) * jitter - p;
    S[n++] = vec4(d, dot(d, d), r.z);
  }
}

// Fur length at p, from 0 to 1.
float delaunaySpike(vec2 p, float k) {
  vec4 A, B, C;
  gather(p, 0.8);
  return spike(cellCentre(delaunay(A, B, C)), k);
}

// Control map, one setting per channel, each stored 0 to 1:
// r = undercoat, g = spike length, b = spikiness k, a = droop
const vec4 RANGE = vec4(0.3, 0.9, 10.0, 1.5);

float furLength(vec2 p, vec4 map) {
  vec4 m = map * RANGE;
  return m.r + m.g * delaunaySpike(p, m.b);
}