# The prompt, adapted from a forest to a human

> A procedurally generated human, including individual skin pores, iris fibres, veins, fingernails and palm lines.
>
> Articulated human hands with individual arm hairs, knuckle creases, nails and anatomically driven movements.
>
> A first-person camera simulating eyesight, blinking, focus and head movements, waking up, studying its own hands, then meeting its own face in a mirror.
>
> Physically simulated lighting using Blender Cycles Path Tracing, with subsurface scattering so light glows through the fingers and ears.
>
> A custom post-processing pipeline with temporal denoising, light shafts and atmospheric particles.
>
> Even the heartbeat, breathing and rustling clothes were mathematically synthesized from scratch.

## What changed

| Forest | Human |
| --- | --- |
| Leaf veins, bark, moss, mushrooms | Pores, iris fibres, veins, nails, palm lines |
| Squirrel paws, fur strands, claws | Human hands, arm hairs, knuckle creases, nails |
| Eyesight, blinking, focus, head movement | The same, plus something to look at: hands, then a mirror |
| Cycles path tracing | The same, plus subsurface scattering, which is what makes skin look like skin |
| Denoising, light shafts, particles | Unchanged |
| Birdsong, footsteps, leaves | Heartbeat, breathing, clothing |

## The same prompt as an instruction

The original describes a finished piece. To have a coding agent build one, use this:

> Build a photorealistic adult human in Blender, entirely from Python, and render a 12-second first-person film.
>
> **Body.** Start from a rigged, openly licensed anatomical base mesh; generate everything on its surface. Skin: subsurface scattering, melanin and blood variation, pores, fine lines, lip grooves, veins. Eyes: fibrous iris, separate cornea, veined sclera. Grow every scalp, beard, brow, lash and arm hair as its own strand, attached to the skin so it follows blinks. Dress the figure in simple clothes.
>
> **Hands.** Joint creases placed from the real joint positions, nails with a pale lunula, palm lines. Pose with two-bone reach, forearm roll spread along the forearm, and staggered finger curls.
>
> **Camera.** We are the human. Eyes struggle open, blurred. Look down at the hands: backs, flex, palms, half a fist. Look up; focus shifts to the face in a ray-traced mirror. A blink, a slight smile, eyes close. The mirror face must blink when the view blinks.
>
> **Light.** Cycles path tracing. One low sun through a paned window, sky fill, warm plaster room.
>
> **Post.** Write it yourself: temporal denoising that also tracks the reflection, light shafts and dust computed from the window geometry, eyelids, tear film, glow, grain, grade.
>
> **Sound.** No samples. Synthesize heartbeat, breath, cloth and room tone, synced to the animation.
>
> Check rendered frames at every stage and fix what looks wrong before moving on.
