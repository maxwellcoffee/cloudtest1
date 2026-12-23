# 3D human

A standing adult in casual clothes, 1.8 m tall, modelled as code with [Sculta](https://github.com/wrong-nebula/sculta) (built from source, v0.4.8-dev).

- `human.sculta`: the source model (metres, Z-up, facing -Y)
- `human.glb`: exported model, 18 named parts with materials
- `human.png`: front, right, top and isometric preview

Rebuild from this folder:

```bash
sculta eval --strict --scene --size 1400 --aa --out human.glb --render human.png human.sculta
```

The figure has no skeleton, so it can't be posed or animated as is.
