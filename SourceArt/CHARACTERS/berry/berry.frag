#version 300 es
// The look of the berry, as one opaque pass. A draft: a Unity version needs the same few lines.
// A clear thin film, the soft flesh right behind it, ribbons of light and a bright heart deeper in. Nothing is transparent for the graphics chip, nothing shines outside the outline.
// Reads: color, relief, light, two from one small cube.
precision highp float;
uniform sampler2D uCol, uNor, uEmi; uniform samplerCube uIn; uniform vec3 uL, uEye; uniform float uTime, uGlow, uDebug;
in vec3 vP, vN, vT; in vec2 vU; out vec4 o;
const vec3 SIZE = vec3(1.27, 1.27, 1.17);
vec3 at(vec3 p, vec3 r, float k) { float b = dot(p, r), h = b * b - dot(p, p) + k * k; return p + r * (-b - .5 * (h + sqrt(h * h + .004)) / sqrt(sqrt(h * h + .004) + .02)); }   // where the look into the berry meets a shell of size k
float box(vec3 r, vec3 d, vec2 s, float e) { vec3 x = normalize(cross(vec3(0, 0, 1), d)), y = cross(d, x); float f = dot(r, d); vec2 q = abs(vec2(dot(r, x), dot(r, y)) / max(f, .05)) - s; float m = length(max(q, 0.)) + min(max(q.x, q.y), 0.); return smoothstep(e, e * .62, m) * step(.05, f); }   // a soft window that mirrors in the film
void main() {
  vec4 c = texture(uCol, vU), e = texture(uEmi, vU); vec3 q = texture(uNor, vU).xyz * 2. - 1.; q.xy *= smoothstep(.012, .05, length(q.xy));   // tiny steps of the 8 bit relief would show in the mirror
  vec3 N = normalize(vN), T = normalize(vT - N * dot(N, vT)), n = normalize(T * q.x + cross(N, T) * q.y + N * q.z), V = uEye;
  vec3 a = pow(c.rgb, vec3(2.2)), g = pow(e.rgb, vec3(2.2)); float ndv = clamp(dot(n, V), 0., 1.), film = e.a, breath = .90 + .10 * sin(uTime * 2.145 + vP.z * .9);
  float d = dot(n, uL), w = clamp((d + .45) / 1.45, 0., 1.); w *= w; vec3 light = vec3(1., .97, .92) * 1.75 * w + mix(vec3(.30, .29, .29), vec3(.52, .55, .60), n.z * .5 + .5);
  vec3 col = a * light + g * 1.6 * uGlow * breath;          // stem, sepals, open flesh
  // --- through the film
  vec3 p = vP / SIZE, r = normalize(refract(-V, normalize(mix(N, n, .5)), .80)); p *= .985 / max(length(p), .5);
  float an = uTime * .16; mat2 turn = mat2(cos(an), sin(an), -sin(an), cos(an)); vec3 d1 = at(p, r, .86), d2 = at(p, r, .50); d1.xy = turn * d1.xy; d2.xy = d2.xy * turn;     // two layers of ribbons drift past each other, slowly
  vec4 near = texture(uIn, d1); float silk = texture(uIn, d2).a; vec3 f1 = pow(near.rgb, vec3(2.2));
  float through = clamp(-dot(r, normalize(p)), 0., 1.), clear_ = smoothstep(.45, .97, through), far = clamp(.5 - .5 * dot(N, uL), 0., 1.);      // light that went in on one side gathers on the other
  vec3 m = p - vec3(0., 0., -.20), cl = m - r * dot(m, r); float ball = dot(cl, cl);                                                         // how close the look passes the heart
  float cloud = .30 + 1.25 * silk;                                                                                                           // the heart is a cloud, not a lamp
  vec3 glow = vec3(.60, 1., .97) * exp(-ball * 24.) * (.70 + .9 * silk) + vec3(.008, .72, .88) * exp(-ball * 4.6) * cloud * 1.15 + vec3(.001, .15, .20) + vec3(.10, .90, .95) * silk * silk * clear_ * .50;
  vec3 body = f1 * (.60 + .16 * w + .55 * far * far) * a * uGlow * breath + glow * uGlow * breath * mix(a, vec3(1.), .4 + .6 * clear_) * mix(.35, 1., clear_) + a * light * vec3(.008, .045, .055);
  body *= 1. - .38 * smoothstep(.12, .50, length(q.xy));    // the film bends in at a crack and shows its edge as a thin dark line
  body *= mix(vec3(.03, .30, .42), vec3(1.), smoothstep(.0, .60, ndv));           // the look is longest through the film at the edge, so its tint is deepest there
  col = mix(col, body + g * uGlow * breath * 1.5, film);
  // --- the mirror on the film: a crisp window, a low bounce, a clear edge
  vec3 nm = normalize(mix(N, n, .30)), rf = reflect(-V, nm); float fr = .04 + .96 * pow(1. - clamp(dot(nm, V), 0., 1.), 5.), gloss = smoothstep(.55, .8, c.a);
  vec3 room = mix(vec3(.05, .19, .21), vec3(.34, .66, .71), smoothstep(-.5, .9, rf.z));
  float win = box(rf, normalize(uL + vec3(0, 0, .25)), vec2(.13, .25) - .02, .19) * (.30 + 1.05 * smoothstep(.15, .95, rf.z)), low = box(rf, normalize(vec3(-uL.xy * 1.2, -.25) + V * .25), vec2(.04, .50), .30);
  col += gloss * (fr * room * .85 * film + win * film * smoothstep(.30, .10, length(q.xy)) * (.55 + fr) * vec3(.95, 1., 1.) + low * .10 * vec3(.75, .92, 1.));
  col += (1. - gloss) * .05 * pow(clamp(dot(n, normalize(uL + V)), 0., 1.), 24.);
  float hot = max(col.r, max(col.g, col.b)); col = mix(col, vec3(.74, 1., 1.) * hot, clamp((hot - 1.) * .5, 0., .70));     // very strong light turns white, as on film
  col = col / (1. + .9 * max(max(col.r, max(col.g, col.b)) - .88, 0.));   // soft shoulder, keeps the hue
  if (uDebug > .5) col = vec3(.36) * light;
  if (uDebug > 2.5) { o = gl_FrontFacing ? vec4(0., 0., 0., 1.) : vec4(1., 0., 0., 1.); return; }
  o = vec4(pow(col, vec3(1. / 2.2)), 1.);
}
