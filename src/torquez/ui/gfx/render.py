"""Off-screen renderer for the 3D parts.

``render(nodes, camera, ...)`` returns a QImage with premultiplied alpha that the canvases paint
under their labels.  It uses OpenGL 3.3 (physically based shading, soft shadows, ambient occlusion,
hatched section cuts, supersampling) and falls back to a NumPy z-buffer when no OpenGL is available."""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Sequence

import numpy as np
from PySide6.QtCore import QSize
from PySide6.QtGui import (QColor, QImage, QMatrix4x4, QOffscreenSurface, QOpenGLContext, QSurfaceFormat,
                           QVector3D)

from . import mesh as M

Array = np.ndarray


# ------------------------------------------------------------------ scene description
@dataclass(frozen=True)
class Mat:
    """Surface description.  ``kind``: 0 plain, 1 car paint, 2 rubber, 3 raw casting, 4 brushed/turned metal,
    5 woven carbon / fabric, 6 tyre (lettering texture), 7 emissive."""
    color: tuple[float, float, float] = (0.6, 0.6, 0.62)
    metal: float = 0.0
    rough: float = 0.5
    coat: float = 0.0
    alpha: float = 1.0
    kind: int = 0
    emit: float = 0.0

    def tint(self, c: tuple[float, float, float], u: float) -> "Mat":
        return replace(self, color=tuple(a + (b - a) * u for a, b in zip(self.color, c)))

    def ghost(self, a: float) -> "Mat":
        return replace(self, alpha=a)


def rgb(c: QColor | str) -> tuple[float, float, float]:
    """sRGB colour to linear."""
    q = QColor(c)
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in (q.redF(), q.greenF(), q.blueF()))


STEEL = Mat((0.56, 0.57, 0.58), 1.0, 0.30, kind=4)
POLISHED = Mat((0.72, 0.72, 0.73), 1.0, 0.13)
GROUND = Mat((0.62, 0.62, 0.63), 1.0, 0.22)
FORGED = Mat((0.30, 0.30, 0.315), 1.0, 0.46, kind=3)
DARK_STEEL = Mat((0.17, 0.175, 0.185), 1.0, 0.36)
BLACK_OXIDE = Mat((0.055, 0.057, 0.062), 0.9, 0.38)
CAST_IRON = Mat((0.115, 0.118, 0.125), 0.75, 0.62, kind=3)
CAST_ALU = Mat((0.50, 0.51, 0.52), 0.92, 0.50, kind=3)
ALU = Mat((0.74, 0.75, 0.76), 1.0, 0.27)
BRASS = Mat((0.80, 0.58, 0.26), 1.0, 0.28)
BRONZE = Mat((0.62, 0.40, 0.20), 1.0, 0.34)
COPPER = Mat((0.86, 0.47, 0.30), 1.0, 0.26)
RUBBER = Mat((0.018, 0.018, 0.019), 0.0, 0.78, kind=2)
PLASTIC = Mat((0.022, 0.023, 0.025), 0.0, 0.46)
CERAMIC = Mat((0.86, 0.85, 0.80), 0.0, 0.18, coat=0.6)
FRICTION = Mat((0.15, 0.115, 0.09), 0.0, 0.85, kind=3)
RUSTY = Mat((0.30, 0.21, 0.155), 0.7, 0.62, kind=3)
CHROME = Mat((0.80, 0.80, 0.81), 1.0, 0.05)
SPRING_BLUE = Mat((0.03, 0.16, 0.42), 0.15, 0.32, coat=0.7)
ZINC = Mat((0.66, 0.58, 0.36), 1.0, 0.36)
LEATHER = Mat((0.028, 0.027, 0.027), 0.0, 0.58, kind=2)
CARBON = Mat((0.03, 0.031, 0.034), 0.2, 0.35, coat=0.9, kind=5)


@dataclass
class Node:
    key: Any                        # cache key of the geometry (hashable)
    mesh: Callable[[], Array] | Array
    mat: Mat
    m: Array = field(default_factory=lambda: np.eye(4))
    pid: str = ""
    clip: bool = True               # affected by the section plane
    shadow: bool = True
    skin: str = ""                  # "body" / "glass" / "lens": car skin passes with the mask atlas
    pick: bool = True
    plane: tuple[float, float, float, float] | None = None      # own section plane instead of Look.clip
    cap: tuple[float, float, float] | None = None               # own colour of the section face


@dataclass
class Camera:
    """``right``/``up`` are world directions of the screen axes.  Orthographic when ``fov`` is 0: then
    ``scale`` is pixels per world unit and ``centre`` the pixel position of ``target``."""
    target: Array
    right: Array
    up: Array
    scale: float = 1.0
    centre: tuple[float, float] = (0.0, 0.0)
    fov: float = 0.0
    dist: float = 1000.0
    radius: float = 1000.0          # size of the scene, for depth range, shadows and occlusion

    @property
    def back(self) -> Array:
        return np.cross(self.right, self.up)

    def view(self) -> Array:
        v = np.eye(4)
        v[0, :3], v[1, :3], v[2, :3] = self.right, self.up, self.back
        eye = np.asarray(self.target, float) + self.back * self.dist
        v[:3, 3] = -v[:3, :3] @ eye
        return v

    def proj(self, w: float, h: float) -> Array:
        p = np.zeros((4, 4))
        cx, cy = self.centre
        if self.fov:
            f = 1.0 / math.tan(math.radians(self.fov) / 2)
            n, fr = max(self.dist - self.radius * 3.2, self.dist * 0.05), self.dist + self.radius * 3.5
            p[0, 0], p[1, 1] = f * min(1.0, h / w) if w >= h else f, f if w >= h else f * w / h
            p[0, 2], p[1, 2] = -(2 * cx / w - 1), -(1 - 2 * cy / h)
            p[2, 2], p[2, 3], p[3, 2] = -(fr + n) / (fr - n), -2 * fr * n / (fr - n), -1
        else:
            p[0, 0], p[1, 1] = 2 * self.scale / w, 2 * self.scale / h
            p[0, 3], p[1, 3] = 2 * cx / w - 1, 1 - 2 * cy / h
            n, fr = self.dist - self.radius * 3, self.dist + self.radius * 3
            p[2, 2], p[2, 3], p[3, 3] = -2 / (fr - n), -(fr + n) / (fr - n), 1
        return p

    def project(self, pts: Any, w: float, h: float) -> Array:
        """World points to pixels, (n, 2)."""
        a = np.atleast_2d(np.asarray(pts, float))
        q = np.column_stack([a, np.ones(len(a))]) @ (self.proj(w, h) @ self.view()).T
        q = q[:, :2] / np.where(np.abs(q[:, 3:]) < 1e-9, 1e-9, q[:, 3:])
        return np.column_stack([(q[:, 0] + 1) / 2 * w, (1 - q[:, 1]) / 2 * h])


@dataclass
class Look:
    """Everything that is not geometry."""
    clip: tuple[float, float, float, float] | None = None   # plane n·x + d; the side with n·x + d > 0 is removed
    cap: tuple[float, float, float] = (0.50, 0.045, 0.022)
    hatch: float = 9.0                                      # px between hatch lines on section faces
    floor: float | None = None                              # z of the ground plane
    floor_color: tuple[float, float, float] = (0.02, 0.022, 0.025)
    reflect: float = 0.0
    light: tuple[float, float, float] = (-0.35, -0.55, 0.85)
    exposure: float = 1.0
    bright: float = 0.0                                     # 0 dark studio … 1 light studio
    ao: float = 1.0
    highlight: str = ""
    accent: tuple[float, float, float] = (1.0, 0.2, 0.02)
    car: Any = None                                         # skin data for the body passes (gfx.body.Skin)
    ssaa: float = 2.0


