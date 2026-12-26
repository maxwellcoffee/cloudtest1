// The narrow dark line where a thing stands on a table or shelf (house/contact.py): thin sheets that multiply what lies under them. A thing that can be picked up has its own: it goes as soon as it leaves its place.
const VS = 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', FS = 'varying vec2 u;uniform sampler2D map;uniform float k;void main(){gl_FragColor=vec4(mix(vec3(1.),pow(texture2D(map,u).rgb,vec3(.94,1.,1.05)),k),1.);}';
export function contact(G, part) {
  const { THREE } = G, list = []; part.root.traverse(o => { if (o.isMesh && /^contact_noshadow/.test(o.name)) list.push(o); });
  for (const o of list) {
    const map = o.material.map; if (!map) { o.visible = false; continue; } map.colorSpace = THREE.NoColorSpace; map.anisotropy = 4; map.needsUpdate = true; G.renderer?.initTexture(map);   /* now, so that the picture does not wait in memory for the first look at it */ const k = { value: 1 };
    o.material = new THREE.ShaderMaterial({ name: 'contact', uniforms: { map: { value: map }, k }, vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, toneMapped: false, fog: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    o.material.opacity = 0;   // for the light bake: it leaves out what cannot be seen
    o.castShadow = o.receiveShadow = false; o.raycast = () => {}; o.renderOrder = -2;
    const thing = part.node(o.name.replace(/^contact_noshadow_?/, '')); if (!thing || thing === o) continue;
    const at = new THREE.Vector3(), was = new THREE.Vector3(), home = () => { thing.updateWorldMatrix(true, false); return was.setFromMatrixPosition(thing.matrixWorld); }; home(); let first = null;
    o.onBeforeRender = () => { home(); first ??= was.clone(); let on = thing.visible; for (let q = thing.parent; on && q; q = q.parent) on = q.visible; at.copy(was).sub(first); k.value = on ? Math.max(0, 1 - at.length() / .02) : 0; };
  }
}
