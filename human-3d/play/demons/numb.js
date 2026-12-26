// Numbness: a face under ice. Dark eyes drift beneath the frozen surface; when it thaws, the real face comes back up.
const ease = (a, b, k) => a + (b - a) * k, sat = x => x < 0 ? 0 : x > 1 ? 1 : x;

export default {
  id: 'numb', colour: [.60, .82, 1],
  create(THREE, gltf) {
    const object = new THREE.Group(), body = new THREE.Group(); object.add(body);
    const head = gltf.scene.getObjectByName('numb'), sh = gltf.scene.getObjectByName('shards'), src = head.material, E = head.userData.eye, L = head.userData.lip, D = head.morphTargetDictionary, M = [0, 0, 0, 0, 0];
    const U = { uT: { value: 0 }, uHeal: { value: 0 }, uHit: { value: 0 }, uGrow: { value: 1 }, uEyeL: { value: new THREE.Vector3() }, uEyeR: { value: new THREE.Vector3() }, uLid: { value: 1 }, uFight: { value: 0 }, uCore: { value: new THREE.Color() }, uGl: { value: 1 }, uTeeth: { value: 0 }, uLip: { value: new THREE.Vector2() } };
    const inside = `
      varying vec3 vO,vNo,vCo;uniform vec3 uEyeL,uEyeR,uCore;uniform float uHeal,uHit,uLid,uFight,uT,uGl;
      float nearR(vec3 o,vec3 d,vec3 e){vec3 w=e-o;return length(w-d*max(dot(w,d),0.));}
      float near(vec3 o,vec3 d,vec3 e){vec3 w=e-o;float t=max(dot(w,d),0.);w-=d*t;w.y/=max(uLid,.06);return length(w);}
      float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
      float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`;
    const vert = s => s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO,vNo,vCo;').replace('#include <project_vertex>', 'vO=transformed;vNo=objectNormal;vCo=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz-transformed;\n#include <project_vertex>');
    const base = { map: src.map, normalMap: src.normalMap, normalScale: src.normalScale, roughnessMap: src.roughnessMap, aoMap: src.roughnessMap, roughness: 1, metalness: 0 };

    // ice: frost thins as it heals, and the clear places show what is inside
    const mat = new THREE.MeshPhysicalMaterial({ ...base, ior: 1.34, clearcoat: .30, clearcoatRoughness: .24 });
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, U); s.vertexShader = vert(s);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>' + inside)
        .replace('#include <map_fragment>', `#include <map_fragment>
          vec3 pk=texture2D(roughnessMap,vRoughnessMapUv).rgb;float flesh=step(.995,1.-pk.b)*step(.5,1.-pk.b);float lum=dot(diffuseColor.rgb,vec3(.3,.5,.2));
          vec2 fq=(vO.xy-vec2(0.,-.03))*vec2(1.,.78);float fd=length(fq),wob=n3(vO*42.)*.6+n3(vO*95.)*.4,melt=uHeal*smoothstep(.255,.150,fd+.075*(wob-.5))*smoothstep(-.10,.06,vO.z),ax=abs(vO.x);
          float brow=uHeal*smoothstep(.0135,.004,abs(vO.y-(.070+.014*(1.-pow((ax-.112)/.055,2.))-.10*max(ax-.13,0.)))*mix(1.1,2.2,smoothstep(.09,.17,ax))+.010*(n3(vec3(ax*260.-vO.y*150.,vO.y*60.,2.))-.45))*smoothstep(.050,.066,ax)*smoothstep(.172,.150,ax)*smoothstep(0.,.05,vO.z)*isIce;
          float frost=clamp(pk.b*(1.-melt)*(1.-.35*uHeal),0.,1.);
          float under=1.-frost;vec3 dir=normalize(mix(-normalize(vNo),-normalize(vCo),.62));
          float ball=step(.001,abs(0.))+step(.5,0.);float nv=saturate(dot(normalize(vCo),normalize(vNo)));
          vec3 q1=vO+dir*.022,q2=vO+dir*.055;float c1=n3(q1*vec3(34.,15.,34.)+n3(q1*60.)*1.5),c2=n3(q2*vec3(17.,9.,17.)+3.);float milk=smoothstep(.42,.95,c1*.55+c2*.55)*.62+smoothstep(.86,.93,n3(q1*150.))*(.5-.42*uHeal);
          vec3 icy=mix(diffuseColor.rgb,vec3(.10,.33,.47)*(.55+1.1*lum),uHeal*.92);icy=mix(icy,vec3(.34,.56,.66),milk*under*.75*(1.-.25*uHeal));icy=mix(icy,vec3(.42,.62,.70),pow(1.-nv,1.6)*.7*under*(1.-.35*uHeal));
          diffuseColor.rgb=mix(diffuseColor.rgb,mix(icy,mix(vec3(.40,.20,.15),vec3(.62,.42,.34),smoothstep(.03,.5,lum)*.7+milk*.4),melt*.10*smoothstep(.20,.04,fd)),isIce);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.80,.90,.95),brow*.42);
          float eL=near(vO,dir,uEyeL),eR=near(vO,dir,uEyeR),e=min(eL,eR);float veil=uGl*isIce*smoothstep(.0,.05,vO.z);
          float dark=smoothstep(.050,.016,e+.010*(c1-.5))*veil*(.35+.65*under);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.006,.012,.018),dark*.96);`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,mix(.24,.36,pk.b),melt*isIce)+.4*brow;roughnessFactor=max(roughnessFactor,.17*isIce);')
        .replace('#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale*(1.-.45*melt*isIce);'))
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nif(vMapUv.x>.835&&vMapUv.y<.165){material.clearcoat=0.;material.specularF90=.15;material.specularColor*=.2;}')
        .replace('#include <emissivemap_fragment>', `
          float glint=pow(smoothstep(.020,.0,e),2.)*veil*(.4+.6*under),ring=smoothstep(.055,.02,e)*(1.-dark)*veil;
          totalEmissiveRadiance+=vec3(.55,.85,1.)*(glint*(.40+3.2*uFight)+ring*.14*uFight);
          float hd=nearR(vO,dir,vec3(0.,-.045,-.02)),heart=(1.25*exp(-hd*hd*150.)+.30*exp(-hd*hd*28.))*(.62+1.1*milk);totalEmissiveRadiance+=uCore*isIce*heart*(.35+.65*under)*(1.-.5*brow)*(1.-dark);
          totalEmissiveRadiance+=vec3(.05,.12,.17)*isIce*(1.+1.1*uHeal)*pow(1.-nv,2.5)+vec3(.5,.8,1.)*uHit*(.15+smoothstep(.55,.9,lum)*under*2.)*isIce;`)
        .replace('float flesh=step(.995,1.-pk.b)*step(.5,1.-pk.b);', 'float isIce=(vMapUv.x>.825&&vMapUv.y<.262)?0.:1.;').replace('float ball=step(.001,abs(0.))+step(.5,0.);', '');
    };
    const face = new THREE.Mesh(head.geometry, mat); face.morphTargetDictionary = D; face.morphTargetInfluences = M; face.frustumCulled = false; face.castShadow = true; body.add(face);

    // crystals: grow out in a fight, melt back when it heals
    const cm = new THREE.MeshPhysicalMaterial({ ...base, ior: 1.34, side: THREE.DoubleSide, envMapIntensity: 1.25 });
    cm.onBeforeCompile = s => {
      Object.assign(s.uniforms, U); s.vertexShader = vert(s).replace('#include <common>', '#include <common>\nattribute vec3 _root;attribute float _k;uniform float uGrow,uT,uTeeth;uniform vec2 uLip;varying float vK;')
        .replace('#include <begin_vertex>', 'float g=_k>.99?uTeeth:clamp(uGrow*1.5-_k*.5,0.,2.2);vec3 transformed=_root+(position-_root)*mix(vec3(g),vec3(g*(.9+.1*sin(uT*2.+_k*40.))),.5);if(_k>.99)transformed.yz+=uLip;vK=_k;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vK;' + inside).replace('#include <emissivemap_fragment>', `float nv=abs(dot(normalize(vCo),normalize(vNo)));float tip=smoothstep(.835,.99,vMapUv.y);
          totalEmissiveRadiance+=(vec3(.10,.24,.34)*(1.-uHeal)+uCore*.55)*pow(1.-nv,1.5)*(.35+tip)+vec3(.5,.8,1.)*uHit*tip+vec3(.25,.55,.8)*uFight*.18*tip;`);
    };
    const shards = new THREE.Mesh(sh.geometry, cm); shards.frustumCulled = false; shards.castShadow = true; body.add(shards);

    // cold air sinking off it, and a little frost glitter
    const nf = 22, n = nf + 46, pa = new Float32Array(n * 3), aa = new Float32Array(n * 2); for (let i = 0; i < n; i++) { const a = i * 2.39996, r = .12 + .16 * ((i * .37) % 1); pa[i * 3] = Math.cos(a) * r; pa[i * 3 + 1] = i < nf ? -.12 - .14 * ((i * .53) % 1) : -.25 + .55 * ((i * .29) % 1); pa[i * 3 + 2] = Math.sin(a) * r - .03; aa[i * 2] = (i * .61803) % 1; aa[i * 2 + 1] = i < nf ? 0 : 1; }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pa, 3)); pg.setAttribute('a', new THREE.BufferAttribute(aa, 2));
    const PU = { uT: U.uT, uHeal: U.uHeal, uFight: U.uFight, uH: { value: 500 } }, pm = new THREE.ShaderMaterial({ uniforms: PU, transparent: true, depthWrite: false,
      vertexShader: `attribute vec2 a;uniform float uT,uHeal,uH,uFight;varying vec2 vA;void main(){float t=fract(uT*mix(.085,.16,a.y)+a.x);vec3 p=position;float sz;
        if(a.y<.5){p.xz*=1.+t*1.1;p.y-=t*(.34+.2*a.x);p.x-=t*.10;p+=.02*sin(uT*.7+a.x*20.+vec3(0.,2.,4.));sz=.13+.24*t;vA=vec2(smoothstep(0.,.25,t)*(1.-smoothstep(.45,1.,t))*.115*(1.-.85*uHeal)*(1.+.7*uFight),0.);}
        else{p*=1.25+.45*t;p.y-=.22*t;p.x-=.18*t;p+=.03*sin(uT*1.1+a.x*30.+vec3(0.,2.,4.));sz=.0075;float tw=pow(.5+.5*sin(uT*(5.+a.x*6.)+a.x*50.),6.);vA=vec2(smoothstep(0.,.2,t)*(1.-smoothstep(.7,1.,t))*(.15+tw)*(1.-.8*uHeal),1.);}
        vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;gl_PointSize=clamp(sz*uH*projectionMatrix[1][1]/max(-m.z,.25),1.5,a.y<.5?260.:14.);if(vA.x<.004)gl_Position=vec4(2.,2.,2.,1.);}`,
      fragmentShader: `varying vec2 vA;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float g=1.-d;gl_FragColor=vec4(vA.y<.5?vec3(.62,.74,.82):vec3(1.5,1.7,1.9),vA.x*(vA.y<.5?g*g*(3.-2.*g):g));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        }` });
    const air = new THREE.Points(pg, pm); air.frustumCulled = false; air.renderOrder = 3; air.onBeforeRender = r => { const t = r.getRenderTarget(); PU.uH.value = (t ? t.height : r.domElement.height) * .5; }; body.add(air);

    let fight = 0, stag = 0, heal = 0, near = 0, open = 0, hit = 0, lid = 0, nextBlink = 4, gx = 0, gy = 0, tx = 0, ty = 0, nextLook = 2;
    return {
      object,
      update(dt, s) {
        dt = Math.min(dt, .1); const t = s.time, k = r => 1 - Math.exp(-r * dt); U.uT.value = t;
        fight = ease(fight, s.mood === 'fight' ? 1 : 0, k(4)); stag = ease(stag, s.mood === 'stagger' ? 1 : 0, k(8)); heal = ease(heal, sat(Math.max(s.heal, s.mood === 'healed' ? 1 : 0)), k(4)); near = ease(near, s.near, k(1.5)); open = ease(open, s.open, k(12)); hit = Math.max(sat(s.hit), hit - dt * 3); const wild = 1 - heal;
        if (t > nextBlink) { lid = 1; nextBlink = t + 3.5 + Math.random() * 4; } if (nextBlink - t > 9) nextBlink = t + 3; lid = Math.max(0, lid - dt * (heal > .5 ? 4 : 1.3)); const shut = Math.sin(Math.min(lid, 1) * Math.PI);
        // the eyes slide about under the surface, slowly, then fix on you
        if (t > nextLook) { nextLook = t + 1.6 + Math.random() * 3; const r = 1 - Math.max(near, fight) * .85; tx = (Math.random() - .5) * .070 * r; ty = (Math.random() - .5) * .040 * r; } if (nextLook - t > 6) nextLook = t + 2;
        gx = ease(gx, tx, k(1.6 + 8 * fight)); gy = ease(gy, ty, k(1.6 + 8 * fight)); const ex = E[0] * (.70 + .20 * fight), dz = E[2] - .012 + .012 * near + .02 * fight, w = .004 * Math.sin(t * .6);
        const c = sat(Math.max(stag, hit, heal * 4)), f = 1 - c, x = ex + (E[0] - ex) * c;      // one pair of eyes only: the glints centre on the sculpted lids, then go out as those open
        U.uEyeL.value.set(-x + gx * f, E[1] + (gy + w) * f, dz); U.uEyeR.value.set(x + gx * f, E[1] + (gy - w) * f, dz); U.uGl.value = sat(1 - heal * 4) * (1 - .6 * stag); U.uLid.value = 1 - .95 * shut - .25 * stag;
        const sn = fight * (.40 + .60 * open) * wild, hu = Math.max(stag, hit * .85) * wild * wild;
        M[D.snarl] = sn * (1 - .75 * hu); M[D.hurt] = hu; M[D.soft] = heal + near * .06 * wild * (1 - fight); M[D.open] = sat(open * (1 - .65 * sn)) * (1 - .5 * heal); M[D.blink] = heal * shut; U.uTeeth.value = sat((open + sn + hu) * 3) * sat(1 - heal * 2.5); U.uLip.value.set(L[0] * M[D.snarl] + L[2] * M[D.hurt] + L[4] * M[D.open], L[1] * M[D.snarl] + L[3] * M[D.hurt] + L[5] * M[D.open]);          // the ice teeth ride on the upper lip
        U.uHeal.value = heal; U.uHit.value = hit; U.uFight.value = fight * wild; U.uGrow.value = ease(U.uGrow.value, 1 + .16 * sn + .10 * hit - .10 * stag - .45 * heal, k(3));
        const beat = Math.pow(.5 + .5 * Math.sin(t * 2.2), 4); U.uCore.value.setRGB(1, .43, .11).multiplyScalar(heal * (.95 + .30 * beat) + wild * near * .05 * beat);
        const j = hit * .08; body.rotation.set(.02 * Math.sin(t * .5) - .10 * fight * open + .10 * stag, .03 * Math.sin(t * .27), .02 * Math.sin(t * .37) + j * Math.sin(t * 67)); body.position.y = .010 * Math.sin(t * .7);
      },
      dispose() { mat.dispose(); cm.dispose(); pm.dispose(); pg.dispose(); head.geometry.dispose(); sh.geometry.dispose(); for (const x of [src.map, src.normalMap, src.roughnessMap]) x && x.dispose(); src.dispose(); }
    };
  }
};