# ------------------------------------------------------------------ shaders
_VS = """#version 330 core
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN;
uniform mat4 uM, uV, uPr; uniform mat3 uNM; uniform float uFlipZ; uniform float uFloorZ;
out vec3 wP, wN, oP;
void main(){ vec4 w = uM * vec4(aP,1.0); vec3 n = uNM * aN;
  if(uFlipZ > 0.5){ w.z = 2.0*uFloorZ - w.z; n.z = -n.z; }
  wP = w.xyz; wN = n; oP = aP; gl_Position = uPr * uV * w; }"""

_ENV = """
float box(vec2 p, vec2 b, float s){ vec2 d = abs(p) - b; return (1.0-smoothstep(-s, s, d.x))*(1.0-smoothstep(-s, s, d.y)); }
vec3 envmap(vec3 d, float r){
  float s = 0.05 + r*0.9;
  float up = d.z;
  vec3 lo = mix(vec3(0.045,0.048,0.054), vec3(0.42,0.42,0.42), uBright);
  vec3 hi = mix(vec3(0.17,0.18,0.20), vec3(0.95,0.96,1.0), uBright);
  vec3 c = mix(lo, hi, smoothstep(-0.25-r, 0.45+r, up));
  // horizon glow, the long wall light of a photo studio
  c += mix(vec3(0.34,0.355,0.38), vec3(0.25), uBright) * exp(-pow((up-0.10)/(0.10+r*0.6), 2.0));
  float k = 1.0/(1.0+r*2.2);
  if(up > -0.2){
    vec2 q = d.xy / max(up, 0.12);
    // two long overhead soft boxes and a rim strip
    c += vec3(3.1,3.05,2.95)*k * box(q - vec2(0.0,-0.75), vec2(2.6,0.34), s) * smoothstep(0.0,0.25+r*0.4,up);
    c += vec3(1.7,1.8,2.0)*k * box(q - vec2(0.0,0.95), vec2(2.4,0.22), s) * smoothstep(0.0,0.25+r*0.4,up);
  }
  float az = atan(d.y, d.x);
  c += vec3(1.5,1.42,1.30)*k * box(vec2(az+2.2, up-0.30), vec2(0.34,0.26), s*0.9);
  c += vec3(0.9,1.0,1.2)*k * box(vec2(az-0.75, up-0.28), vec2(0.30,0.30), s*0.9);
  c += vec3(0.7)*k * box(vec2(az+0.55, up-0.22), vec2(0.18,0.30), s*0.9);
  return c;
}
vec3 irr(vec3 n){
  vec3 a = mix(vec3(0.055,0.058,0.066), vec3(0.42), uBright), b = mix(vec3(0.42,0.43,0.45), vec3(0.88), uBright);
  return mix(a, b, 0.5+0.5*n.z) + vec3(0.10,0.095,0.085)*max(0.0,-n.y) + vec3(0.05,0.06,0.07)*max(0.0,n.y);
}
"""

_NOISE = """
float h31(vec3 p){ p = fract(p*vec3(0.1031,0.1030,0.0973)); p += dot(p, p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float vn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.0-2.0*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x), mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x), f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x), mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x), f.y), f.z); }
vec3 bump(vec3 p, vec3 n, float f, float a){ float e = 0.35/f; float c = vn(p*f);
  vec3 g = vec3(vn((p+vec3(e,0,0))*f)-c, vn((p+vec3(0,e,0))*f)-c, vn((p+vec3(0,0,e))*f)-c); return normalize(n - a*(g - n*dot(g,n))); }
"""

