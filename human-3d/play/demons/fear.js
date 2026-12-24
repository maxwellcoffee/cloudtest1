// Fear: too many wide wet eyes, some of them on stalks, a frill that flies open, nerves that hang and shake.
// Healed: the extra eyes close and sleep, the stalks draw in, the frill folds, the skin warms, and two eyes rest on you.
const { sin, cos, min, max, abs, exp, PI } = Math, sat = x => min(1, max(0, x)), ss = (a, b, x) => { x = sat((x - a) / (b - a)); return x * x * (3 - 2 * x); }, clamp = (x, a, b) => min(b, max(a, x));
const n1 = (t, s) => sin(t + s * 7.1) * .5 + sin(t * 2.17 + s * 3.7) * .3 + sin(t * 4.31 + s * 1.9) * .2;

export default { id: 'fear', colour: [.62, .80, .86], create(THREE, gltf) {
  const object = new THREE.Group(), body = new THREE.Group(), own = []; object.name = 'fear'; object.add(body);
  const get = n => { const m = gltf.scene.getObjectByName(n).clone(); m.material = m.material.clone(); own.push(m.material); m.frustumCulled = false; if (m.morphTargetInfluences) m.morphTargetInfluences = m.morphTargetInfluences.map(() => 0); return m; };
  const skin = get('fear'), info = gltf.scene.getObjectByName('fear').userData.eyes, NE = info.length, G = skin.scale.x, D = skin.morphTargetDictionary, M = skin.morphTargetInfluences;
  const teeth = get('teeth'), frill = get('frill'), ball = gltf.scene.getObjectByName('eye'); body.add(skin, teeth, frill);
  const U = { uT: { value: 0 }, uHeal: { value: 0 }, uHit: { value: 0 }, uShake: { value: 0 }, uBl: { value: new Float32Array(NE) }, uOff: { value: Array.from({ length: NE }, () => new THREE.Vector3()) }, uPup: { value: 1 }, uRad: { value: info.map(e => e.r / G) } };

  // light that goes through thin living skin; sampledDiffuseColor.a says how thin
  const flesh = amount => ['lights_fragment_end', `#include <lights_fragment_end>
    { float th=sampledDiffuseColor.a;vec3 tint=mix(vec3(.62,.80,.95),vec3(1.,.62,.42),uHeal);
    #if NUM_DIR_LIGHTS > 0
      vec3 sL=directionalLights[0].direction;float nl=dot(normal,sL);
      reflectedLight.directDiffuse+=directLight.color*diffuseColor.rgb*vec3(1.,.42,.30)*max(0.,(nl+.45)/1.45-max(nl,0.))*.30;
      reflectedLight.directDiffuse+=directionalLights[0].color*diffuseColor.rgb*vec3(1.,.40,.26)*th*(max(0.,-nl)*.8+.2)*${amount.toFixed(2)};
    #endif
      float fr=pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.);reflectedLight.indirectDiffuse+=diffuseColor.rgb*tint*(fr*.35+th*.10)*ambientOcclusionSkin; }`];
  const wire = (mat, amount, vert) => { mat.onBeforeCompile = s => { Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nuniform float uT,uHeal,uHit,uShake;${vert ? `attribute vec4 _eye;varying float vLid;uniform float uRad[${NE}];uniform float uBl[${NE}];uniform vec3 uOff[${NE}];float eBl;` : ''}`);
      if (vert) s.vertexShader = s.vertexShader.replace('#include <beginnormal_vertex>', 'int eId=max(0,int(_eye.x+.5)-1);eBl=_eye.x<.5?0.:uBl[eId];vLid=_eye.w/255.*(_eye.x>2.5?max(eBl*.6,uHeal):max(eBl*.6,uHeal*.6));\n#include <beginnormal_vertex>')
        .replace('#include <morphnormal_vertex>', `#include <morphnormal_vertex>\n#ifdef USE_MORPHTARGETS\nif(eBl>0.)objectNormal+=getMorph(gl_VertexID,${D.blink},1).xyz*eBl;\n#endif`)
        .replace('#include <morphtarget_vertex>', `#include <morphtarget_vertex>\n#ifdef USE_MORPHTARGETS\nif(eBl>0.)transformed+=getMorph(gl_VertexID,${D.blink},0).xyz*eBl+normalize(objectNormal)*(_eye.w/255.*uRad[eId]*.10*eBl*(1.-eBl));\n#endif
          if(_eye.y>.5){float w=_eye.y/255.;transformed+=uOff[eId]*w*w*(1.6-.6*w);}
          {float d=max(0.,${(-.165 / G).toFixed(4)}-position.y);float a=d*d*mix(.42,.34,uHeal);transformed.x+=a*(sin(uT*1.3+position.y*7.+position.z*9.)*.8+uShake*sin(uT*47.+position.z*40.)*.5);transformed.z+=a*cos(uT*1.1+position.y*6.+position.x*11.)*.8;}`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uT,uHeal,uHit;${vert ? 'varying float vLid;' : ''}`)
        .replace('#include <normal_fragment_maps>', vert ? THREE.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale*(1.-.9*vLid);') : '#include <normal_fragment_maps>')
        .replace('#include <map_fragment>', '#include <map_fragment>\nfloat ambientOcclusionSkin=1.;{float l=dot(diffuseColor.rgb,vec3(.33));vec3 warm=mix(vec3(l),diffuseColor.rgb,.72)*vec3(1.12,.93,.76)+vec3(.035,.012,.0);diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.93,1.,1.04),warm,uHeal);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.75,.30,.25)*(l+.3),uHit*.35);}' + (vert ? `
          {float l=dot(diffuseColor.rgb,vec3(.33));vec3 lid=mix(vec3(.60,.43,.37),vec3(.70,.49,.36),uHeal)*(.80+.35*clamp(l/.5,0.,1.));diffuseColor.rgb=mix(diffuseColor.rgb,lid,vLid*.88);}` : ''))
        .replace(`#include <${flesh(amount)[0]}>`, flesh(amount)[1])
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.46,.22)*sampledDiffuseColor.a*uHeal*(.07+.02*sin(uT*1.5));');
    }; mat.customProgramCacheKey = () => 'fear' + amount + !!vert; };
  wire(skin.material, .22, true); wire(frill.material, .55, false); frill.material.side = THREE.DoubleSide;

  // ---- eyes, all one draw
  // The lids that meet are drawn on the ball itself, in the frame of its socket: a clean curve, and no skin that has to stretch. aQ: that frame, aL: how high and low the opening reaches, half its width, how shut it is
  const em = ball.material.clone(), eg = ball.geometry.clone(), aQ = new THREE.InstancedBufferAttribute(new Float32Array(NE * 4), 4), aL = new THREE.InstancedBufferAttribute(new Float32Array(NE * 4), 4); own.push(em, eg); aQ.setUsage(THREE.DynamicDrawUsage); aL.setUsage(THREE.DynamicDrawUsage); eg.setAttribute('aQ', aQ); eg.setAttribute('aL', aL);
  const eyes = new THREE.InstancedMesh(eg, em, NE), BS = ball.scale.x; eyes.frustumCulled = false; eyes.instanceMatrix.setUsage(THREE.DynamicDrawUsage); body.add(eyes);
  em.onBeforeCompile = s => { Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aQ,aL;varying vec3 vL;varying vec4 vS;').replace('#include <begin_vertex>', `#include <begin_vertex>
      {vec3 p=normalize(instanceMatrix[0].xyz)*position.x+normalize(instanceMatrix[1].xyz)*position.y+normalize(instanceMatrix[2].xyz)*position.z;vL=p+2.*cross(-aQ.xyz,cross(-aQ.xyz,p)+aQ.w*p);vS=aL;}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uHeal,uPup;varying vec3 vL;varying vec4 vS;')
    // the pupil opens and closes: squeeze the iris ring outward or inward
    .replace('#include <map_fragment>', `vec2 eu=vMapUv-.5;float er=length(eu)/.25;if(er<1.){float k=pow(er,uPup);eu*=k/max(er,1e-4);}vec4 sampledDiffuseColor=texture2D(map,eu+.5);diffuseColor.rgb*=sampledDiffuseColor.rgb;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.25,.62,.22)*diffuseColor.rgb*1.1,uHeal*sampledDiffuseColor.a);
      float lz=atan(vL.x,vL.z),le=atan(vL.y,length(vL.xz)),lh=sqrt(max(0.,1.-lz*lz/(vS.z*vS.z))),lu=vS.x*lh+.02,ll=-(vS.y+.02)*lh+.012,ls=ll+mix(.28,.14,uHeal)*(lu-ll),lc=vS.w,ea=fwidth(le)*.8+.004;
      float up=le-mix(lu+.32,ls,lc),lo=mix(ll-.32,ls,lc)-le,lid=lc<.002?0.:max(smoothstep(-ea,ea,up),smoothstep(-ea,ea,lo)),near=min(abs(up),abs(lo));
      vec3 lk=mix(mix(vec3(.47,.24,.21),vec3(.60,.42,.36),smoothstep(.0,.45,near)),mix(vec3(.70,.45,.33),vec3(.80,.565,.42),smoothstep(.0,.35,near)),uHeal);lk*=1.-.16*exp(-pow((up-.62)/.05,2.))*(1.-uHeal);
      lk=mix(lk,vec3(.13,.055,.045),smoothstep(mix(.075,.065,uHeal)+ea,.01,up)*step(-ea,up)*smoothstep(.98,.60,abs(lz)/vS.z)*mix(.9,.72,uHeal));
      diffuseColor.rgb=mix(diffuseColor.rgb*(1.-.45*step(.002,lc)*smoothstep(.22,.0,-up)),lk,lid);`)
    .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.50,lid);')
    .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*mix(.10+sampledDiffuseColor.a*(.16+.25*uHeal),.04+.10*uHeal,lid);'); };
  const V3 = v => new THREE.Vector3(...v), frame = (x, f) => { const X = V3(x), Z = V3(f), Y = Z.clone().cross(X).normalize(); X.copy(Y).cross(Z).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z)); };
  const E = info.map((e, i) => { const a = { c: V3(e.c), c1: V3(e.c1 || e.c), q0: frame(e.x, e.f), q1: frame(e.x1 || e.x, e.f1 || e.f), r: e.r, s: e.s, yaw: 0, pit: 0, ty: 0, tp: 0, look: 0, tn: Math.random() * 2, bn: 1 + Math.random() * 5, bt: 9, y0: Math.atan2(e.f[0], e.f[2]), p0: Math.asin(e.f[1]), droop: i % 5 === 1 || i % 5 === 2 || i % 5 === 4 ? 1 : 0 }; aL.setXYZW(i, ...e.lid, 0); return a; });

  // ---- cold breath
  const NB = 70, bs = new Float32Array(NB * 3); for (let i = 0; i < NB * 3; i++) bs[i] = Math.random(); const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(bs, 3));
  const UB = { ...U, uAmt: { value: 0 } }, breath = new THREE.Points(bg, new THREE.ShaderMaterial({ uniforms: UB, transparent: true, depthWrite: false, vertexShader: `uniform float uT,uAmt;varying float a;void main(){float l=fract(uT*.42+position.x);float puff=smoothstep(-.2,.6,sin((uT*.42+position.x-l)*2.4+position.x*6.));vec3 p=vec3((position.y-.5)*(.03+.22*l),-.095-.03*l+.10*l*l+(position.z-.5)*(.02+.14*l),.17+.30*l*(.6+.4*position.z));vec4 v=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=min(60.,projectionMatrix[1][1]*(14.+46.*l)/-v.z*.55);a=uAmt*puff*smoothstep(0.,.15,l)*(1.-l)*(1.-l);}`,
    fragmentShader: 'varying float a;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(.80,.85,.88,a*.13*exp(-d*d*3.)*smoothstep(1.,.7,d));\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); breath.frustumCulled = false; body.add(breath); own.push(bg, breath.material);

  const eye = new THREE.Vector3(0, 0, 2); skin.onBeforeRender = (r, s, c) => { eye.setFromMatrixPosition(c.matrixWorld); body.worldToLocal(eye); };
  const o = new THREE.Object3D(), qt = new THREE.Quaternion(), g = new THREE.Vector3(), k = { open: 0, snarl: 0, hurt: 0, snap: 0, burst: 0, pup: 1, br: 2 }; o.rotation.order = 'YXZ';

  function update(dt, s) {
    dt = min(dt, .05); const t = s.time, h = ss(0, 1, s.heal || 0), f = 1 - h, a = 1 - exp(-dt * 10), fight = s.mood === 'fight' ? 1 : 0, stag = s.mood === 'stagger' ? 1 : 0, near = s.near || 0, hit = s.hit || 0;
    // every few seconds a shiver runs through it
    k.br -= dt; if (k.br < 0) { k.burst = 1; k.br = 1.5 + 4 * Math.random() * (1.3 - near); } k.burst *= exp(-dt * 2.6);
    const sh = f * (.22 + .5 * near + .8 * k.burst + .5 * fight + hit); U.uT.value = t; U.uHeal.value = h; U.uHit.value = hit; U.uShake.value = sh;
    const chat = f * sat(k.burst * 1.2 + .3 * near) * (1 - fight) * (.5 + .5 * sin(t * 58)) * .16;
    k.open += (sat((s.open || 0) + .06 * f + chat + .10 * sin(t * 2.3) * f) - k.open) * min(1, a * 3); k.snarl += (fight * (.80 + .20 * n1(t * 2, 2)) * (1 - stag) * f - k.snarl) * a; k.hurt += (max(stag * .9, hit) * f - k.hurt) * (hit > k.hurt ? .6 : a);
    M[D.open] = k.open * (1 - .6 * k.snarl) * f; M[D.blink] = 0; M[D.snarl] = k.snarl * (1 - k.hurt); M[D.hurt] = k.hurt; M[D.soft] = h; const TM = teeth.morphTargetInfluences, FM = frill.morphTargetInfluences, FD = frill.morphTargetDictionary; for (let i = 0; i < M.length; i++) TM[i] = M[i];
    const flare = f * sat(.10 + .35 * near * (.6 + .4 * k.burst) + k.snarl); FM[FD.snarl] = flare * (1 - k.hurt) + f * .05 * sin(t * 33) * sh; FM[FD.hurt] = k.hurt; FM[FD.soft] = h * (1 + .05 * sin(t * 1.4)); FM[FD.open] = 0; FM[FD.blink] = 0;
    k.pup += ((fight ? 2.0 : 1.0 - .30 * near) * f + 1.35 * h - k.pup) * a * .5; U.uPup.value = k.pup;
    // the body shakes; healed, it only breathes
    const q = sh * .0042; body.position.set(sin(t * 53) * q + n1(t * .6, 1) * .012 * f, sin(t * 47 + 1) * q + .010 * sin(t * 1.3), sin(t * 41 + 2) * q - .03 * near * f * (1 - fight) + .05 * k.snarl); body.rotation.set(.05 * n1(t * .7, 3) * f - .10 * k.snarl + .06 * h + .22 * k.hurt, .16 * n1(t * .8, 4) * f + sin(t * 44) * q * 2, .07 * n1(t * .6, 5) * f + sin(t * 39) * q * 2 + .10 * h * sin(t * .5));
    // each eye minds its own danger, until they all find you at once
    const stare = max(fight, ss(.55, .9, near)); 
    for (let i = 0; i < NE; i++) { const e = E[i], main = i < 2; e.tn -= dt; if (e.tn < 0) { e.tn = (.15 + 1.1 * Math.random()) * (1 + stare * 1.5); e.look = Math.random() < (main ? .72 : .30) + .7 * stare ? 1 : 0; e.ty = (Math.random() - .5) * 1.1; e.tp = (Math.random() - .5) * .8; if (main && i) { e.look = E[0].look; e.ty = E[0].ty; e.tp = E[0].tp; e.tn = E[0].tn; } }
      const off = U.uOff.value[i]; if (e.s) { off.set(0, 0, 0); const w = .020 * f * (1 + k.snarl); off.x += n1(t * 1.7, i) * w + sin(t * 50 + i) * q * 1.5 * f; off.y += (n1(t * 1.3, i + 9) * w * .5) - .012 * k.hurt * 4; off.z += n1(t * 1.5, i + 5) * w; }
      o.position.lerpVectors(e.c, e.c1, h).add(off); g.copy(eye).sub(o.position); let y = Math.atan2(g.x, g.z), p = Math.atan2(g.y, Math.hypot(g.x, g.z)); const L = max(e.look, h); y = L ? y : e.y0 + e.ty; p = L ? p : e.p0 + e.tp; y = e.y0 + clamp(Math.atan2(sin(y - e.y0), cos(y - e.y0)), -.62, .62); p = clamp(p, e.p0 - .5, e.p0 + .5); const v = 1 - exp(-dt * (h > .5 ? 6 : 30)); e.yaw += (y - e.yaw) * v; e.pit += (p - e.pit) * v;
      o.rotation.set(-e.pit + f * .015 * sin(t * 61 + i * 5), e.yaw + f * .015 * sin(t * 57 + i * 3), 0); qt.copy(e.q0); if (!main && h > 0) { qt.slerp(e.q1, h); o.quaternion.slerp(e.q1, h); } aQ.setXYZW(i, qt.x, qt.y, qt.z, qt.w); o.scale.setScalar(e.r * BS * (main ? .985 : 1.01)); if (!main) o.scale.z *= 1 - .58 * h; o.updateMatrix(); eyes.setMatrixAt(i, o.matrix);
      if (e.s) off.multiplyScalar(1 / G);
      e.bn -= dt; if (e.bn < 0) { e.bt = 0; e.bn = main ? (2.2 + 3 * Math.random()) * (1 + h) : 1 + 6 * Math.random(); if (i === 1) { e.bt = E[0].bt; e.bn = E[0].bn; } } e.bt += dt; const w = main && h > .5 ? .17 : .075, bl = sat(1.15 - abs(e.bt - w) / w); U.uBl.value[i] = (main ? bl : bl * f) * (1 - k.hurt * .7) * (1 - .8 * k.snarl); aL.setW(i, max(U.uBl.value[i], k.hurt * e.droop * .55, main ? 0 : ss(.04, .72, h))); if (!e.s && !main) U.uBl.value[i] *= f; }
    eyes.instanceMatrix.needsUpdate = aQ.needsUpdate = aL.needsUpdate = true; UB.uAmt.value = f * (.55 + .45 * near); breath.visible = f > .02;
  }
  update(.016, { time: 0, mood: 'lurk', near: 0, hit: 0, open: 0, heal: 0 });
  return { object, update, blink(v) { U.uBl.value.fill(v); for (let i = 0; i < NE; i++) aL.setW(i, v); aL.needsUpdate = true; }, dispose() { object.removeFromParent(); for (const x of own) x.dispose(); eyes.dispose(); } };
} };
