// One frame of the petting map, for the texel at point q on the surface, facing n.
// v.xyz = which way the fur is pushed, a tangent of length 0 to 1. v.a = pressure.
// The hand moved from a to b, on skin facing palm. stroke = its direction, scaled
// 0 to 1 by speed.
// hand = radius, pressure, splay, distance moved in hand widths.
vec4 petStep(vec4 v, vec3 q, vec3 n, vec3 a, vec3 b, vec3 palm, vec3 stroke,
             vec4 hand, float dt, float life) {
  // Fade. Pressure lets go twice as fast, so fur stands up first and uncombs after.
  v *= exp(-3.0 * dt / life * vec4(1.0, 1.0, 1.0, 2.0));
  if (hand.y <= 0.0) return v;

  // Nearest point of this frame's path, so a fast hand leaves no gaps.
  vec3 ab = b - a;
  vec3 c = a + ab * clamp(dot(q - a, ab) / max(dot(ab, ab), 1e-9), 0.0, 1.0);
  vec3 away = (q - c) / hand.x;
  float touch = 1.0 - smoothstep(0.35, 1.0, length(away));
  touch *= smoothstep(-0.3, 0.2, dot(n, palm));   // not through to the far side of an ear

  // Comb along the stroke, splay out from under the palm, never backwards.
  float s2 = dot(stroke, stroke);
  if (s2 > 1e-6) away -= stroke * min(dot(away, stroke), 0.0) / s2 * sqrt(s2);
  vec3 push = stroke + away * 1.5 * hand.z;
  push -= n * dot(n, push);
  push *= sqrt(hand.y) / max(1.0, length(push));

  // Combed fur stays put under a still hand; loose fur splays quickly.
  float held = min(length(v.xyz), 1.0);
  float turn  = 1.0 - exp(-(hand.w * 2.5 + dt * mix(9.0, 1.0, held)));
  float press = 1.0 - exp(-(hand.w * 2.0 + dt * 14.0));
  v.xyz = mix(v.xyz, push, touch * turn);
  v.a   = max(v.a, mix(v.a, hand.y, touch * press));
  return v;
}

// Strand shader, t = 0 at the root and 1 at the tip.
// Growth direction d, laid down along the push.
vec3 petLean(vec3 d, vec3 normal, vec4 pet, float t) {
  return d - normal * 0.92 * pet.a + pet.xyz * 1.9 * (0.35 + 0.65 * t);
}

// Point p on a strand of length L, pressed into a thin layer over the skin.
// field = distance field at p: xyz = away from the surface, w = height above it.
// vary = a random 0 to 1 per strand, so the layer keeps some depth.
vec3 petHug(vec3 p, vec4 field, float t, float L, vec4 pet, float vary) {
  float layer = 0.02 + t * min(L, 0.35) * (0.08 + 0.14 * vary);
  return p - field.xyz * max(field.w - layer, 0.0) * pet.a;
}