_FS = """#version 330 core
in vec3 wP, wN, oP;
layout(location=0) out vec4 oC; layout(location=1) out vec4 oG;
uniform vec3 uCol; uniform float uMetal, uRough, uCoat, uAlpha, uEmit; uniform int uKind;
uniform vec3 uEye, uL; uniform float uOrtho; uniform vec3 uBack; uniform mat4 uV;
uniform float uBright, uId, uHi; uniform vec3 uAccent;
uniform vec4 uClip; uniform float uClipOn, uHatch; uniform vec3 uCap; uniform float uCapOwn;
uniform mat4 uLVP; uniform sampler2D uShadow; uniform float uShOn, uShTexel, uShBias;
uniform sampler2D uAtlas, uAtlas2, uText; uniform int uSkin; uniform vec4 uCar; uniform vec4 uWheels; uniform vec4 uWheelR; uniform vec4 uAtl; uniform float uTyreR, uRimR;
uniform float uFloorZ, uFlipZ;
""" + _ENV + _NOISE + """
float shadow(vec3 p, vec3 n){
  if(uShOn < 0.5) return 1.0;
  vec4 q = uLVP * vec4(p + n*uShBias, 1.0); vec3 c = q.xyz*0.5+0.5;
  if(c.x<0.0||c.x>1.0||c.y<0.0||c.y>1.0) return 1.0;
  float s = 0.0; float a = h31(vec3(gl_FragCoord.xy, 1.0))*6.283; mat2 r = mat2(cos(a),-sin(a),sin(a),cos(a));
  const vec2 k[12] = vec2[12](vec2(-.326,-.406),vec2(-.840,-.074),vec2(-.696,.457),vec2(-.203,.621),vec2(.962,-.195),vec2(.473,-.480),
     vec2(.519,.767),vec2(.185,-.893),vec2(.507,.064),vec2(.896,.412),vec2(-.322,-.933),vec2(-.792,-.598));
  for(int i=0;i<12;i++) s += texture(uShadow, c.xy + r*k[i]*uShTexel*3.2).r > c.z - 0.0008 ? 1.0 : 0.0;
  return s/12.0;
}
vec3 spec(vec3 F0, float r, float nv){ vec4 c0=vec4(-1.0,-0.0275,-0.572,0.022), c1=vec4(1.0,0.0425,1.04,-0.04);
  vec4 q = r*c0+c1; float a = min(q.x*q.x, exp2(-9.28*nv))*q.x+q.y; vec2 ab = vec2(-1.04,1.04)*a+q.zw; return F0*ab.x+ab.y; }
float ggx(float nh, float r){ float a = r*r; a = max(a*a, 1e-5); float d = nh*nh*(a-1.0)+1.0; return a/(3.14159*d*d); }
// car skin: (u, v) in the mask atlas for a point of the body surface
vec2 skinUV(vec3 p, vec3 n, out int zone){
  float L = uCar.x, R0 = uCar.y, H = uCar.z, W = uCar.w;
  float y = abs(p.y);
  bool nose = p.x < uAtl.x && n.z < 0.62, tail = p.x > uAtl.y && n.z < 0.55;
  if(nose){ zone = 1; float a = atan(p.y, R0 - p.x); return vec2(0.25 + a*R0/(2.0*uAtl.z), 0.75 - p.z/uAtl.w*0.25 + 0.25 ); }
  if(tail){ zone = 2; float a = atan(p.y, p.x - (L-R0)); return vec2(0.75 + a*R0/(2.0*uAtl.z), 0.75 - p.z/uAtl.w*0.25 + 0.25); }
  if(n.z > 0.36 && y < W*0.43){ zone = 3; return vec2((p.x+100.0)/(L+200.0), 0.5 + 0.125 + p.y/(W+200.0)*0.25); }
  zone = 0; return vec2((p.x+100.0)/(L+200.0), 0.5 - p.z/uAtl.w*0.5);
}
void main(){
  if(uClipOn > 0.5 && dot(uClip.xyz, wP)+uClip.w > 0.0) discard;
  vec3 V = uOrtho > 0.5 ? uBack : normalize(uEye - wP);
  vec3 N = normalize(wN);
  bool back = !gl_FrontFacing; if(uFlipZ > 0.5) back = !back;
  vec3 col = uCol; float metal = uMetal, rough = uRough, coat = uCoat, alpha = uAlpha, emit = uEmit;
  float vd = -(uV*vec4(wP,1.0)).z;
  if(back){
    if(uClipOn > 0.5 && uSkin == 0){
      // the inside of a cut solid seen through the section plane: draw it as a hatched section face
      vec3 cn = -uClip.xyz; if(dot(cn,V) < 0.0) cn = -cn;
      float h = abs(fract((gl_FragCoord.x + gl_FragCoord.y)/uHatch) - 0.5)*2.0;
      vec3 b = mix(uCol*0.6+0.03, uCap, 0.72);
      vec3 cc = uCapOwn > 0.5 ? uCap : b * mix(0.62, 1.0, smoothstep(0.10, 0.34, h));
      if(uHi > 0.5) cc = mix(cc, uAccent, 0.4);
      oC = vec4(cc, 1.0); oG = vec4(vec2(0.0), vd, uId); return;
    }
    N = -N;
  }
  if(uSkin == 0 && !back && dot(N,V) < 0.0) N = normalize(N - V*dot(N,V)*1.02);
  vec3 lamp = vec3(0.0);
  if(uSkin > 0){
    vec3 nn = normalize(wN); int zone; vec2 uv = skinUV(oP, nn, zone);
    vec2 dF = (oP.xz - uWheels.xy), dR = (oP.xz - uWheels.zw);
    if(abs(oP.y) > uWheelR.z && (length(dF) < uWheelR.x || length(dR) < uWheelR.y)) discard;
    vec4 a = texture(uAtlas, uv), b = texture(uAtlas2, uv);
    float glass = a.r, line = a.g, trim = a.b; float lampF = b.r, lampR = b.g, chrome = b.b;
    float open = max(glass, max(lampF, lampR)); if(uSkin == 1 && open > 0.02) trim = 1.0;
    if(uSkin == 3){
      // see-through body: panel gaps, window frames and lamp outlines stay visible
      float e = max(line, max(trim*0.55, chrome*0.6)); float w2 = smoothstep(0.02,0.45,open)*(1.0-smoothstep(0.55,0.98,open));
      col = mix(col, vec3(0.55,0.65,0.72), glass*0.8); col = mix(col, vec3(0.9), max(line,w2)*0.7);
      if(lampF > 0.5) col = vec3(1.0); if(lampR > 0.5) col = vec3(0.9,0.02,0.02);
      alpha = clamp(alpha*(1.0-0.45*glass) + 0.34*e + 0.30*w2 + 0.22*max(lampF,lampR), 0.0, 1.0); coat = 0.0;
      if(back) discard;
    } else if(uSkin == 1){
      if(open > 0.5) discard;
      if(back){ col = vec3(0.012); metal = 0.0; rough = 0.9; coat = 0.0; trim = 0.0; line = 0.0; chrome = 0.0; }
      if(trim > 0.02){ col = mix(col, vec3(0.012,0.012,0.013), trim); metal = mix(metal,0.0,trim); rough = mix(rough,0.42,trim); coat = mix(coat,0.0,trim);
        if(a.a < 0.6 && trim > 0.6){ // honeycomb grille
          vec2 g = (zone==0 ? oP.xz : vec2(oP.y, oP.z))/vec2(26.0,22.0); g.x += 0.5*floor(mod(g.y,2.0)); vec2 f = fract(g)-0.5;
          float hx = smoothstep(0.30,0.42,length(f*vec2(1.0,1.1))); col = mix(vec3(0.0015), vec3(0.03), hx); rough = 0.35; N = normalize(N + vec3(0.0,f.x,f.y)*hx*0.8); } }
      if(chrome > 0.02){ col = mix(col, vec3(0.8), chrome); metal = mix(metal,1.0,chrome); rough = mix(rough,0.12,chrome); coat = mix(coat,0.0,chrome); }
      col *= 1.0 - 0.93*line; rough = mix(rough, 0.9, line); coat *= 1.0 - line; metal *= 1.0-0.8*line;
    } else {
      if(open <= 0.5 || back) discard;
      if(lampF > 0.5){ col = vec3(0.85); alpha = 0.10; rough = 0.03; metal = 0.0; coat = 0.0; }
      else if(lampR > 0.5){ col = vec3(0.45,0.004,0.006); alpha = 0.72; rough = 0.05; metal = 0.0; coat = 1.0; }
      else { col = vec3(0.004,0.006,0.007); alpha = 0.62; rough = 0.03; metal = 0.0; coat = 0.0; }
      float edge = smoothstep(0.5,0.62,open); if(edge < 1.0){ col = mix(vec3(0.006), col, edge); alpha = mix(1.0, alpha, edge); }
    }
  }
  vec3 q = oP;
  if(uKind == 3){ N = bump(q, N, 0.80, 0.13); N = bump(q, N, 0.33, 0.045); col *= 0.95 + 0.10*vn(q*0.02); rough = clamp(rough + 0.08*(vn(q*0.25)-0.5), 0.05, 1.0); }
  else if(uKind == 4){ rough = clamp(rough + 0.07*(vn(vec3(length(q.xy)*2.2, q.z*0.9, 3.0))-0.5), 0.04, 1.0); }
  else if(uKind == 2){ N = bump(q, N, 0.9, 0.10); }
  else if(uKind == 5){ vec2 w = q.xy/5.0; float c = mod(floor(w.x)+floor(w.y),2.0); vec2 f = fract(w)-0.5; col *= mix(0.6,1.7,c); N = normalize(N + 0.18*(c>0.5?vec3(f.x,0,0):vec3(0,f.y,0))); }
  else if(uKind == 6){ float r = length(q.xy); float a = atan(q.y,q.x);
    N = bump(q, N, 0.9, 0.08);
    if(r < uTyreR*0.975 && r > uRimR){ float v = (r-uRimR)/(uTyreR-uRimR); float u = fract(a/6.28318+0.5); if(q.z > 0.0) u = 1.0-u; u = fract(u);
      float tx = texture(uText, vec2(u, 1.0-v)).r; col = mix(col, vec3(0.10), tx*0.75); rough = mix(rough,0.55,tx); } }
  else if(uKind == 1 && !back){ float fl = vn(q*1.6); N = normalize(N + (fl-0.5)*0.030); }
  if(uSkin != 2){ float hv = uHi; col = mix(col, uAccent, 0.38*hv); emit = max(emit, 0.10*hv); }
  float nv = clamp(dot(N,V), 0.02, 1.0);
  vec3 F0 = mix(vec3(0.04), col, metal);
  vec3 Rf = reflect(-V, N);
  float sh = shadow(wP, normalize(wN)*(back?-1.0:1.0));
  vec3 dif = col*(1.0-metal);
  vec3 c = dif * irr(N);
  vec3 sp = spec(F0, rough, nv);
  float horizon = clamp(1.0 + 1.2*Rf.z, 0.25, 1.0);
  c += envmap(Rf, rough) * sp * horizon;
  // key light
  vec3 H = normalize(uL+V); float nl = max(dot(N,uL),0.0), nh = max(dot(N,H),0.0);
  vec3 Lc = vec3(2.5,2.42,2.28)*mix(1.0,0.75,uBright);
  c += (dif/3.14159 + sp*ggx(nh, max(rough,0.10))*0.25) * Lc * nl * sh;
  c *= 0.80 + 0.20*sh;
  if(coat > 0.0){ float fr = 0.04 + 0.96*pow(1.0-nv,5.0); vec3 Nc = normalize(wN); if(back) Nc = -Nc; vec3 Rc = reflect(-V, Nc);
    c = c*(1.0-fr*coat) + coat*fr*envmap(Rc, 0.02) + coat*0.04*ggx(max(dot(Nc,H),0.0),0.12)*Lc*max(dot(Nc,uL),0.0)*sh*0.25; }
  c += uCol*emit*1.0;
  if(uKind == 7) c = uCol*uEmit;
  if(uSkin == 2 || alpha < 0.999){
    float fr = 0.04 + 0.96*pow(1.0-nv, 5.0);
    if(uSkin == 2){ float k = clamp(alpha + fr*0.9, 0.0, 1.0); vec3 rr = envmap(reflect(-V,normalize(wN)), 0.03)*(fr*1.25+0.02); oC = vec4(c*alpha/max(k,0.01) + rr/max(k,0.05)*0.9, k); }
    else { float rim = pow(1.0-nv, 2.6); alpha = clamp(alpha*(0.62 + 0.4*rim) + 0.55*rim*uAlpha*4.0*0.35, 0.0, 1.0); oC = vec4(c, alpha); }
    oG = vec4(0.0); return;
  }
  oC = vec4(c, 1.0);
  oG = vec4((mat3(uV)*N).xy, vd, uId);
}"""

