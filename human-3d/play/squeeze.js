// The full road's pictures at a quarter of the memory: the graphics chip packs each one itself, right after it came (blocks of 4 x 4 points, BC7 mode 6: two colours of 7 bits and a shared one, 16 steps between them).
// The files stay as they are. A chip that does not know the format keeps the plain picture.
import * as THREE from 'three';
const VS = '#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(p,0.,1.);}', FS = `#version 300 es
precision highp float;precision highp int;precision highp sampler2D;uniform sampler2D t;uniform ivec4 u;/* wide, high, level, 1: srgb, 2: other size */out uvec4 o;
vec4 px(ivec2 p){p=min(p,u.xy-1);vec4 c=u.w>1?textureLod(t,(vec2(p)+.5)/vec2(u.xy),float(u.z)):texelFetch(t,p,u.z);if((u.w&1)>0)c.rgb=mix(c.rgb*12.92,1.055*pow(max(c.rgb,vec3(1e-6)),vec3(1./2.4))-.055,step(.0031308,c.rgb));return c*255.;}
void end_(inout vec4 e,bool solid,out uvec4 q,out uint b){e=clamp(e,0.,255.);vec4 q0=clamp(floor(e*.5+.5),0.,127.),q1=clamp(floor((e-1.)*.5+.5),0.,127.),d0=q0*2.-e,d1=q1*2.+1.-e;bool one=solid||dot(d1,d1)<dot(d0,d0);b=one?1u:0u;q=uvec4(one?q1:q0);e=vec4(q)*2.+float(b);}
void main(){ivec2 b=ivec2(gl_FragCoord.xy)*4;vec4 c[16],m=vec4(0.),lo=vec4(255.),hi=vec4(0.);for(int i=0;i<16;i++){c[i]=px(b+ivec2(i&3,i>>2));m+=c[i];lo=min(lo,c[i]);hi=max(hi,c[i]);}m/=16.;
bool solid=lo.a>254.5;mat4 K=mat4(0.);for(int i=0;i<16;i++){vec4 d=c[i]-m;K+=outerProduct(d,d);}vec4 a=hi-lo+1e-3;{vec4 l=vec4(0.);float best=-1.;for(int k=0;k<4;k++)if(K[k][k]>best){best=K[k][k];l=K[k];}if(best>.01)a=l;}for(int k=0;k<6;k++){a=K*a;a/=max(1e-6,max(max(abs(a.x),abs(a.y)),max(abs(a.z),abs(a.w))));}float n=length(a);a=n>1e-5?a/n:vec4(.5);
float s0=1e9,s1=-1e9;for(int i=0;i<16;i++){float s=dot(c[i]-m,a);s0=min(s0,s);s1=max(s1,s);}vec4 e0=m+a*s0,e1=m+a*s1;uvec4 q0,q1;uint p0,p1;uint ix[16];
for(int r=0;r<3;r++){end_(e0,solid,q0,p0);end_(e1,solid,q1,p1);vec4 d=e1-e0;float dd=dot(d,d),A=0.,B=0.,C=0.;vec4 X=vec4(0.),Y=vec4(0.);for(int i=0;i<16;i++){float w=dd>0.?clamp(floor(dot(c[i]-e0,d)/dd*15.+.5),0.,15.):0.;ix[i]=uint(w);w/=15.;A+=(1.-w)*(1.-w);B+=w*(1.-w);C+=w*w;X+=c[i]*(1.-w);Y+=c[i]*w;}float D=A*C-B*B;if(r==2||D<1e-4)break;e0=(X*C-Y*B)/D;e1=(Y*A-X*B)/D;}
if(ix[0]>7u){uvec4 q=q0;q0=q1;q1=q;uint p=p0;p0=p1;p1=p;for(int i=0;i<16;i++)ix[i]=15u-ix[i];}
o=uvec4(64u|q0.r<<7|q1.r<<14|q0.g<<21|q1.g<<28,q1.g>>4|q0.b<<3|q1.b<<10|q0.a<<17|q1.a<<24|p0<<31,p1|ix[0]<<1,0u);for(int i=1;i<8;i++)o.z|=ix[i]<<uint(i*4);for(int i=8;i<16;i++)o.w|=ix[i]<<uint(i*4-32);}`;
let S = null; export const packed = { pictures: 0, before: 0, after: 0 };
function ready(R) {
  if (S) return S; const gl = R.getContext(), S_ = S = { R, gl, on: !!gl.getExtension('EXT_texture_compression_bptc') }; if (!S.on) return S;
  const p = gl.createProgram(); for (const [k, s] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) { const o = gl.createShader(k); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(p, o); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { console.warn('squeeze', gl.getProgramInfoLog(p)); S.on = false; return S; }
  Object.assign(S, { p, u: gl.getUniformLocation(p, 'u'), fb: gl.createFramebuffer(), va: gl.createVertexArray() });
  // three.js hands the packed levels on; the bytes come straight out of a buffer on the chip and never pass through the computer's memory
  const was = gl.compressedTexSubImage2D; gl.compressedTexSubImage2D = function (T, l, x, y, w, h, f, d) { if (!d?.pbo) return was.apply(gl, arguments); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, d.pbo); was.call(gl, T, l, x, y, w, h, f, d.size, d.at); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null); }; return S_;
}
// t is on the chip already, with all its smaller copies. users: every texture that shares its picture and its settings
export function squeeze(R, t, users) {
  const s = ready(R), { gl } = s, i = t.source.data, raw = R.properties.get(t).__webglTexture; if (!s.on || !raw || !i || t.type !== THREE.UnsignedByteType || t.format !== THREE.RGBAFormat || t.isCompressedTexture || !t.generateMipmaps || i.width * i.height < 16384 || Math.min(i.width, i.height) < 32) return false;
  const near = v => Math.max(4, Math.round(v / 4) * 4), W = near(i.width), H = near(i.height), odd = W !== i.width || H !== i.height, L = [], bw = W / 4, bh = H / 4; let size = 0; for (let w = W, h = H, l = 0; ; l++) { const n = Math.ceil(w / 4) * Math.ceil(h / 4) * 16; L.push({ width: w, height: h, l, at: size, size: n }); size += n; if (w === 1 && h === 1) break; w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); }
  gl.bindVertexArray(s.va); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.STENCIL_TEST); gl.colorMask(true, true, true, true); gl.activeTexture(gl.TEXTURE0); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
  if (!s.to || s.w < bw || s.h < bh) { if (s.to) gl.deleteTexture(s.to); s.to = gl.createTexture(); s.w = Math.max(bw, s.w ?? 0); s.h = Math.max(bh, s.h ?? 0); gl.bindTexture(gl.TEXTURE_2D, s.to); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32UI, s.w, s.h); }
  gl.bindFramebuffer(gl.FRAMEBUFFER, s.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, s.to, 0); gl.useProgram(s.p); gl.bindSampler(0, null); gl.bindTexture(gl.TEXTURE_2D, raw);
  const pbo = gl.createBuffer(); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, pbo); gl.bufferData(gl.PIXEL_PACK_BUFFER, size, gl.STREAM_COPY); gl.pixelStorei(gl.PACK_ALIGNMENT, 4);
  for (const q of L) { const w = Math.ceil(q.width / 4), h = Math.ceil(q.height / 4); gl.viewport(0, 0, w, h); gl.uniform4i(s.u, q.width, q.height, q.l, (t.colorSpace === THREE.SRGBColorSpace ? 1 : 0) + (odd ? 2 : 0)); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.readPixels(0, 0, w, h, gl.RGBA_INTEGER, gl.UNSIGNED_INT, q.at); }
  gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindVertexArray(null); R.resetState();
  const maps = L.map(q => ({ width: q.width, height: q.height, data: { pbo, at: q.at, size: q.size } })); for (const o of users) { o.dispose(); o.isCompressedTexture = true; o.format = THREE.RGBA_BPTC_Format; o.generateMipmaps = false; o.mipmaps = maps; }
  t.source.dataReady = true; t.source.needsUpdate = true; const f = t.onUpdate; t.onUpdate = null; R.initTexture(t); t.onUpdate = f; t.source.dataReady = false; for (const m of maps) m.data = null; gl.deleteBuffer(pbo); packed.pictures++; packed.before += i.width * i.height * 5.33; packed.after += size; return true;
}
export function rest() { if (S?.to) { S.gl.deleteTexture(S.to); S.to = null; S.w = S.h = 0; } }
// A few phones cannot draw into pictures with 16 bits per colour: people would stand there black. They get 8 bits instead, the brightest bit of the sky a little flatter
export function eight(gl) {
  const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, 4, 4, 0, gl.RGBA, gl.HALF_FLOAT, null); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindTexture(gl.TEXTURE_2D, null); gl.deleteFramebuffer(f); gl.deleteTexture(t); if (ok) return false; const a = gl.texImage2D, b = gl.renderbufferStorage, c = gl.renderbufferStorageMultisample, of = v => v === gl.RGBA16F ? gl.RGBA8 : v;
  gl.texImage2D = function (...p) { if (p[2] === gl.RGBA16F && p.length === 9 && p[8] === null) { p[2] = gl.RGBA8; p[7] = gl.UNSIGNED_BYTE; } return a.apply(gl, p); }; gl.renderbufferStorage = (T, v, w, h) => b.call(gl, T, of(v), w, h); gl.renderbufferStorageMultisample = (T, n, v, w, h) => c.call(gl, T, n, of(v), w, h); return true;
}
