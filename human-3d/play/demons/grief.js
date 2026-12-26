// Grief: a stone mourner, worn away by water that has never stopped running from its eyes. When it is held, the rain eases and flowers open in the moss.
const ease = (a, b, k) => a + (b - a) * k, sat = x => x < 0 ? 0 : x > 1 ? 1 : x;

export default {
  id: 'grief', colour: [.45, .66, .62],
  create(THREE, gltf) {
    const object = new THREE.Group(), body = new THREE.Group(); object.add(body);
    const head = gltf.scene.getObjectByName('grief'), wet = gltf.scene.getObjectByName('water'), src = head.material, X = head.userData, D = head.morphTargetDictionary, M = [0, 0, 0, 0, 0];
    const U = { uT: { value: 0 }, uHeal: { value: 0 }, uRun: { value: 1 }, uHit: { value: 0 }, uFight: { value: 0 }, uFlow: { value: 0 } };
    const mat = new THREE.MeshStandardMaterial({ map: src.map, normalMap: src.normalMap, normalScale: src.normalScale.clone().multiplyScalar(1.15), roughnessMap: src.roughnessMap, aoMap: src.roughnessMap, roughness: 1, metalness: 0, side: THREE.DoubleSide });
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <project_vertex>', 'vO=transformed;\n#include <project_vertex>');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;uniform float uHeal,uHit,uT,uFight;')
        .replace('#include <map_fragment>', `#include <map_fragment>
          vec3 pk=texture2D(roughnessMap,vRoughnessMapUv).rgb;if(!gl_FrontFacing)diffuseColor.rgb*=mix(.05,.40,smoothstep(.0,.10,vO.z))+.48*max(smoothstep(.145,.165,abs(vO.x))*smoothstep(.02,.06,vO.z),smoothstep(.085,.105,vO.z)*step(.11,abs(vO.x)));float moss=smoothstep(.25,.7,pk.b),face=smoothstep(.140,.118,abs(vO.x))*smoothstep(.0,.05,vO.z),eye=step(.67,vMapUv.x)*step(.18,vMapUv.y)*step(vMapUv.y,.28),chan=smoothstep(.62,.30,pk.g)*face*(1.-moss)*(1.-eye);
          diffuseColor.rgb*=mix(vec3(.82,.90,1.),vec3(1.22,1.10,.92),uHeal);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.15,1.65,.75)+vec3(.012,.03,.0),moss*uHeal);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.36,.345,.28),chan*uHeal*.5);`)
        .replace('#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale*(1.-.7*chan*uHeal);'))
        .replace('#include <emissivemap_fragment>', `totalEmissiveRadiance+=vec3(.35,.5,.55)*uHit*diffuseColor.rgb;totalEmissiveRadiance+=vec3(1.,.62,.30)*uHeal*.16*diffuseColor.rgb*(1.+.6*smoothstep(.25,.0,length(vO.xy-vec2(0.,-.02))));totalEmissiveRadiance+=(chan*.5+eye*3.2*dot(diffuseColor.rgb,vec3(.33)))*vec3(.16,.42,.48)*uFight+vec3(.55,.40,.18)*uHeal*(chan*.03+eye*.22*diffuseColor.g);`);
    };
    const mk = (g, m) => { const x = new THREE.Mesh(g, m); x.morphTargetDictionary = D; x.morphTargetInfluences = M; x.frustumCulled = false; body.add(x); return x; };
    const stone = mk(head.geometry, mat); stone.castShadow = true;

    // running water: a clear skin whose ripples travel down its length
    const wm = new THREE.MeshPhysicalMaterial({ color: 0x5f7a80, roughness: .06, metalness: 0, ior: 1.33, specularIntensity: 1, transparent: true, depthWrite: false, envMapIntensity: 1.6 });
    wm.onBeforeCompile = s => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=uv;').replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n');
      s.vertexShader = s.vertexShader.replace('void main() {', 'attribute vec2 wuv;void main() {').replace('vW=uv;', 'vW=wuv;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec2 vW;uniform float uFlow,uRun,uHeal,uFight;float wh(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*45758.5);}float wn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(wh(i),wh(i+vec2(1,0)),f.x),mix(wh(i+vec2(0,1)),wh(i+1.),f.x),f.y);}
        float wf(vec2 u){return wn(vec2(u.x*3.,u.y*26.-uFlow*7.))*.6+wn(vec2(u.x*5.+9.,u.y*60.-uFlow*13.))*.4;}`)
        .replace('#include <normal_fragment_maps>', `float h0=wf(vW),hx=wf(vW+vec2(.04,0.))-h0,hy=wf(vW+vec2(0.,.004))-h0;normal=normalize(normal+normalize(dFdx(-vViewPosition)*1e3+1e-6)*(-hx)*1.6+vec3(0.,hy*2.2,0.));`)
        .replace('#include <opaque_fragment>', `float e=1.-abs(vW.x*2.-1.),run=1.-smoothstep(uRun-.10,uRun+.02,vW.y+.06*h0);diffuseColor.a=smoothstep(0.,.55,e+h0*.25)*run*smoothstep(0.,.03,vW.y)*(1.-smoothstep(.93,1.,vW.y))*(.24+.5*h0*h0);
          outgoingLight+=vec3(.55,.75,.8)*(.55*pow(h0,3.)+.10*smoothstep(.5,.1,e)*step(.05,e))+vec3(.20,.50,.56)*uFight*(.10+.75*h0*h0);diffuseColor.a=clamp(diffuseColor.a+dot(outgoingLight,vec3(.13))*run*e,0.,.95)*(1.-.65*uHeal);\n#include <opaque_fragment>`);
    };
    const wg = wet.geometry; wg.setAttribute('wuv', wg.attributes.uv); const water = mk(wg, wm); water.renderOrder = 2;

    // drops: fall from the jaw and the stone's own drips; all motion on the graphics card
    const nd = 56, dp = new Float32Array(nd * 3), da = new Float32Array(nd * 2), nt = X.tips.length / 3; for (let i = 0; i < nd; i++) { if (i < 30) { const j = i % 4; dp[i * 3] = X.jaw[j * 2]; dp[i * 3 + 1] = -.33 + (j % 2) * .05; dp[i * 3 + 2] = .085; } else { const j = (i - 30) % nt; dp.set(X.tips.slice(j * 3, j * 3 + 3), i * 3); } da[i * 2] = (i * .61803) % 1; da[i * 2 + 1] = i < 30 ? 1 : 0; }
    const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); dg.setAttribute('a', new THREE.BufferAttribute(da, 2)); const DU = { uT: U.uT, uRun: U.uRun, uHeal: U.uHeal, uH: { value: 500 } };
    const dm = new THREE.ShaderMaterial({ uniforms: DU, transparent: true, depthWrite: false,
      vertexShader: `attribute vec2 a;uniform float uT,uRun,uHeal,uH;varying float vA;void main(){float per=mix(3.4,1.15,a.y*uRun)+a.x*.9,t=mod(uT+a.x*17.,per)/per,f=max(t-.45,0.)*per;vec3 p=position;p.y-=1.9*f*f+.006*smoothstep(0.,.45,t);p.x+=(a.x-.5)*.006;
        vA=smoothstep(0.,.2,t)*(1.-smoothstep(.55,.75,f))*mix(.75,1.,a.y)*mix(1.,.0,uHeal*step(.3,a.x));vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;gl_PointSize=clamp((.011+.004*a.x)*(1.+f*1.4)*uH*projectionMatrix[1][1]/max(-m.z,.2),1.6,60.);if(vA<.01)gl_Position=vec4(2.,2.,2.,1.);}`,
      fragmentShader: `varying float vA;void main(){vec2 p=(gl_PointCoord-.5)*2.;float w=mix(.16,.42,smoothstep(-1.,.7,p.y));float d=length(vec2(p.x/w,p.y>.4?(p.y-.4)/.55:(p.y-.4)/1.4));if(d>1.)discard;float s=smoothstep(.55,.0,length((p-vec2(-.12,.30))/vec2(.8,1.)));float r=smoothstep(.55,1.,d);gl_FragColor=vec4(mix(vec3(.30,.38,.40),vec3(.85,.95,1.),r*.55)+s*1.3,vA*(.35+.45*r+.6*s));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        }` });
    const drops = new THREE.Points(dg, dm); drops.frustumCulled = false; drops.renderOrder = 3; drops.onBeforeRender = r => { const t = r.getRenderTarget(); DU.uH.value = (t ? t.height : r.domElement.height) * .5; }; body.add(drops);

    // flowers that open in the moss
    const nf = X.flowers.length / 6, fg = new THREE.BufferGeometry(), fv = [], fc = [], fi = []; for (let k = 0; k < 5; k++) { const a = k * Math.PI * 2 / 5, c = Math.cos(a), s = Math.sin(a), o = fv.length / 3, put = (u, w, h, t) => { fv.push(c * u - s * w, h, s * u + c * w); fc.push(t, t, t); }; put(.08, 0, .10, .0); put(.55, -.34, .30, .8); put(.62, 0, .20, .7); put(.55, .34, .30, .8); put(1, -.16, .34, 1); put(1, .16, .34, 1); fi.push(o, o + 2, o + 1, o, o + 3, o + 2, o + 1, o + 2, o + 4, o + 2, o + 5, o + 4, o + 2, o + 3, o + 5); }
    { const o = fv.length / 3; fv.push(0, .26, 0); fc.push(-1, -1, -1); for (let k = 0; k < 6; k++) { fv.push(Math.cos(k * 1.047) * .16, .12, Math.sin(k * 1.047) * .16); fc.push(-1, -1, -1); fi.push(o, o + 1 + (k + 1) % 6, o + 1 + k); } }
    fg.setAttribute('position', new THREE.Float32BufferAttribute(fv, 3)); fg.setAttribute('tone', new THREE.Float32BufferAttribute(fc, 3)); fg.setIndex(fi); fg.computeVertexNormals();
    const fm = new THREE.MeshStandardMaterial({ roughness: .7, side: THREE.DoubleSide }); fm.onBeforeCompile = s => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 tone;varying float vT,vS;uniform float uHeal,uT;').replace('#include <begin_vertex>', `float id=float(gl_InstanceID),g=clamp(uHeal*2.2-fract(id*.618)*1.2,0.,1.);g=g*g*(3.-2.*g);vec3 transformed=position;vT=tone.x;vS=fract(id*.37);float cl=1.-g;if(tone.x>0.)transformed=vec3(position.xz*mix(1.,.22,cl),position.y+cl*length(position.xz)*.9).xzy;transformed*=g*(1.+.03*sin(uT*1.3+id));`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vT,vS;').replace('#include <map_fragment>', 'diffuseColor.rgb=vT<0.?vec3(.85,.48,.06):mix(vec3(.62,.60,.30),mix(vec3(.92,.90,.86),vec3(.62,.52,.86),step(.62,vS)),smoothstep(.0,.6,vT));').replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=diffuseColor.rgb*.10;');
    };
    const flowers = new THREE.InstancedMesh(fg, fm, nf), m4 = new THREE.Matrix4(), v = new THREE.Vector3(), q4 = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), n3 = new THREE.Vector3(), sc = new THREE.Vector3(), tw = new THREE.Quaternion(); for (let i = 0; i < nf; i++) { const f = X.flowers, o = i * 6; n3.set(f[o + 3], f[o + 4], f[o + 5]).normalize(); q4.setFromUnitVectors(up, n3).multiply(tw.setFromAxisAngle(up, i * 2.4)); v.set(f[o], f[o + 1], f[o + 2]).addScaledVector(n3, -.0035); sc.setScalar(.0145 + .011 * ((i * .73) % 1)); flowers.setMatrixAt(i, m4.compose(v, q4, sc)); }
    flowers.frustumCulled = false; flowers.visible = false; body.add(flowers);

    let blink = 0, nextBlink = 3, fight = 0, stag = 0, heal = 0, near = 0, open = 0, hit = 0;
    return {
      object,
      update(dt, s) {
        dt = Math.min(dt, .1); const t = s.time, k = r => 1 - Math.exp(-r * dt); U.uT.value = t;
        fight = ease(fight, s.mood === 'fight' ? 1 : 0, k(3)); stag = ease(stag, s.mood === 'stagger' ? 1 : 0, k(6)); heal = ease(heal, sat(Math.max(s.heal, s.mood === 'healed' ? 1 : 0)), k(5)); near = ease(near, s.near, k(2)); open = ease(open, s.open, k(9)); hit = Math.max(sat(s.hit), hit - dt * 3); const wild = 1 - heal;
        if (t > nextBlink) { blink = 1; nextBlink = t + 3 + Math.random() * 5; } if (nextBlink - t > 10) nextBlink = t + 3; blink = Math.max(0, blink - dt * 1.6); const lid = Math.sin(Math.min(blink, 1) * Math.PI), br = Math.sin(t * .9), sob = Math.pow(Math.max(0, Math.sin(t * .55)), 6) * Math.sin(t * 9);
        const sn = fight * (.45 + .55 * open) * wild, hu = Math.max(stag, hit * .85) * wild * wild;
        M[D.snarl] = sn * (1 - .7 * hu); M[D.hurt] = hu + .10 * wild * (1 - fight) * (1 + sob); M[D.soft] = heal; M[D.open] = sat(open * (1 - .6 * sn) + (.05 + .03 * br + .06 * near) * wild * (1 - fight)); M[D.blink] = lid * (1 - .9 * hu) * (1 - .6 * heal);
        U.uHeal.value = heal; U.uHit.value = hit; U.uFight.value = fight * wild * (.6 + .4 * open); U.uRun.value = ease(U.uRun.value, 1.0 + .1 * Math.max(fight, near) - .95 * heal, k(2)); U.uFlow.value += dt * (.55 + .55 * fight + .3 * near - .35 * heal); flowers.visible = heal > .02;
        const sh = hit * .06; body.rotation.set(.14 * wild * (1 - fight) - .04 * near - .10 * fight * open + .13 * stag + .02 * br - .05 * heal, .04 * Math.sin(t * .31), .035 * Math.sin(t * .43) + sh * Math.sin(t * 47)); body.position.y = .012 * br + .004 * sob * wild;
      },
      dispose() { mat.dispose(); wm.dispose(); dm.dispose(); fm.dispose(); dg.dispose(); fg.dispose(); wg.dispose(); head.geometry.dispose(); flowers.dispose(); for (const x of [src.map, src.normalMap, src.roughnessMap]) x && x.dispose(); src.dispose(); wet.material.dispose(); }
    };
  }
};