_FLOOR_VS = """#version 330 core
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; uniform mat4 uV, uPr; uniform vec3 uC; uniform float uS; out vec3 wP;
void main(){ wP = vec3(aP.xy*uS + uC.xy, uC.z); gl_Position = uPr*uV*vec4(wP,1.0); }"""
_FLOOR_FS = """#version 330 core
in vec3 wP; layout(location=0) out vec4 oC; layout(location=1) out vec4 oG;
uniform vec3 uFC, uC, uL; uniform float uS, uBright; uniform mat4 uLVP, uV; uniform sampler2D uShadow, uMirror; uniform float uShTexel, uReflect; uniform vec2 uPx;
""" + _NOISE + """
void main(){
  float d = length(wP.xy-uC.xy)/uS; float f = 1.0 - smoothstep(0.35, 0.95, d); if(f <= 0.003) discard;
  vec4 q = uLVP*vec4(wP,1.0); vec3 c = q.xyz*0.5+0.5; float s = 0.0;
  float a = h31(vec3(gl_FragCoord.xy,2.0))*6.283; mat2 r = mat2(cos(a),-sin(a),sin(a),cos(a));
  for(int i=0;i<20;i++){ float t = (float(i)+0.5)/20.0; vec2 o = r*vec2(cos(t*31.0),sin(t*31.0))*sqrt(t)*uShTexel*9.0; s += texture(uShadow, c.xy+o).r > c.z-0.0012 ? 1.0 : 0.0; } s /= 20.0;
  if(c.x<0.0||c.x>1.0||c.y<0.0||c.y>1.0) s = 1.0;
  float lit = mix(0.16, 1.0, s);
  vec3 base = uFC * (0.9 + 0.2*vn(wP*0.004)) * (1.0 + 1.6*exp(-d*d*9.0));
  vec3 col = base*lit; float al = f*0.96;
  if(uReflect > 0.0){ vec4 m = texture(uMirror, gl_FragCoord.xy*uPx); col = mix(col, m.rgb/max(m.a,0.001), clamp(m.a,0.0,1.0)*uReflect); }
  oC = vec4(col, al); oG = vec4(0.0);
}"""

_SH_VS = """#version 330 core
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; uniform mat4 uM, uLVP; out vec3 wP, oP; out float z;
void main(){ vec4 w = uM*vec4(aP,1.0); wP = w.xyz; oP = aP; gl_Position = uLVP*w; z = gl_Position.z*0.5+0.5; }"""
_SH_FS = """#version 330 core
in vec3 wP, oP; in float z; uniform vec4 uClip; uniform float uClipOn; uniform int uSkin; uniform vec4 uWheels, uWheelR; layout(location=0) out vec4 oC;
void main(){ if(uClipOn > 0.5 && dot(uClip.xyz,wP)+uClip.w > 0.0) discard;
  if(uSkin > 0 && abs(oP.y) > uWheelR.z && (length(oP.xz-uWheels.xy) < uWheelR.x || length(oP.xz-uWheels.zw) < uWheelR.y)) discard;
  oC = vec4(z,0,0,1); }"""

_QUAD_VS = """#version 330 core
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; out vec2 uv; void main(){ uv = aP.xy*0.5+0.5; gl_Position = vec4(aP.xy,0.0,1.0); }"""
_AO_FS = """#version 330 core
in vec2 uv; layout(location=0) out vec4 oC; uniform sampler2D uG; uniform mat4 uPr; uniform float uRad, uOrtho; uniform vec2 uProjInv; uniform vec2 uProjOff;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
vec3 pos(vec2 t){ float z = texture(uG, t).z; vec2 n = t*2.0-1.0; if(uOrtho > 0.5) return vec3((n-uProjOff)*uProjInv, -z); return vec3((n+uProjOff)*uProjInv*z, -z); }
void main(){
  vec4 g = texture(uG, uv); if(g.z <= 0.0){ oC = vec4(1.0); return; }
  vec3 p = pos(uv); vec3 n = vec3(g.xy, sqrt(max(0.0, 1.0-dot(g.xy,g.xy))));
  float rs = (uOrtho > 0.5 ? uRad/uProjInv.x : uRad/(uProjInv.x*g.z))*0.5; rs = clamp(rs, 0.004, 0.12);
  float asp = uProjInv.x/uProjInv.y; float a0 = h(gl_FragCoord.xy)*6.283; float o = 0.0; 
  for(int i=0;i<18;i++){ float t = (float(i)+0.5)/18.0; float a = a0 + t*20.7; vec2 d = vec2(cos(a),sin(a)*asp)*rs*(0.08+0.92*t); vec4 gg = texture(uG, uv+d);
    if(gg.z <= 0.0) continue; vec3 v = pos(uv+d) - p; float l = length(v); float w = 1.0 - smoothstep(uRad*0.6, uRad*1.6, l);
    o += max(0.0, dot(n, v/max(l,1e-3)) - 0.06)*w; }
  oC = vec4(vec3(clamp(1.0 - o/18.0*2.3, 0.0, 1.0)), 1.0);
}"""
_POST_FS = """#version 330 core
in vec2 uv; layout(location=0) out vec4 oC; uniform sampler2D uH, uAO, uG; uniform vec2 uPx, uAPx; uniform float uAOk, uExp; uniform int uN;
vec3 tm(vec3 x){ x *= uExp; x = (x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14); return pow(clamp(x,0.0,1.0), vec3(1.0/2.2)); }
void main(){
  float ao = 0.0; for(int y=0;y<4;y++) for(int x=0;x<4;x++) ao += texture(uAO, uv + (vec2(x,y)-1.5)*uAPx).r; ao /= 16.0; ao = mix(1.0, ao, uAOk);
  vec4 s = vec4(0.0);
  for(int y=0;y<uN;y++) for(int x=0;x<uN;x++){ vec4 c = texture(uH, uv + (vec2(x,y)-0.5*float(uN-1))*uPx); float a = clamp(c.a,0.0,1.0); float g = texture(uG, uv).z;
     vec3 k = a > 0.001 ? c.rgb/a : vec3(0.0); s += vec4(tm(k*(g > 0.0 ? ao : 1.0))*a, a); }
  oC = s/float(uN*uN);
}"""
_ID_FS = """#version 330 core
in vec2 uv; layout(location=0) out vec4 oC; uniform sampler2D uG; void main(){ vec4 g = texture(uG, uv); oC = vec4(mod(g.w,256.0)/255.0, floor(g.w/256.0)/255.0, 0.0, 1.0); }"""


