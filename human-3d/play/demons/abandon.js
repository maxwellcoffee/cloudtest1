// Abandonment: a child's paper lantern head with one small light inside that keeps looking for someone.
const BOW = [.150, .238, .120], EYE = [.123, .004, .178];
const ease = (a, b, k) => a + (b - a) * k, sat = x => x < 0 ? 0 : x > 1 ? 1 : x;

export default {
  id: 'abandon', colour: [1, .56, .24],
  create(THREE, gltf) {
    const object = new THREE.Group(), body = new THREE.Group(); object.add(body);
    const head = gltf.scene.getObjectByName('abandon'), src = head.material, mesh = new THREE.Mesh(head.geometry, null);
    mesh.morphTargetDictionary = head.morphTargetDictionary; mesh.morphTargetInfluences = [0, 0, 0, 0, 0]; mesh.frustumCulled = false; mesh.castShadow = true; body.add(mesh);
    const M = mesh.morphTargetInfluences, D = mesh.morphTargetDictionary;
    const U = { uT: { value: 0 }, uHeal: { value: 0 }, uFlame: { value: new THREE.Vector3(0, -.03, 0) }, uGlow: { value: new THREE.Color() }, uTrail: { value: new THREE.Vector3() }, uHit: { value: 0 }, uSock: { value: 0 }, uLid: { value: 0 } };

    // paper: torn by the free channel of the packed texture, lit from inside by the moving flame
    const mat = new THREE.MeshStandardMaterial({ map: src.map, normalMap: src.normalMap, normalScale: src.normalScale, roughnessMap: src.roughnessMap, aoMap: src.roughnessMap, roughness: 1, metalness: 0, side: THREE.DoubleSide });
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO,vR0,vCam;').replace('#include <project_vertex>', 'vO=transformed;vR0=position;vCam=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz;\n#include <project_vertex>');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vO,vR0,vCam;uniform vec3 uFlame,uGlow;uniform float uHeal,uHit,uSock,uLid;float ah(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float an(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(ah(i),ah(i+vec2(1,0)),f.x),mix(ah(i+vec2(0,1)),ah(i+1.),f.x),f.y);}`)
        .replace('#include <map_fragment>', `#include <map_fragment>
          float cut=texture2D(roughnessMap,vRoughnessMapUv).b;if(cut<mix(.5,.05,uHeal))discard;float paper=step(cut,.87),soot=step(.87,cut)*step(cut,.965);
          {vec2 le=(vec2(abs(vR0.x),vR0.y)-vec2(.123,.004))/vec2(.066,.050);float lm=uLid*paper*smoothstep(1.25,.95,length(le))*step(.05,vR0.z);vec2 sp=vO.xy;         // unfolded lids: even soot instead of stretched texels
            diffuseColor.rgb=mix(diffuseColor.rgb,texture2D(map,vMapUv,4.5).rgb*(.72+.36*an(sp*70.)+.26*an(sp*190.)),lm);}
          {float l=dot(texture2D(map,vMapUv,3.).rgb,vec3(.3,.6,.1));diffuseColor.rgb*=mix(1.,pow(clamp(.30/max(l,.02),1.,9.),.78),uHeal*paper);diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.08,.92,.70),uHeal*paper);}
          if(soot>.5)diffuseColor.rgb=vec3(.030,.018,.011)*(gl_FrontFacing?.35:.5+1.1*an(vO.xy*60.)+.6*an(vO.yx*170.));`)
        .replace('#include <emissivemap_fragment>', `
          vec3 toF=uFlame-vO;float d2=dot(toF,toF),fall=1./(1.+d2*26.);vec3 pc=diffuseColor.rgb;
          float seen=gl_FrontFacing?.62:1.;totalEmissiveRadiance+=uGlow*fall*mix(pc*.35,pc*seen*(.55+.9*pc.g),paper);
          totalEmissiveRadiance+=uGlow*paper*fall*vec3(1.,.55,.25)*.35*smoothstep(.16,.0,cut-mix(.5,.05,uHeal));
          if(soot>.5&&gl_FrontFacing){vec3 rd=normalize(vO-vCam);float b=dot(vO,rd),w=-b+sqrt(max(b*b-dot(vO,vO)+.0702,0.));vec3 wp=vO+rd*w,wf=uFlame-wp;float hd=length(cross(uFlame-vO,rd));         // look through the hole: far wall with its ribs, and the flame in front of it
            float rib=.5+.5*cos(6.2832*(wp.y+.181)/.0444),strut=smoothstep(.012,.03,abs(fract(atan(wp.x,-wp.z)*1.6+.5)-.5)),wall=(.18+.82*rib*rib)*(.35+.65*strut)*(.7+.6*an(vec2(atan(wp.x,-wp.z)*14.,wp.y*60.)))/(1.+dot(wf,wf)*70.);
            totalEmissiveRadiance+=uGlow*uSock*smoothstep(.05,.6,abs(dot(normalize(vNormal),normalize(vViewPosition))))*(vec3(.75,.42,.16)*wall*.16+vec3(1.,.60,.24)*.06*exp(-hd*hd*1100.));}
          totalEmissiveRadiance+=vec3(1.,.8,.6)*uHit*.5*pc;`);
    };
    mesh.material = mat;

    // the torn hair ribbon: two tails, shaped entirely in the vertex shader
    const seg = 44, P = [], I = [];
    for (let k = 0; k < 2; k++) { const o = P.length / 3; for (let i = 0; i <= seg; i++) for (let j = 0; j < 3; j++) P.push(i / seg, j - 1, k); for (let i = 0; i < seg; i++) for (let j = 0; j < 2; j++) { const a = o + i * 3 + j; I.push(a, a + 3, a + 1, a + 1, a + 3, a + 4); } }
    const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); rg.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(P.length).fill(.577), 3)); rg.setIndex(I);
    const rm = new THREE.MeshStandardMaterial({ color: 0x94180f, envMapIntensity: .6, roughness: .72, side: THREE.DoubleSide });
    rm.onBeforeCompile = s => {
      Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        uniform float uT,uHeal;uniform vec3 uTrail;varying vec3 vR;
        vec3 mid(float s,float k){float L=mix(.86,.52,k),ph=k*2.4;vec3 p=vec3(${BOW.join(',')});float q=s*L,w=smoothstep(0.,.35,s);
          p+=vec3(mix(.085,.10,k),0.,mix(.02,-.06,k))*(1.-exp(-q*9.));p.y-=q-.03*(1.-exp(-q*20.));
          p.x+=w*(.03+.055*sin(s*6.2-uT*1.5+ph)+.02*sin(s*13.-uT*2.6+ph));p.z+=w*(-.03+.05*sin(s*5.1-uT*1.15+ph*2.)+.018*sin(s*11.-uT*2.2));
          float h=uHeal*smoothstep(.1,1.,s);p+=h*vec3(.05*sin(s*9.+uT*.6),q*.42,.05*cos(s*9.+uT*.6));
          p+=uTrail*(s*s*.7+s*.3);float r=length(p.xz),Q=p.y/.31;if(Q*Q<1.)p.xz*=max(1.,.325*sqrt(1.-Q*Q)*smoothstep(0.,.08,s)/max(r,.01));return p;}
        vec3 across(float s,float k,vec3 t){float a=.5+k*1.7+s*3.4+.6*sin(uT*.8+s*4.+k*3.);vec3 e=normalize(cross(t,vec3(cos(a),.12,sin(a))));return e;}`)
        .replace('#include <beginnormal_vertex>', `float rs=position.x,rk=position.z;vec3 m0=mid(rs,rk),tg=normalize(mid(rs+.012,rk)-mid(rs-.012,rk)),ac=across(rs,rk,tg);
          float wd=mix(.013,.026,smoothstep(0.,.18,rs))*(1.-.25*rk);vec3 objectNormal=normalize(cross(ac,tg)+ac*position.y*.45);vR=vec3(rs,position.y,rk);`)
        .replace('#include <begin_vertex>', 'vec3 transformed=m0+ac*wd*position.y;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vR;uniform float uHeal,uHit;uniform vec3 uGlow;float rh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}float rn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(rh(i),rh(i+vec2(1,0)),f.x),mix(rh(i+vec2(0,1)),rh(i+1.),f.x),f.y);}`)
        .replace('#include <map_fragment>', `float thr=rn(vec2(vR.y*9.+vR.z*7.,vR.x*6.)),edge=abs(vR.y)-(1.-.28*rn(vec2(vR.x*26.,vR.z*5.+sign(vR.y)))*smoothstep(.15,1.,vR.x));
          if(edge>0.||vR.x>.93+.07*thr-.16*rn(vec2(vR.y*2.5+3.,vR.z*9.))||rn(vec2(vR.y*3.2,vR.x*21.+vR.z*40.))<.17*smoothstep(.35,.9,vR.x))discard;
          diffuseColor.rgb*=.9*mix(.62,1.15,rn(vec2(vR.y*1.4,vR.x*9.+vR.z*4.)));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.18,.11),.45*smoothstep(.25,1.,vR.x)*(1.-uHeal));diffuseColor.rgb*=1.+.55*uHeal;`)
        .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=diffuseColor.rgb*uGlow*(.05+.10*uHeal)*(1.-vR.x);');
    };
    const ribbon = new THREE.Mesh(rg, rm); ribbon.frustumCulled = false; ribbon.castShadow = false; body.add(ribbon);

    // lights: flame, two searching pupils, and fireflies that come once it is healed
    const N = 27, pp = new Float32Array(N * 3), pi = new Float32Array(N * 2); for (let i = 0; i < N; i++) { pi[i * 2] = i; pi[i * 2 + 1] = (i * .61803) % 1; }
    const pg = new THREE.BufferGeometry(); const pa = new THREE.BufferAttribute(pp, 3); pa.setUsage(THREE.DynamicDrawUsage); pg.setAttribute('position', pa); pg.setAttribute('a', new THREE.BufferAttribute(pi, 2));
    const PU = { uT: U.uT, uHeal: U.uHeal, uPow: { value: new THREE.Vector3(1, 1, 1) }, uH: { value: 500 } };
    const pm = new THREE.ShaderMaterial({ uniforms: PU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `attribute vec2 a;uniform float uT,uHeal,uH;uniform vec3 uPow;varying vec4 vC;varying float vK;void main(){vec3 p=position;float sz;vK=0.;
        if(a.x<.5){sz=.17*(.8+.2*uPow.x);vC=vec4(vec3(1.,.42,.12)*1.1,uPow.x);}else if(a.x<2.5){sz=.062;vC=vec4(mix(vec3(1.,.62,.28),vec3(1.,.72,.38),uHeal)*1.7,a.x<1.5?uPow.y:uPow.z);vK=1.;}
        else{float r=a.y*6.283,h=fract(a.y*7.3),R=.36+.16*h;r+=uT*(.18+.22*h)*(h>.5?1.:-1.);p=vec3(cos(r)*R,.02+.30*sin(uT*.31+a.x*2.1)+.05*sin(uT*1.3+a.x),sin(r)*R);sz=.030+.016*h;vC=vec4(1.,.66,.24,uHeal*pow(.5+.5*sin(uT*(1.1+h)+a.x*4.),2.)*1.6);vK=1.;}
        vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;float k=length(modelMatrix[0].xyz);gl_PointSize=min(sz*k*uH*projectionMatrix[1][1]/max(-m.z,.2),220.);if(a.x>.5&&a.x<2.5)gl_PointSize=max(gl_PointSize,9.*uH/310.);if(vC.a<.01)gl_Position=vec4(2.,2.,2.,1.);}`,
      fragmentShader: `varying vec4 vC;varying float vK;void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float g=pow(1.-d,2.4),c=smoothstep(.34,.1,d);gl_FragColor=vec4(vC.rgb*(g*.7+vK*c*vec3(1.4,1.25,1.)),1.)*vC.a;
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        }` });
    const dots = new THREE.Points(pg, pm); dots.frustumCulled = false; dots.renderOrder = 3; dots.onBeforeRender = r => { const t = r.getRenderTarget(); PU.uH.value = (t ? t.height : r.domElement.height) * .5; }; body.add(dots);

    let blink = 0, nextBlink = 2, gx = 0, gy = 0, tx = 0, ty = 0, nextLook = 1, fight = 0, stag = 0, heal = 0, near = 0, open = 0, hit = 0, power = .4; const last = new THREE.Vector3(), now = new THREE.Vector3(), q = new THREE.Quaternion(), vel = new THREE.Vector3(); let first = true;
    return {
      object,
      update(dt, s) {
        dt = Math.min(dt, .1); const t = s.time, k = r => 1 - Math.exp(-r * dt); U.uT.value = t;
        fight = ease(fight, s.mood === 'fight' ? 1 : 0, k(4)); stag = ease(stag, s.mood === 'stagger' ? 1 : 0, k(7)); heal = ease(heal, sat(Math.max(s.heal, s.mood === 'healed' ? 1 : 0)), k(6)); near = ease(near, s.near, k(3)); open = ease(open, s.open, k(16)); hit = Math.max(sat(s.hit), hit - dt * 3);
        const wild = 1 - heal;
        // eyes search the room, and settle once someone stays
        if (t > nextLook) { nextLook = t + .5 + Math.random() * (1.4 + 2 * heal); const r = wild * (1 - .75 * Math.max(near, fight)); tx = (Math.random() - .5) * .052 * r; ty = (Math.random() - .5) * .026 * r; } if (nextLook - t > 6) nextLook = t + 1;
        gx = ease(gx, tx, k(13)); gy = ease(gy, ty, k(13));
        if (t > nextBlink) { blink = 1; nextBlink = t + 1.8 + Math.random() * 3.5; } if (nextBlink - t > 8) nextBlink = t + 2; blink = Math.max(0, blink - dt * 5.5); const lid = Math.sin(Math.min(blink, 1) * Math.PI);
        const sn = fight * (.62 + .38 * open) * wild, hu = Math.max(stag, hit * .9) * wild, br = Math.sin(t * 1.3);
        M[D.snarl] = sn * (1 - .7 * hu); M[D.hurt] = hu; M[D.soft] = heal; M[D.open] = sat(open * (1 - .55 * sn) + .05 * (1 + br) * wild * (1 - fight) + .10 * near * wild * (1 - fight)); M[D.blink] = lid * (1 - .8 * hu) * (1 - .35 * heal) + heal * .22;
        // the flame: nearly out when alone, flaring in a fight, warm and steady when healed
        const gut = .5 + .5 * Math.sin(t * 7.3) * Math.sin(t * 3.1 + 1.7), sput = Math.sin(t * .9) > .93 ? .35 : 1; power = ease(power, wild * ((.34 + .20 * near) * (.72 + .28 * gut) * sput + fight * (.75 + .6 * open + .35 * gut) - stag * .5 * (Math.sin(t * 31) > 0 ? 1 : .3)) + heal * (1.45 + .05 * br), k(14)); power = Math.max(power, .05);
        const F = U.uFlame.value; F.set(gx * 2.2 + .05 * Math.sin(t * .7) * wild, -.05 + .02 * Math.sin(t * 1.9) + gy, .03 + .05 * near + .06 * fight * open);
        U.uGlow.value.setRGB(1, ease(.36, .43, heal), ease(.09, .13, heal)).multiplyScalar(power * 5.5); U.uHeal.value = heal; U.uHit.value = hit; U.uSock.value = heal + fight * (.35 + .65 * open) * wild + .10 * near * wild; U.uLid.value = sat(M[D.blink] * 2.2 + heal + sn * .5 + hu);
        PU.uPow.value.set(sat(power * .8), sat(.6 + power) * (1 - lid) * (1 - .9 * hu) * (1 - .3 * heal), sat(.6 + power) * (1 - lid) * (1 - .3 * hu) * (1 - .3 * heal));
        pp[0] = F.x; pp[1] = F.y; pp[2] = F.z; pp[3] = -EYE[0] + gx; pp[4] = EYE[1] + gy; pp[5] = EYE[2]; pp[6] = EYE[0] + gx; pp[7] = EYE[1] + gy; pp[8] = EYE[2]; pa.needsUpdate = true;
        // it hangs from its hook: sway, and let the ribbon trail behind any movement
        const sh = hit * .1; body.rotation.set(.05 * Math.sin(t * .83) + .10 * stag - .06 * fight * open, .05 * Math.sin(t * .47) * wild + sh * Math.sin(t * 53), (.07 * Math.sin(t * 1.07) + .12 * stag * Math.sin(t * 5)) * (1 - .4 * heal) + sh * Math.sin(t * 61)); body.position.y = .016 * Math.sin(t * 1.3) - .03 * near * wild * (1 - fight);
        body.getWorldPosition(now); if (first) { last.copy(now); first = false; } vel.subVectors(now, last).divideScalar(Math.max(dt, .004)); last.copy(now); if (vel.lengthSq() > 64) vel.set(0, 0, 0); vel.applyQuaternion(body.getWorldQuaternion(q).invert()).multiplyScalar(-.28).clampLength(0, .6); U.uTrail.value.lerp(vel, k(4));
      },
      dispose() { mat.dispose(); rm.dispose(); rg.dispose(); pg.dispose(); pm.dispose(); head.geometry.dispose(); for (const x of [src.map, src.normalMap, src.roughnessMap]) x && x.dispose(); src.dispose(); }
    };
  }
};
