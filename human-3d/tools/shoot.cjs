// Headless stills: node tools/shoot.cjs <out dir> <name:shot:light:motion:frames[:view][:effectsOff,..]> ...
// THREE_DIR may point at a local three package to avoid the CDN; WEBGPU=1 uses WebGPU instead of WebGL 2.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), [out, ...jobs] = process.argv.slice(2), { THREE_DIR, WEBGPU, SIZE = '960x540', SCALE = '1' } = process.env;
const types = { '.html': 'text/html', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
(async () => {
	const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0);
	const [width, height] = SIZE.split('x').map(Number), gpu = WEBGPU ? ['--enable-unsafe-webgpu', '--use-webgpu-adapter=swiftshader', '--enable-features=Vulkan'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
	const b = await chromium.launch({ args: [...gpu, '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width, height } });
	const seen = {}; p.on('console', m => { if (/error|warn/.test(m.type()) && !/GPU stall|GL Driver Message/i.test(m.text())) { const t = m.text().slice(0, 700); if (!(seen[t] = (seen[t] || 0) + 1 > 1)) console.log(`[${m.type()}]`, t); } }); let fail; const died = new Promise((_, no) => { fail = no; }); died.catch(() => {}); p.on('pageerror', e => fail(new Error('page: ' + e.message + '\n' + (e.stack || '').slice(0, 900))));
	// a machine without a GPU cannot allocate a WebGPU swapchain: present into an offscreen texture and report device errors
	if (WEBGPU) await p.addInitScript(() => {
		const P = GPUCanvasContext.prototype; P.configure = function (c) { this.cfg = c; c.device.addEventListener('uncapturederror', e => console.error('GPU:', e.error.message)); };
		P.getCurrentTexture = function () { const { width, height } = this.canvas; if (this.tex?.width !== width || this.tex?.height !== height) this.tex = this.cfg.device.createTexture({ size: [width, height], format: this.cfg.format, usage: 0x1f & ~8 }); return this.tex; };
	});
	if (THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@*/**', r => r.fulfill({ path: path.join(THREE_DIR, r.request().url().replace(/.*three@[^/]+/, '')), contentType: 'text/javascript' }));
	await p.goto(`http://localhost:${srv.address().port}/?manual&scale=${SCALE}${WEBGPU ? '' : '&webgl'}`); 
	await Promise.race([p.waitForFunction("window.app || /could not start/.test(document.getElementById('status').textContent)", null, { timeout: 40000 }), died]);
	if (!await p.evaluate('!!window.app')) throw new Error(await p.textContent('#status'));
	for (const j of jobs) {
		const [name, shot, light, motion, frames, view = 'final', off = '', js = ''] = j.split(':'), t0 = Date.now();
		const info = await p.evaluate(async ([shot, light, motion, frames, view, off, js]) => {
			const a = window.app; for (const k in a.pipe.on) a.pipe.on[k] = !off.split(',').includes(k); a.pipe.view = view; a.pipe.probe = a.renderer.backend.isWebGPUBackend || null; a.pipe.build(); await a.relight(light);
			a.walk(motion); a.figure.walk = +(motion === 'walk'); a.figure.look.copy(a.camera.position).sub(a.figure.headPos).normalize(); a.place(shot, true); if (js) eval(js);
			for (let i = 0; i < 40; i++) { const r = a.pipe.render; a.pipe.render = () => {}; a.step(1 / 30); a.pipe.render = r; } a.place(shot, true); if (js) eval(js);
			for (let i = 0; i < +frames || a.pipe.warm > 0; i++) { a.step(motion === 'walk' ? 1 / 30 : 1 / 60); await new Promise(r => requestAnimationFrame(r)); }
			return { backend: a.renderer.backend.isWebGPUBackend ? 'webgpu' : 'webgl2', speed: +a.figure.speed.toFixed(2), key: +a.stage.light.intensity.toFixed(2), z: +a.state.z.toFixed(2) };
		}, [shot, light, motion, frames, view, off, js]);
		const png = await p.evaluate(async gpu => {
			app.step(1 / 60); if (!gpu) return document.getElementById('view').toDataURL('image/png');
			// headless WebGPU cannot read its canvas back, so copy the final render target instead
			const rt = app.pipe.probe.renderTarget, w = rt.width, h = rt.height, px = await app.renderer.readRenderTargetPixelsAsync(rt, 0, 0, w, h), row = Math.ceil(w * 8 / 256) * 128, c = Object.assign(document.createElement('canvas'), { width: w, height: h }), x = c.getContext('2d'), im = x.createImageData(w, h);
			for (let y = 0; y < h; y++) for (let i = 0; i < w * 4; i++) im.data[y * w * 4 + i] = i % 4 === 3 ? 255 : 255 * app.THREE.DataUtils.fromHalfFloat(px[y * row + i]);
			x.putImageData(im, 0, 0); return c.toDataURL('image/png');
		}, !!WEBGPU); fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(png.split(',')[1], 'base64'));
		console.log(name, JSON.stringify(info), ((Date.now() - t0) / 1000).toFixed(1) + 's');
	}
	await b.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