# ------------------------------------------------------------------ GL backend
def _q(m: Array) -> QMatrix4x4:
    return QMatrix4x4(*[float(v) for v in np.asarray(m).reshape(-1)])


class _GL:
    SH = 2048

    def __init__(self) -> None:
        from PySide6.QtOpenGL import QOpenGLVersionFunctionsFactory, QOpenGLVersionProfile
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
        fmt.setDepthBufferSize(24)
        self.ctx = QOpenGLContext()
        self.ctx.setFormat(fmt)
        if not self.ctx.create():
            raise RuntimeError("no OpenGL context")
        f = self.ctx.format()
        if (f.majorVersion(), f.minorVersion()) < (3, 3):
            raise RuntimeError("OpenGL 3.3 needed")
        self.surf = QOffscreenSurface()
        self.surf.setFormat(f)
        self.surf.create()
        if not self.ctx.makeCurrent(self.surf):
            raise RuntimeError("cannot make the OpenGL context current")
        prof = QOpenGLVersionProfile()
        prof.setVersion(3, 3)
        prof.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
        self.f = QOpenGLVersionFunctionsFactory.get(prof, self.ctx)
        if self.f is None:
            raise RuntimeError("no OpenGL 3.3 functions")
        self.progs = {k: self._prog(k, a, b) for k, a, b in (
            ("main", _VS, _FS), ("shadow", _SH_VS, _SH_FS), ("floor", _FLOOR_VS, _FLOOR_FS), ("ao", _QUAD_VS, _AO_FS),
            ("post", _QUAD_VS, _POST_FS), ("id", _QUAD_VS, _ID_FS))}
        self.locs: dict[tuple[str, str], int] = {}
        self.last: dict[tuple[str, str], Any] = {}
        self.vaos: dict[Any, tuple[Any, Any, int, int]] = {}
        self.tick = 0
        self.fbos: dict[str, Any] = {}
        self.tex: dict[Any, Any] = {}
        self.quad = self._upload("__quad", np.asarray([[-1, -1, 0, 0, 0, 1], [1, -1, 0, 0, 0, 1], [1, 1, 0, 0, 0, 1],
                                                       [-1, -1, 0, 0, 0, 1], [1, 1, 0, 0, 0, 1], [-1, 1, 0, 0, 0, 1]], np.float32))
        self.ctx.doneCurrent()

    # ------------------------------------------------ resources
    def _prog(self, name: str, vs: str, fs: str) -> Any:
        from PySide6.QtOpenGL import QOpenGLShader, QOpenGLShaderProgram
        p = QOpenGLShaderProgram()
        for t, src in ((QOpenGLShader.ShaderTypeBit.Vertex, vs), (QOpenGLShader.ShaderTypeBit.Fragment, fs)):
            if not p.addShaderFromSourceCode(t, src):
                raise RuntimeError(f"shader {name}: {p.log()}")
        if not p.link():
            raise RuntimeError(f"link {name}: {p.log()}")
        return p

    def loc(self, prog: str, name: str) -> int:
        k = (prog, name)
        v = self.locs.get(k)
        if v is None:
            v = self.locs[k] = self.progs[prog].uniformLocation(name)
        return v

    def _upload(self, key: Any, data: Array) -> tuple[Any, Any, int, int]:
        from PySide6.QtOpenGL import QOpenGLBuffer, QOpenGLVertexArrayObject
        vao = QOpenGLVertexArrayObject()
        vao.create()
        vao.bind()
        vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        vbo.create()
        vbo.bind()
        raw = np.ascontiguousarray(data, np.float32).tobytes()
        vbo.allocate(raw, len(raw))
        p = self.progs["main"] if "main" in getattr(self, "progs", {}) else None
        assert p is not None
        p.enableAttributeArray(0)
        p.enableAttributeArray(1)
        p.setAttributeBuffer(0, 0x1406, 0, 3, 24)
        p.setAttributeBuffer(1, 0x1406, 12, 3, 24)
        vao.release()
        vbo.release()
        ent = (vao, vbo, len(data), self.tick)
        self.vaos[key] = ent
        return ent

    def geom(self, node: Node) -> tuple[Any, Any, int, int]:
        e = self.vaos.get(node.key)
        if e is None:
            e = self._upload(node.key, geometry(node))
        else:
            self.vaos[node.key] = (e[0], e[1], e[2], self.tick)
        return e

    def _evict(self) -> None:
        if len(self.vaos) < 420:
            return
        old = [k for k, v in self.vaos.items() if k != "__quad" and v[3] < self.tick - 200]
        for k in old:
            vao, vbo, _, _ = self.vaos.pop(k)
            vao.destroy()
            vbo.destroy()

    def fbo(self, name: str, w: int, h: int, formats: Sequence[int], depth: bool) -> Any:
        from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat
        f = self.fbos.get(name)
        if f is not None and f.size() == QSize(w, h):
            return f
        fm = QOpenGLFramebufferObjectFormat()
        fm.setInternalTextureFormat(formats[0])
        if depth:
            fm.setAttachment(QOpenGLFramebufferObject.Attachment.Depth)
        f = QOpenGLFramebufferObject(QSize(w, h), fm)
        for x in formats[1:]:
            f.addColorAttachment(QSize(w, h), x)
        for t in f.textures():
            self.f.glBindTexture(0x0DE1, t)
            lin = 0x2601 if formats[0] in (0x881A, 0x8058) and t == f.textures()[0] else 0x2600
            for pn, v in ((0x2801, lin), (0x2800, lin), (0x2802, 0x812F), (0x2803, 0x812F)):
                self.f.glTexParameteri(0x0DE1, pn, v)
        self.fbos[name] = f
        return f

    def texture(self, key: Any, img: QImage, mip: bool = True) -> int:
        from PySide6.QtOpenGL import QOpenGLTexture
        slot, ver = key
        cur = self.tex.get(slot)
        if cur is None or cur[0] != ver:
            if cur is not None:
                cur[1].destroy()
            t = QOpenGLTexture(img, QOpenGLTexture.MipMapGeneration.GenerateMipMaps if mip else QOpenGLTexture.MipMapGeneration.DontGenerateMipMaps)
            t.setMinMagFilters(QOpenGLTexture.Filter.LinearMipMapLinear, QOpenGLTexture.Filter.Linear)
            t.setMaximumAnisotropy(8.0)
            t.setWrapMode(QOpenGLTexture.WrapMode.ClampToEdge)
            self.tex[slot] = cur = (ver, t)
        return cur[1].textureId()

    # ------------------------------------------------ uniforms
    def u(self, prog: str, name: str, v: Any) -> None:
        l_ = self.loc(prog, name)
        if l_ < 0:
            return
        if not isinstance(v, QMatrix4x4):
            t_ = v if isinstance(v, (int, float)) else tuple(v)
            if self.last.get((prog, name)) == t_:
                return
            self.last[(prog, name)] = t_
        p = self.progs[prog]
        if isinstance(v, bool) or isinstance(v, float):
            p.setUniformValue1f(l_, float(v))
        elif isinstance(v, int):
            p.setUniformValue1i(l_, v)
        elif isinstance(v, QMatrix4x4):
            p.setUniformValue(l_, v)
        else:
            t = [float(x) for x in v]
            if len(t) == 3:
                p.setUniformValue(l_, QVector3D(*t))
            elif len(t) == 2:
                p.setUniformValue(l_, t[0], t[1])
            else:
                p.setUniformValue(l_, *t)

    def bindtex(self, unit: int, tid: int) -> None:
        self.f.glActiveTexture(0x84C0 + unit)
        self.f.glBindTexture(0x0DE1, tid)

    def draw(self, e: tuple[Any, Any, int, int]) -> None:
        e[0].bind()
        self.f.glDrawArrays(0x0004, 0, e[2])
        e[0].release()

    # ------------------------------------------------ frame
    def render(self, nodes: list[Node], cam: Camera, w: int, h: int, look: Look, want_ids: bool) -> tuple[QImage, QImage | None]:
        if not self.ctx.makeCurrent(self.surf):
            raise RuntimeError("OpenGL context lost")
        f = self.f
        self.tick += 1
        n = 2 if look.ssaa >= 1.5 else 1
        while n > 1 and w * h * n * n > 12_000_000:
            n -= 1
        W, H = w * n, h * n
        V, P = cam.view(), cam.proj(w, h)
        eye = np.asarray(cam.target, float) + cam.back * cam.dist
        light = np.asarray(look.light, float)
        light = light / np.linalg.norm(light)
        opaque = [q for q in nodes if q.mat.alpha >= 0.999 and q.skin != "glass"]
        ghosts = [q for q in nodes if q.mat.alpha < 0.999 and q.skin != "glass"]
        glass = [q for q in nodes if q.skin == "glass"]
        ids: dict[str, int] = {}
        for q in nodes:
            if q.pid and q.pick:
                ids.setdefault(q.pid, len(ids) + 1)
        self.ids = {v: k for k, v in ids.items()}

        # ---- shadow map
        rad = cam.radius * 1.15
        lf = M.frame((0, 0, 0), light, (1, 0, 0))[:3, :3].T
        LV = np.eye(4)
        LV[:3, :3] = lf
        LV[:3, 3] = -lf @ np.asarray(cam.target, float)
        LP = np.diag([1 / rad, 1 / rad, -1 / (rad * 2.2), 1.0])
        LVP = _q(LP @ LV)
        clipv = look.clip or (0.0, 0.0, 1.0, 0.0)
        sf = self.fbo("shadow", self.SH, self.SH, [0x822E], True)
        sf.bind()
        f.glViewport(0, 0, self.SH, self.SH)
        f.glClearColor(1.0, 1.0, 1.0, 1.0)
        f.glClear(0x4100)
        f.glEnable(0x0B71)
        f.glDepthMask(True)
        f.glDepthFunc(0x0203)
        f.glDisable(0x0BE2)
        f.glDisable(0x0B44)
        self.progs["shadow"].bind()
        self.u("shadow", "uLVP", LVP)
        self.u("shadow", "uClip", clipv)
        self._car("shadow", look)
        for q in opaque:
            if q.shadow:
                self.u("shadow", "uM", _q(q.m))
                pl = q.plane or look.clip
                self.u("shadow", "uClipOn", 1.0 if pl and q.clip else 0.0)
                if pl:
                    self.u("shadow", "uClip", pl)
                self.u("shadow", "uSkin", 1 if q.skin else 0)
                self.draw(self.geom(q))
        sf.release()

        # ---- planar mirror for the floor
        g_prog = self.progs["main"]
        mirror_tex = 0
        refl = look.reflect if look.floor is not None else 0.0

        def common(flip: float) -> None:
            g_prog.bind()
            for k, v in (("uV", _q(V)), ("uPr", _q(P)), ("uEye", eye), ("uBack", cam.back), ("uOrtho", 0.0 if cam.fov else 1.0),
                         ("uL", light), ("uBright", float(look.bright)), ("uAccent", look.accent), ("uClip", clipv), ("uCap", look.cap),
                         ("uHatch", float(look.hatch * n)), ("uLVP", LVP), ("uShadow", 0), ("uAtlas", 1), ("uAtlas2", 2), ("uText", 3),
                         ("uShOn", 1.0), ("uShTexel", 1.0 / self.SH), ("uShBias", rad * 0.0016), ("uFlipZ", flip),
                         ("uFloorZ", float(look.floor or 0.0))):
                self.u("main", k, v)
            self.bindtex(0, sf.texture())
            self._car("main", look)

        def paint(q: Node) -> None:
            mt = q.mat
            nm = np.eye(4)
            nm[:3, :3] = np.linalg.inv(q.m[:3, :3]).T
            self.u("main", "uM", _q(q.m))
            g_prog.setUniformValue(self.loc("main", "uNM"), _m3(nm))
            self.u("main", "uCol", mt.color)
            self.u("main", "uMetal", float(mt.metal))
            self.u("main", "uRough", float(mt.rough))
            self.u("main", "uCoat", float(mt.coat))
            self.u("main", "uAlpha", float(mt.alpha))
            self.u("main", "uEmit", float(mt.emit))
            self.u("main", "uKind", int(mt.kind))
            pl = q.plane or look.clip
            self.u("main", "uClipOn", 1.0 if pl and q.clip else 0.0)
            if pl:
                self.u("main", "uClip", pl)
            self.u("main", "uCap", q.cap or look.cap)
            self.u("main", "uCapOwn", 1.0 if q.cap else 0.0)
            self.u("main", "uId", float(ids.get(q.pid, 0) if q.pick else 0))
            self.u("main", "uHi", 1.0 if look.highlight and q.pid == look.highlight else 0.0)
            self.u("main", "uSkin", {"": 0, "body": 1, "glass": 2, "ghost": 3}.get(q.skin, 0))
            self.draw(self.geom(q))

        if refl > 0.0:
            mf = self.fbo("mirror", w, h, [0x881A, 0x8814], True)
            mf.bind()
            self._both()
            f.glViewport(0, 0, w, h)
            f.glClearColor(0.0, 0.0, 0.0, 0.0)
            f.glClear(0x4100)
            common(1.0)
            for q in opaque:
                paint(q)
            f.glEnable(0x0BE2)
            f.glBlendFuncSeparate(0x0302, 0x0303, 1, 0x0303)
            f.glColorMaski(1, False, False, False, False)
            for q in glass:
                paint(q)
            f.glColorMaski(1, True, True, True, True)
            f.glDisable(0x0BE2)
            mf.release()
            mirror_tex = mf.texture()

        # ---- main pass
        hf = self.fbo("hdr", W, H, [0x881A, 0x8814], True)
        hf.bind()
        self._both()
        f.glViewport(0, 0, W, H)
        f.glClearColor(0.0, 0.0, 0.0, 0.0)
        f.glClear(0x4100)
        common(0.0)
        for q in opaque:
            paint(q)
        f.glEnable(0x0BE2)
        f.glBlendFuncSeparate(0x0302, 0x0303, 1, 0x0303)
        f.glColorMaski(1, False, False, False, False)
        if look.floor is not None and cam.back[2] > 0.0:
            fl = self.progs["floor"]
            fl.bind()
            f.glDepthMask(False)
            for k, v in (("uV", _q(V)), ("uPr", _q(P)), ("uC", (float(cam.target[0]), float(cam.target[1]), float(look.floor))),
                         ("uS", float(cam.radius * 3.4)), ("uFC", look.floor_color), ("uL", light), ("uBright", float(look.bright)),
                         ("uLVP", LVP), ("uShadow", 0), ("uMirror", 1), ("uShTexel", 1.0 / self.SH), ("uReflect", float(refl)),
                         ("uPx", (1.0 / W, 1.0 / H))):
                self.u("floor", k, v)
            self.bindtex(0, sf.texture())
            self.bindtex(1, mirror_tex)
            self.draw(self.quad)
            f.glDepthMask(True)
            common(0.0)
        for q in glass:
            f.glDepthMask(False)
            paint(q)
            f.glDepthMask(True)
        if ghosts:
            # nearest surface only: depth first, then colour, so that the see-through shell stays clean
            f.glColorMask(False, False, False, False)
            for q in ghosts:
                paint(q)
            f.glColorMask(True, True, True, True)
            f.glColorMaski(1, False, False, False, False)
            f.glDepthFunc(0x0203)
            for q in ghosts:
                paint(q)
        f.glColorMaski(1, True, True, True, True)
        f.glDisable(0x0BE2)
        f.glDisable(0x0B71)
        hf.release()
        tex = hf.textures()

        # ---- ambient occlusion
        ao_tex = 0
        af = self.fbo("ao", w, h, [0x8058], False)
        if look.ao > 0:
            af.bind()
            f.glViewport(0, 0, w, h)
            a = self.progs["ao"]
            a.bind()
            self.bindtex(0, tex[1])
            self.u("ao", "uG", 0)
            self.u("ao", "uRad", float(cam.radius * 0.07))
            self.u("ao", "uOrtho", 0.0 if cam.fov else 1.0)
            self.u("ao", "uProjInv", (1.0 / P[0, 0], 1.0 / P[1, 1]))
            self.u("ao", "uProjOff", (P[0, 2], P[1, 2]) if cam.fov else (P[0, 3], P[1, 3]))
            self.draw(self.quad)
            af.release()
        ao_tex = af.texture()

        # ---- tone mapping and downsampling
        of = self.fbo("out", w, h, [0x8058], False)
        of.bind()
        f.glViewport(0, 0, w, h)
        self.progs["post"].bind()
        self.bindtex(0, tex[0])
        self.bindtex(1, ao_tex)
        self.bindtex(2, tex[1])
        for k, v in (("uH", 0), ("uAO", 1), ("uG", 2), ("uPx", (1.0 / W, 1.0 / H)), ("uAPx", (1.0 / w, 1.0 / h)),
                     ("uAOk", float(look.ao)), ("uExp", float(look.exposure)), ("uN", n)):
            self.u("post", k, v)
        self.draw(self.quad)
        img = of.toImage(True)
        of.release()
        idimg = None
        if want_ids:
            iw, ih = max(1, w // 2), max(1, h // 2)
            jf = self.fbo("ids", iw, ih, [0x8058], False)
            jf.bind()
            f.glViewport(0, 0, iw, ih)
            self.progs["id"].bind()
            self.bindtex(0, tex[1])
            self.u("id", "uG", 0)
            self.draw(self.quad)
            idimg = jf.toImage(True)
            jf.release()
        self._evict()
        self.ctx.doneCurrent()
        return img, idimg

    def _both(self) -> None:
        self.f.glDrawBuffers(2, (0x8CE0, 0x8CE1))

    def _car(self, prog: str, look: Look) -> None:
        c = look.car
        if c is None:
            self.u(prog, "uWheelR", (0.0, 0.0, 1e9, 0.0))
            return
        self.u(prog, "uWheels", c.wheels)
        self.u(prog, "uWheelR", c.wheel_r)
        if prog != "main":
            return
        self.u(prog, "uCar", c.car)
        self.u(prog, "uAtl", c.atl)
        self.u(prog, "uTyreR", float(c.tyre_r))
        self.u(prog, "uRimR", float(c.rim_r))
        if c.atlas is not None:
            self.bindtex(1, self.texture(("atlas", c.version), c.atlas))
            self.bindtex(2, self.texture(("atlas2", c.version), c.atlas2))
        if c.text is not None:
            self.bindtex(3, self.texture(("text", c.text_version), c.text))


def _m3(nm: Array) -> Any:
    return _q(nm).toGenericMatrix3x3() if hasattr(QMatrix4x4, "toGenericMatrix3x3") else _q(np.linalg.inv(nm[:4, :4]).T).normalMatrix()


# ------------------------------------------------------------------ geometry cache
_geo: dict[Any, Array] = {}


def geometry(node: Node) -> Array:
    g = _geo.get(node.key)
    if g is None:
        g = node.mesh() if callable(node.mesh) else node.mesh
        if len(_geo) > 600:
            for k in list(_geo)[:200]:
                _geo.pop(k)
        _geo[node.key] = g
    return g


# ------------------------------------------------------------------ software backend
def _soft(nodes: list[Node], cam: Camera, w: int, h: int, look: Look) -> tuple[QImage, QImage, dict[int, str]]:
    """Point-sampled z-buffer: every triangle is covered with samples in proportion to its size on screen."""
    k = max(1, int(math.ceil(max(w, h) / 700)))
    ws, hs = max(8, w // k), max(8, h // k)
    VP = cam.proj(w, h) @ cam.view()
    light = np.asarray(look.light, float)
    light = light / np.linalg.norm(light)
    H = light + cam.back
    H = H / np.linalg.norm(H)
    depth = np.full(ws * hs, np.inf)
    rgbm = np.zeros((ws * hs, 4))
    idb = np.zeros(ws * hs, np.int32)
    ids: dict[str, int] = {}
    order = [q for q in nodes if q.mat.alpha >= 0.999 and q.skin != "glass"] + [q for q in nodes if q.mat.alpha < 0.999]
    for q in order:
        g = geometry(q)
        if not len(g):
            continue
        p = g[:, :3] @ q.m[:3, :3].T + q.m[:3, 3]
        nn = g[:, 3:] @ np.linalg.inv(q.m[:3, :3])
        c = np.column_stack([p, np.ones(len(p))]) @ VP.T
        ww = np.where(np.abs(c[:, 3]) < 1e-9, 1e-9, c[:, 3])
        sx, sy = (c[:, 0] / ww + 1) / 2 * ws, (1 - c[:, 1] / ww) / 2 * hs
        t = np.stack([sx, sy, c[:, 2] / ww], 1).reshape(-1, 3, 3)
        area = (t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 1, 1] - t[:, 0, 1]) * (t[:, 2, 0] - t[:, 0, 0])
        plane = q.plane or look.clip
        cut = plane is not None and q.clip
        vis = (t[:, :, 0].max(1) > 0) & (t[:, :, 0].min(1) < ws) & (t[:, :, 1].max(1) > 0) & (t[:, :, 1].min(1) < hs) & (np.abs(area) < 4 * ws * hs)
        if not cut and not q.skin:
            vis &= area < 0
        if not vis.any():
            continue
        t, area = t[vis], np.abs(area[vis])
        P3, N3 = p.reshape(-1, 3, 3)[vis], nn.reshape(-1, 3, 3)[vis]
        # samples per triangle: bounding edge lengths decide so that thin triangles are covered too
        ed = np.maximum(np.abs(t[:, 1] - t[:, 0])[:, :2].max(1), np.maximum(np.abs(t[:, 2] - t[:, 0])[:, :2].max(1), np.abs(t[:, 2] - t[:, 1])[:, :2].max(1)))
        m = np.clip(np.ceil(np.maximum(area * 1.6, ed * 1.2)), 1, 60000).astype(int)
        tot = int(m.sum())
        if tot > 900_000:
            m = np.maximum(1, (m * (900_000 / tot))).astype(int)
            tot = int(m.sum())
        ti = np.repeat(np.arange(len(m)), m)
        j = np.arange(tot) - np.repeat(np.cumsum(m) - m, m)
        a = (0.5 + j * 0.7548776662466927) % 1.0
        b = (0.5 + j * 0.5698402909980532) % 1.0
        f = a + b > 1
        a, b = np.where(f, 1 - a, a), np.where(f, 1 - b, b)
        cc = 1 - a - b
        s = t[ti, 0] * cc[:, None] + t[ti, 1] * a[:, None] + t[ti, 2] * b[:, None]
        ix, iy = s[:, 0].astype(int), s[:, 1].astype(int)
        ok = (ix >= 0) & (ix < ws) & (iy >= 0) & (iy < hs) & (s[:, 2] > -1) & (s[:, 2] < 1)
        wp = P3[ti, 0] * cc[:, None] + P3[ti, 1] * a[:, None] + P3[ti, 2] * b[:, None]
        if cut:
            ok &= wp @ np.asarray(plane[:3]) + plane[3] <= 0
        if q.skin in ("body", "glass") and look.car is not None:
            ok &= look.car.keep(wp, q.skin)
        if not ok.any():
            continue
        pi = (iy[ok] * ws + ix[ok])
        z, ti, a, b, cc = s[ok, 2], ti[ok], a[ok], b[ok], cc[ok]
        o = np.argsort(z, kind="stable")
        pi, z, ti, a, b, cc = pi[o], z[o], ti[o], a[o], b[o], cc[o]
        up, first = np.unique(pi, return_index=True)
        z, ti, a, b, cc = z[first], ti[first], a[first], b[first], cc[first]
        win = z < depth[up]
        up, z, ti, a, b, cc = up[win], z[win], ti[win], a[win], b[win], cc[win]
        n = N3[ti, 0] * cc[:, None] + N3[ti, 1] * a[:, None] + N3[ti, 2] * b[:, None]
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        nv = n @ cam.back
        backf = nv < -0.02
        n = np.where(backf[:, None], -n, n)
        nl = np.clip(n @ light, 0, 1)
        nh = np.clip(n @ H, 0, 1)
        mt = q.mat
        base = np.asarray(mt.color)
        e = 8 + 120 * (1 - mt.rough) ** 2
        rim = np.clip(1 - np.abs(nv), 0, 1) ** 3
        amb = 0.30 + 0.25 * n[:, 2]
        col = base * (amb + 0.9 * nl)[:, None] * (1.0 if mt.metal < 0.5 else 0.85) + \
            (base if mt.metal > 0.5 else np.asarray([0.5] * 3)) * ((1 - mt.rough) * 1.3 * nh ** e + 0.35 * rim * (1 - mt.rough))[:, None]
        if mt.kind == 7:
            col = np.broadcast_to(base * max(mt.emit, 1.0), col.shape).copy()
        if cut:
            hy, hx = np.divmod(up, ws)
            hat = ((hx + hy) % 4 < 1)[:, None]
            cap = np.asarray(q.cap) if q.cap else (np.asarray(look.cap) * 0.6 + base * 0.2) * np.where(hat, 0.6, 1.0)
            col = np.where(backf[:, None], cap, col)
        if look.highlight and q.pid == look.highlight:
            col = col * 0.6 + np.asarray(look.accent) * 0.4
        al = mt.alpha if q.skin != "glass" else 0.7
        if al < 0.999:
            al_ = np.clip(al * (0.6 + 1.8 * rim), 0, 1)[:, None]
            rgbm[up, :3] = rgbm[up, :3] * (1 - al_) + col * al_
            rgbm[up, 3] = 1 - (1 - rgbm[up, 3]) * (1 - al_[:, 0])
        else:
            depth[up] = z
            rgbm[up, :3] = col
            rgbm[up, 3] = 1.0
            idb[up] = ids.setdefault(q.pid, len(ids) + 1) if q.pid and q.pick else 0
    x = np.clip(rgbm[:, :3] * look.exposure, 0, None)
    x = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1) ** (1 / 2.2)
    out = np.empty((hs, ws, 4), np.uint8)
    out[..., :3] = (x * rgbm[:, 3:] * 255).reshape(hs, ws, 3)
    out[..., 3] = (rgbm[:, 3] * 255).reshape(hs, ws)
    img = QImage(out.tobytes(), ws, hs, ws * 4, QImage.Format.Format_RGBA8888_Premultiplied).copy()
    io = np.zeros((hs, ws, 4), np.uint8)
    io[..., 0] = (idb % 256).reshape(hs, ws)
    io[..., 1] = (idb // 256).reshape(hs, ws)
    io[..., 3] = 255
    im = QImage(io.tobytes(), ws, hs, ws * 4, QImage.Format.Format_RGBA8888).copy()
    return img, im, {v: k_ for k_, v in ids.items()}


# ------------------------------------------------------------------ public API
_gl: _GL | None = None
_gl_failed = False
error = ""


def backend() -> str:
    """'opengl' or 'software'; creates the context on first use."""
    global _gl, _gl_failed, error
    if _gl is None and not _gl_failed:
        if os.environ.get("TORQUEZ_SOFTWARE"):
            _gl_failed, error = True, "TORQUEZ_SOFTWARE is set"
        else:
            try:
                _gl = _GL()
            except Exception as ex:  # noqa: BLE001 - any driver problem means the software path
                _gl_failed, error = True, str(ex)
    return "opengl" if _gl is not None else "software"


@dataclass
class Frame:
    image: QImage
    ids: QImage | None = None
    names: dict[int, str] = field(default_factory=dict)
    w: int = 1
    h: int = 1

    def pick(self, x: float, y: float) -> str | None:
        """Part under a pixel of the rendered frame."""
        if self.ids is None:
            return None
        ix, iy = int(x * self.ids.width() / self.w), int(y * self.ids.height() / self.h)
        if not (0 <= ix < self.ids.width() and 0 <= iy < self.ids.height()):
            return None
        c = self.ids.pixelColor(ix, iy)
        return self.names.get(c.red() + 256 * c.green())


def render(nodes: list[Node], cam: Camera, w: int, h: int, look: Look, want_ids: bool = True) -> Frame:
    global _gl, _gl_failed, error
    w, h = max(8, int(w)), max(8, int(h))
    if backend() == "opengl":
        try:
            img, ids = _gl.render(nodes, cam, w, h, look, want_ids)      # type: ignore[union-attr]
            return Frame(img, ids, dict(_gl.ids), w, h)                  # type: ignore[union-attr]
        except Exception as ex:  # noqa: BLE001
            _gl, _gl_failed, error = None, True, str(ex)
    img, ids, names = _soft(nodes, cam, w, h, look)
    return Frame(img, ids, names, w, h)
