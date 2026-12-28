// Eyes closed. What one sees then: warm dark, slow lights in the colour of the mood, the six feelings and the things in one's life that belong to each.
//   G.mind.open            are the eyes shut?          .at    'mind' (the first place, all six) | the id of a feeling
//         .can()           may they be shut now?       .enter(id?)  shuts them and goes there; resolves inside with true (false: not now)      .leave()  opens them; resolves when all is as before
//         .memories(id)    [{ id, shot, caption, say, by }]  what belongs to a feeling (or to 'mind') for whoever looks now      .go(id)  to another place while they are shut
// Events: 'mind' with 'close' | 'at', id | 'open'.
// The house is not drawn meanwhile (this file stands in for world.views.draw). A memory is a real picture of it: the camera goes there for two steps, a corner of the canvas is drawn as ever and copied into a small texture,
// so it needs no new shader and no second picture buffer. Only two shaders are this file's own: the lights (drawn small) and the quads (that picture enlarged, the memories, the bars).
import * as THREE from 'three';
import { LITE } from './lite.js';
import { ease } from './num.js';
import { relief } from './relief.js';
const { sin, cos, min, max, abs, exp, hypot, atan2, random, round, floor } = Math, sat = x => min(1, max(0, x)), mix = (a, b, k) => a + (b - a) * k, doc = document;
const RING = ['mind', 'anger', 'sadness', 'fear', 'embarrassment', 'manifestation', 'gratitude'], IN = 4, OUT = 6;

// ==== where the pictures are taken: [part of the house, eye, point looked at, opening in degrees], in metres of the house
const SHOTS = {
  stove: ['living_n', [4.3, 1.15, -2.5], [5.36, .85, -3.54]], feel: ['living_n', [4.8, 1.42, -3.0], [5.49, 1.32, -3.68], 40], string: ['living_n', [4.3, 1.6, -2.5], [5.4, 1.78, -3.6], 44], craft: ['living_n', [2.1, .75, -2.1], [1.55, .12, -2.7]],
  synth: ['living_n', [1.3, .9, -2.5], [.46, .25, -2.98]], uke: ['living_n', [.95, .75, -3.8], [.28, .42, -4.4]], bowls: ['living_n', [1.25, .6, -3.75], [.92, .1, -4.3], 40], ledge: ['living_n', [.75, 1.36, -4.0], [.12, 1.32, -4.38], 40],
  pillow: ['living_s', [5.1, 1, .6], [6.02, .5, .36]], couch: ['living_n', [3.9, 1.2, -1.5], [5.6, .55, -1.5]], cards: ['living_n', [3.2, .95, -1.1], [3.7, .38, -.63]], weaving: ['living_s', [5.2, 1.3, 1.6], [6.57, 1.22, 1.68], 42], cabinet: ['living_s', [1.4, 1.6, 2], [.2, 1.5, 2.3]], recliner: ['living_s', [2.6, 1.1, 1.7], [1.34, .55, 2.55]], lapharp: ['living_s', [4.1, .8, 2.4], [4.7, .2, 3.19]],
  dancer: ['movement', [-3.3, 2, -2.3], [-4.91, 2.22, -2.33], 42], rooster: ['movement', [-1.2, 1.8, -3.9], [-1.02, 1.94, -4.9], 42], strings: ['movement', [-3.9, 1.9, -3.7], [-4.17, 2.38, -4.86], 42], aerial: ['movement', [-.9, 1.7, -1], [-2.6, 1.45, -2.32]], tramp: ['movement', [-1.6, 1.3, -2.8], [-2.55, .4, -3.9]], mat: ['movement', [-.4, 1.3, -2], [-1.36, .4, -2.93]], books: ['movement', [-3.6, 1.6, -3.6], [-4.2, 1.5, -4.8]], lamp: ['movement', [-1.1, 1.6, -3.6], [-.55, 1.6, -4.45]], silk: ['dining', [-1.4, 1.8, -.5], [-.09, 1.85, -.31]],
  tea: ['dining', [-1.2, 1.5, 2.6], [-1.73, 1, 3.15]], flowers: ['dining', [-1.0, 1.4, 2.95], [-1.6, 1.2, 3.52], 40], drawing: ['dining', [-1.6, 1.6, 2.6], [-2.07, 1, 3.01]], candle: ['dining', [-.85, 1.18, 4.75], [-.47, .90, 5.13], 32], fan: ['dining', [-1.5, 1.6, 4.2], [-.11, 1.6, 4.66]],
  kettle: ['kitchen', [-3.6, 1.6, 4.5], [-3.42, 1.2, 5.3]], sink: ['kitchen', [-4, 1.7, 2.6], [-4.85, 1.15, 2.81]], fridge: ['kitchen', [-3.2, 1.45, .9], [-4.2, 1.2, .55]], broom: ['kitchen', [-3.9, 1.4, 4.2], [-4.88, 1.3, 4.78]],
  shell: ['hall', [-6.7, 1.35, -.45], [-7.33, .92, -.39]], scroll: ['hall', [-5.9, 1.5, -.3], [-5.86, 1.45, -1.5], 42], print: ['hall', [-6.4, 1.8, -.4], [-7.51, 1.86, -.38], 36], robe: ['hall', [-6.2, 1.5, -.7], [-5.86, 1.35, .44]], laundry: ['hall', [-6, 1.2, -.6], [-5.5, .42, -1.3]],
  bath: ['bathroom', [-9.3, 1.5, -.4], [-10.4, .5, -.72]], towel: ['bathroom', [-9.3, 1.4, -.4], [-9.2, 1.2, -1.43]], washlet: ['bathroom', [-9, 1.3, -1], [-9.5, .72, .1]], scents: ['bathroom', [-10.1, 1.7, -.4], [-10.84, 1.62, -.2], 40],
  globe: ['office', [-8.7, 1.45, 2.7], [-9.33, 1.07, 3.1]], forest: ['office', [-7.8, 1.5, 3.6], [-9.44, 1.5, 3.95]], letter: ['office', [-8.5, 1.55, 3.2], [-9, .92, 3.56]], fort: ['office', [-7.4, 1.4, 3.6], [-8.33, .6, 2.42]],
  bed: ['bedroom', [-6, 1.7, -2.9], [-7.95, .8, -4.2]], portrait: ['bedroom', [-8.6, 1.3, -5.6], [-9.21, 1.0, -6.14]], clock: ['bedroom', [-8.4, 1.2, -5.4], [-8.93, .88, -5.86], 40], closet: ['bedroom', [-6.8, 1.5, -3.2], [-5.95, 1.35, -2.14]],
  pots: ['shell', [8, 1.1, 3.6], [6.9, .45, 2.75], 42], chime: ['shell', [8.5, 1.7, 2.1], [7.51, 1.95, 2.85]], bench: ['shell', [8.7, 1.2, -.1], [6.97, .5, -.62]], porch: ['shell', [8.3, 1.6, 1.6], [6.65, 1.78, .72], 44], door: ['shell', [10.4, 1.3, 1.4], [6.6, 1.4, 1.4]], home: ['shell', [24, 2.4, 12], [0, 1.5, 0], 40],
  rocks: ['shell', [9, 1.5, 3], [40, 4, -30]], sand: ['shell', [9, 1.5, 3], [40, 1.2, 18]], tree: ['shell', [-2, 1.9, 8], [-6, 2, 14], 40] };

// ==== what belongs to what. s picture, k what they may have done there, c caption, d the caption when it was done ('' any way, or by choice), t lines (a line may be { him, her }), done: lines for when it was done, by: how a look at it moves them
// {o} is the other one's name. p: the other one, and Pearl, as they stand there now; head: the light of a feeling they took in; if: only then
const MEM = {
  anger: [
    { s: 'pillow', k: 'living:pillow', c: 'The cushion', d: { throw: 'The cushion that flew' }, t: ['Square, soft, and it never holds a grudge. If something has to fly, let it be this.'], done: { throw: ['It flew well. Nobody was hurt, and something got said.'] }, by: 'a-6 g2' },
    { s: 'synth', k: 'living:synth', c: 'A very loud sound', d: { wild: 'What you played' }, t: ['There is a very loud sound in there. It has your name on it.'], done: { wild: ['It wasn’t music. It was better than that: it was true.'] }, by: 'a-5 m3' },
    { s: 'tramp', k: 'movement:trampoline', c: 'The trampoline', d: { '': 'Up, down, up' }, t: ['Some things don’t want to be understood. They want to be jumped.'], done: { '': ['Even fury gets out of breath after a while. Yours lasted nine jumps.'] }, by: 'a-6' },
    { s: 'stove', k: 'living:stove', c: 'A fire with a door', t: ['The heat was never the problem. It only wanted a door, and somebody who stays with it.'], by: 'a-5 g3' },
    { s: 'broom', k: 'kitchen:sweep', c: 'Who swept last?', d: { me: 'You swept. Again.' }, t: ['You both know who swept last. Neither of you is going to bring it up.'], done: { me: ['Small resentments live in corners. So does a surprising amount of rice.'] }, by: 'a-4 e2' },
    { s: 'sink', k: 'kitchen:sink', c: 'The sink', t: ['Warm water, two busy hands, and nobody asking what’s wrong. Half of all peace talks happen here.'], by: 'a-5' },
    { s: 'door', c: 'A door nobody slammed', t: ['You were this close. Then you closed it like a person, and went for a walk.'], by: 'a-4 m3' },
    { s: 'rocks', c: 'Plenty of room', t: ['You can shout out there as loud as you like. The rocks have heard worse, and told nobody.'], by: 'a-6 f-2' },
    { s: 'recliner', k: 'living:recliner', c: 'The big black chair', t: ['It has held worse moods than this one, and it still leans back.'], by: 'a-5' },
    { s: 'laundry', k: 'hall:laundry', c: 'One sock', d: { search: 'The sock hunt' }, t: ['It was never about the sock.'], done: { search: ['It was never about the sock. Though it would be nice to have the sock.'] }, by: 'a-4 e2' },
    { p: 'other', t: ['You can be angry at somebody and still know exactly how they take their tea.', { him: 'They don’t have to have done something wrong for you to be angry. You can just say, “I’m angry, and I’m here.”', her: 'You can say it with a loud voice and an open hand. {o} can take it.' }], by: 'a-6 g5' },
    { p: 'pearl', t: ['Pearl was furious at the wind this morning. It lasted four seconds. Then: breakfast.'], by: 'a-5 g3' }],
  sadness: [
    { s: 'letter', k: 'office:letter', c: 'A letter nobody wrote yet', d: { '': 'The letter you wrote' }, t: ['Somebody should have said it. You could still put it on paper, only for you.'], done: { '': ['You wrote it down, and it didn’t break you. It only got a place to be.'] }, by: 's-6 g3' },
    { s: 'closet', k: 'bedroom:closet', c: 'The closet', t: ['Sleeves remember more than they say. One of these was cried on once. It dried.'], by: 's-4 g2' },
    { s: 'aerial', k: 'movement:silk', c: 'Something that holds', d: { rest: 'Where you hung and rested' }, t: ['You can put your whole weight on it. That’s what it’s for.'], done: { rest: ['For a minute, nothing had to be carried. You were.'] }, by: 's-5 f-3' },
    { s: 'bed', k: 'bedroom:bed', c: 'The bed', t: ['Nobody has to be brave lying down.'], by: 's-4 f-3' },
    { s: 'robe', k: 'hall:robe', c: 'The robe', d: { '': 'The robe you hugged' }, t: ['An empty robe. You know whose arms you’d like in it.'], done: { '': ['It hugged back, a little. That counts.'] }, by: 's-4 g3' },
    { s: 'uke', k: 'living:uke', c: 'The ukulele', t: ['Even its happy songs sound a little far away. Let them.'], by: 's-4 g2' },
    { s: 'bath', k: 'bathroom:bath', c: 'Warm water', t: ['The best place in the house to cry. The water is already wet.'], by: 's-5 a-2' },
    { s: 'candle', k: 'dining:candle', c: 'The candle', d: { release: 'What you let go of', love: 'For somebody you love' }, t: ['For whoever isn’t here. It doesn’t need to be a big flame.'], done: { release: ['You let it go, and it didn’t go far. That’s all right. It can come and visit.'], love: ['You thought of a name. It’s still warm in there.'] }, by: 's-5 g4' },
    { s: 'sand', c: 'The long view', t: ['All of this used to be a sea. It must have hated to leave. Look what it left behind.'], by: 's-4 m3' },
    { s: 'print', c: 'The pink picture', t: ['Somebody nearly fades away in it, and it’s the softest thing on the wall.'], by: 's-4' },
    { p: 'other', t: ['They’ve seen you cry, and they stayed for breakfast.', { him: 'You don’t have to fix it, and you don’t have to be fixed. Sitting next to {o} is enough.', her: 'When it’s heavy, {o} gets very quiet and very close. That’s the whole method, and it works.' }], by: 's-6 g5' },
    { p: 'pearl', t: ['Pearl never asks what’s wrong. Pearl just leans.'], by: 's-7 g4' }],
  fear: [
    { s: 'shell', k: 'hall:shell', c: 'The sea shell', d: { worry: 'It has your worry' }, t: ['Whisper one into it. It has listened to a whole ocean worrying.'], done: { worry: ['It still has yours. It hasn’t told a soul.'] }, by: 'f-7' },
    { s: 'porch', k: 'living:porchlight', c: 'The porch light', d: { on: 'The porch light, on' }, t: ['One small lamp, and the whole night has to walk around it.'], done: { on: ['It’s on. Whoever is out there can find the way in. You, too.'] }, by: 'f-6 g2' },
    { s: 'fort', k: 'office:fort', c: 'A fort, still folded', d: { inside: 'The fort' }, t: ['Four mattresses, no instructions. Every safe place starts out as a pile.'], done: { '': ['Nobody has ever been got inside a fort. You can look it up.'] }, by: 'f-6 g2' },
    { s: 'closet', k: 'bedroom:closet', c: 'The back of the closet', t: ['You went and looked. It was coats.'], by: 'f-6 m2' },
    { s: 'bowls', k: 'living:bowls', c: 'The singing bowl', t: ['Listen until the sound is gone. While you’re listening, nothing else can happen.'], by: 'f-5 a-2' },
    { s: 'candle', k: 'dining:candle', c: 'One candle', t: ['It turns out the dark was never as big as it said.'], by: 'f-5' },
    { s: 'rocks', c: 'The big rocks', t: ['They’ve been about to fall for a million years. Any day now.'], by: 'f-5 m2' },
    { s: 'bed', k: 'bedroom:bed', c: 'Under the blanket', t: ['The oldest armor there is. It still works on almost everything.'], by: 'f-4 s-2' },
    { s: 'clock', k: 'bedroom:clock', c: 'Four in the morning', t: ['Everything is bigger at four. By nine it has to fit into a coffee cup.'], by: 'f-4' },
    { s: 'door', c: 'The front door', t: ['It opens from the inside. It always has.'], by: 'f-4 m3' },
    { p: 'other', t: ['They’re scared sometimes, too. You take turns.', { him: 'You’d like to be the one who’s never afraid. {o} would rather have you.', her: 'You hold a hand in the dark, and nobody remembers who reached first. Ask {o}.' }], by: 'f-6 g5' },
    { p: 'pearl', t: ['Pearl once fought a paper bag, and won. It was a close thing.'], by: 'f-5 g3' }],
  embarrassment: [
    { s: 'washlet', k: 'bathroom:washlet', c: 'The throne', d: { '': 'You said hello to it' }, t: ['It lifts its lid for everybody. Don’t read anything into it.'], done: { '': ['It greeted you. You greeted it. These things happen in good families.'] }, by: 'e-6' },
    { s: 'dancer', k: 'movement:dancer', c: 'The red dancer', d: { ask: 'You asked for a dance' }, t: ['Arms out, knees out, and not one apology.'], done: { '': ['You danced, and it was not cool. It was wonderful, which is something else.'] }, by: 'e-6 m3' },
    { s: 'laundry', k: 'hall:laundry', c: 'The laundry', d: { ignore: 'What you walked past' }, t: ['Everybody has a basket like this. Nobody puts it in the photos.'], done: { ignore: ['You walked past it. It saw you. It’s fine, it’s only laundry.'] }, by: 'e-5' },
    { s: 'fridge', k: 'kitchen:fridge', c: 'The fridge, again', t: ['You opened it, looked, closed it, and opened it once more, as if something might have changed in there.'], by: 'e-4 g2' },
    { s: 'clock', k: 'bedroom:clock', c: 'Five more minutes', d: { snooze: 'Your five more minutes' }, t: ['You said five minutes. The clock has counted them. All forty.'], by: 'e-4' },
    { s: 'craft', k: 'living:craft', c: 'Half a garland', d: { unfinished: 'Left unfinished' }, t: ['Half a garland is still a garland. It’s just an honest one.'], by: 'e-5 m3' },
    { s: 'synth', k: 'living:synth', c: 'The wrong note', t: ['It was very wrong and very loud, and the house is still standing.'], by: 'e-4 a-2' },
    { s: 'towel', k: 'bathroom:towel', c: 'The towels', t: ['A little crooked. No visitor has ever called the police.'], by: 'e-4 f-2' },
    { s: 'drawing', k: 'dining:drawing', c: 'The empty sheet', d: { '': 'What you drew' }, t: ['It isn’t judging you. It’s paper.'], done: { '': ['One eye came out bigger than the other. That’s the one with the most life in it.'] }, by: 'e-5 m3' },
    { p: 'other', t: ['They know the story you hope nobody tells. It’s their favorite.', { him: 'You turned red, and {o} looked at you as if somebody had switched on a lamp.', her: 'You tripped over nothing and bowed. {o} has been telling it wrong ever since, on purpose.' }], by: 'e-7 g4' },
    { p: 'pearl', t: ['Pearl fell off the couch asleep, stood up, and walked away as if that had been the plan.'], by: 'e-6 g2' }],
  manifestation: [
    { s: 'globe', k: 'office:globe', c: 'A moon with a switch', d: { on: 'The moon you lit' }, t: ['Some wishes really are that easy: a small moon, a switch, a finger.'], done: { on: ['You wanted a moon, so there’s a moon. Remember that one, for the bigger things.'] }, by: 'm6' },
    { s: 'forest', k: 'office:forest', c: 'A forest, indoors', t: ['Somebody wanted a forest here. In a desert. In an office. And look.'], by: 'm6 f-2' },
    { s: 'home', c: 'The house, from out there', t: ['Before it was a house, it was two people saying: what if.'], by: 'm6 g3' },
    { s: 'pots', k: 'porch:pots', c: 'The agave', d: { '': 'What you watered' }, t: ['It has been planning its one flower for years. Nobody calls it slow.'], by: 'm5 g2' },
    { s: 'cards', k: 'living:cards', c: 'The cards', d: { '': 'The card you drew' }, t: ['They don’t know the future. They only ask you what you’d like it to be.'], by: 'm5' },
    { s: 'craft', k: 'living:craft', c: 'A box of bits', d: { '': 'The garland you made' }, t: ['It’s all there already. It’s only not in the right order yet.'], done: { '': ['It was a box of bits. Then you sat down on the floor with it.'] }, by: 'm6' },
    { s: 'strings', c: 'Thread and patience', t: ['Every line up there was one small decision. Nobody ever sees the moment when it turns into a figure.'], by: 'm5' },
    { s: 'kettle', k: 'kitchen:cook', c: 'Something in the pan', t: ['First a thought, then onions, then dinner. All of it works like that.'], by: 'm5 g2' },
    { s: 'scroll', k: 'hall:scroll', c: 'The scroll', d: { '': 'What you sang' }, t: ['Say it out loud. Then do the next small thing.'], by: 'm5' },
    { s: 'books', k: 'movement:books', c: 'The rainbow shelf', t: ['Every one of these was an empty page and somebody who was nervous.'], by: 'm5 e-2' },
    { s: 'string', if: G => (G.state.story?.hung?.length ?? 0) > 0, c: G => ({ 1: 'One light of nine', 9: 'All nine lights' })[G.state.story.hung.length] ?? `${['', '', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight'][G.state.story.hung.length]} lights of nine`, t: ['You didn’t find these. You made them, out of something you’d been running from.'], by: 'm7 g3' },
    { p: 'other', t: ['They believe in it on the days you can’t. You do the same for them.', { him: 'You said it out loud once, half joking. {o} wrote it down.', her: 'You saw it before there was anything to see. {o} went and got the ladder.' }], by: 'm6 g4' },
    { p: 'pearl', t: ['Pearl sat in front of the cupboard and thought of a biscuit, very hard. Pearl’s record is excellent.'], by: 'm6 g2' }],
  gratitude: [
    { s: 'feel', k: 'living:feel', c: 'The sign', t: ['One word, over the fire. It has been right every single day.'], by: 'g5' },
    { s: 'portrait', k: 'bedroom:drawing', c: 'The two of you, in pencil', t: ['Somebody looked at you both for a long time to be able to draw that.'], by: 'g7' },
    { s: 'bench', k: 'porch:bench', c: 'The bench', d: { '': 'Where you sat' }, t: ['Exactly two people wide. Nobody ever measured.'], by: 'g5 a-2' },
    { s: 'tea', k: 'dining:tea', c: 'Two cups', t: ['One of them is always yours.'], by: 'g6' },
    { s: 'couch', k: 'living:couch', c: 'The orange couch', d: { '': 'Where you leaned' }, t: ['It’s the loudest color in the house and the quietest place.'], by: 'g5 a-2' },
    { s: 'flowers', k: 'dining:flowers', c: 'The flowers', d: { gift: 'The flower you gave' }, t: ['Somebody put them there so that you’d walk past.'], done: { gift: ['You gave one away, and the vase looks fuller. Nobody can explain it.'] }, by: 'g5 s-2' },
    { s: 'tree', k: 'outside:tree', c: 'The Joshua trees', d: { '': 'The tree you stood with' }, t: ['Arms up since long before the road. They haven’t found a reason to put them down.'], by: 'g6 m2' },
    { s: 'chime', k: 'porch:chime', c: 'The wind chime', t: ['The wind has played it all day and asked for nothing.'], by: 'g5' },
    { s: 'fridge', k: 'kitchen:fridge', c: 'The rainbow on the fridge', t: ['The best gallery in the house. You can keep milk in it, too.'], by: 'g5' },
    { s: 'silk', k: 'dining:silk', c: 'The silk', t: ['All that color, and it only ever wanted a wall and somebody to look up.'], by: 'g5' },
    { s: 'rooster', c: 'The rooster', t: ['A portrait of somebody who’s glad about every single morning, loudly.'], by: 'g5 m2' },
    { s: 'lapharp', k: 'living:lapharp', c: 'The little harp', t: ['It sounds beautiful even if you only fall over it.'], by: 'g4 f-2' },
    { p: 'other', t: ['Out of all the deserts and all the doors. This one, and this face.', { him: 'You could list a hundred reasons. The laugh is the first eleven.', her: 'Somebody who carries the heavy bags and the quiet days. You noticed. Say it sometimes.' }], by: 'g8 s-3' },
    { p: 'pearl', t: ['White, curly, and beside itself with joy every time you come back from the kitchen.'], by: 'g8' }] };
// the light of a head that was healed, over the stove, belongs to its feelings
const HEADS = { rage: ['Cinderjaw’s light', 'It used to roar. Now it keeps the stove company.'], grief: ['Old Rain’s light', 'It never wanted to go away. It wanted to be let in out of the rain.'], numb: ['The Hush’s light', 'First you felt nothing. Then your toes. Then this.'], fear: ['The Lookout’s light', 'It still watches the horizon. It just doesn’t shout any more.'], control: ['The Stringkeeper’s light', 'It let go of one end. The house didn’t fall down.'], shame: ['The Hider’s light', 'It came out from behind all those hands. Good face, too.'], unworthy: ['The Heavy Crown’s light', 'It put down the crown, and nobody liked it any less.'], jealousy: ['The Sidelong’s light', 'It was only longing, looking in the wrong direction.'], abandon: ['The Little Lantern’s light', 'It waited such a long time. Somebody came. It was you.'] };
// what was done last, where nothing in MEM has a word for it
const DEED = { 'living:sloth': 'craft', 'living:lapharp': 'lapharp', 'living:cabinet': 'cabinet', 'movement:lamp': 'lamp', 'movement:mat': 'mat', 'dining:fan': 'fan', 'kitchen:tea': 'kettle', 'kitchen:eat': 'kettle', 'office:nap': 'fort', 'office:spin': 'letter', 'office:futons': 'fort', 'bathroom:scent': 'scents', 'bedroom:mirror': 'portrait', 'dining:tea-ask': 'tea', 'dog:pet': 'pearl', 'dog:play': 'pearl', 'dog:water': 'pearl', 'dog:advice': 'pearl' };
const AFTER = ['That was only a moment ago, and it’s still moving in you a little.', 'A small thing. Small things are what days are made of.', 'You did that. It’s still warm.'];

const FEEL = {
  anger: { hi: ['Come in. You’re allowed to be hot in here.', 'Something matters to you. That’s all this is.', 'No need to be nice in this room.'], ask: ['What wasn’t fair?', 'What do you want to say no to?'] },
  sadness: { hi: ['Sit down. There’s no hurry in here.', 'You don’t have to cheer anybody up.', 'Something was loved. This is it, still warm.'], ask: ['What do you miss?', 'What would you like to cry about, if there were time?'] },
  fear: { hi: ['You came to look. That was the brave part.', 'It only wants to keep you safe. It isn’t very good at it, but it tries.', 'You can stay by the door, if you like. The door is open.'], ask: ['What are you afraid might happen?', 'What would help you feel a little safer?'] },
  embarrassment: { hi: ['Everybody goes red in here. It’s the light.', 'Nobody is laughing. If they were, you could join in.', 'Come as you are. Bring that part, too.'], ask: ['What do you hope nobody saw?', 'What would you tell a friend it had happened to?'] },
  manifestation: { hi: ['And what if it goes well?', 'Something would like to exist, and it asked you.', 'You can want it quietly. It hears you.'], ask: ['What do you want to see come true?', 'What’s the next small thing?'] },
  gratitude: { hi: ['Nothing to do here but notice.', 'So much of it was simply given.', 'You already have this.'], ask: ['Who, or what, comes to mind?', 'What was good today, even if it was small?'] } };
const LOUD = ['quiet', 'a little', 'there', 'strong', 'very strong'];   // one ladder for all six, a step for each fifth of the bar
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

const css = `
#mind{position:fixed;inset:0;z-index:3;display:none;overflow:hidden;outline:none;touch-action:none;color:#fff6ea;font:500 17px/1.32 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #1206049c,0 0 14px #120604b8;transition:opacity .45s}
#mind.on{display:block}
#mind.dark{opacity:0}
#mind *{touch-action:none}
#mind>*{position:absolute;margin:0}
#mind button{font:inherit;color:inherit;text-shadow:inherit;letter-spacing:inherit;border:0;background:none;padding:0;cursor:pointer}
#mind button:focus{outline:none}
#mind button:focus-visible{outline:2px solid #ffd9a0;outline-offset:2px;border-radius:4px}
#mind .go{transition:opacity .38s,transform .55s cubic-bezier(.3,.1,.3,1)}
#mind .go.off{opacity:0!important;pointer-events:none;visibility:hidden;transition:opacity .3s,transform .5s,visibility 0s .3s}
#mind .go.off.up{transform:translateY(-34px)}#mind .go.off.dn{transform:translateY(34px)}
#mind .who{font-size:0.882em;color:#ffd9a0;opacity:.86}
#mind .name{font-size:1.588em;line-height:1.15;font-weight:500}
#mind .row{display:flex;justify-content:space-between;align-items:baseline;text-align:left;padding:3px 0 0}
#mind .row i{font-style:normal;font-size:0.853em;opacity:.74}
#mind .hi{font-size:1.029em;text-wrap:balance}
#mind .m{display:grid;justify-items:center;align-content:end;text-align:center;font-size:0.853em;line-height:1.16;transition:opacity .5s}
#mind .m span{display:block;width:calc(100% + 26px);margin:0 -13px;min-height:2.32em;text-wrap:balance;transform:translateY(calc(100% + 1px))}
#mind .m.off,#mind.look .m{opacity:0;pointer-events:none}
#mind .open b{display:block;font-weight:500;font-size:1.176em;color:#ffd9a0;margin-bottom:6px}
#mind .open{text-align:center;text-wrap:balance;font-size:1.059em}
#mind .veil{inset:0;width:100%;height:100%}
#mind .help{font-size:0.882em;opacity:.84;text-align:center}
#mind .foot{display:flex;gap:10px;justify-content:center}
#mind .foot button,#mind .back{white-space:nowrap;min-height:44px;padding:8px 18px;border-radius:4px;background:#1a100a8c;transition:background .15s}
#mind .foot .talk{background:#b4541ec4}
#mind .foot button:active,#mind .back:active{background:#c9672b}
@media (hover:hover){#mind .foot button:hover,#mind .back:hover{background:#b4541ed9}#mind .foot .talk:hover{background:#c9672b}}
#mind .kept{display:flex;align-items:center;justify-content:center;gap:8px;min-height:44px;font-size:0.912em}
#mind .kept q{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-style:italic}
#mind .kept i{flex:none;font-style:normal;opacity:.7;font-size:0.824em}
#mind .words{overflow-y:auto;overscroll-behavior:contain;touch-action:pan-y;-webkit-overflow-scrolling:touch;-webkit-mask:linear-gradient(#0000,#000 14px,#000 calc(100% - 18px),#0000);mask:linear-gradient(#0000,#000 14px,#000 calc(100% - 18px),#0000);padding:12px 0 18px;box-sizing:border-box}
#mind .words *{touch-action:pan-y}
#mind .words p{display:flex;align-items:center;gap:12px;margin:0 0 6px;transition:opacity .9s,transform 1.1s}
#mind .words p.gone{opacity:0;transform:translateY(-26px)}
#mind .words span{flex:1;min-width:0;overflow-wrap:anywhere;font-style:italic}
#mind .words small{display:block;font-style:normal;font-size:0.794em;opacity:.68}
#mind .words button{flex:none;min-height:44px;padding:0 12px;font-size:0.882em;color:#ffd9a0}
#mind .lid{left:50%;width:56px;height:56px;margin-left:-28px;display:grid;place-items:center}
#mind .lid svg{width:40px;height:24px;fill:none;stroke:#ffd9a0;stroke-width:1.6;stroke-linecap:round}
@media (prefers-reduced-motion:reduce){#mind .go,#mind .go.off,#mind .words p{transition:opacity .2s;transform:none!important}}`;

// ==== the two shaders. Both work with the numbers the screen shows, so the small dark picture keeps its fine steps
const HASH = 'float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}';
const LIGHTS = `precision highp float;varying vec2 vUv;uniform float uT,uB,uS,uE,uK,uA,uW[7];uniform vec2 uR;uniform vec3 uC;
${HASH}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1.,0.)),f.x),mix(h(i+vec2(0.,1.)),h(i+vec2(1.,1.)),f.x),f.y);}
float f(vec2 p){return n(p)*.56+n(p*2.07+7.3)*.29+n(p*4.31+3.1)*.15;}
void main(){vec2 p=(vUv-.5)*uR,q=p+vec2(0.,-uS);float r=length(p),t=uT;
 float a=f(q*1.5+vec2(t*.050,-t*.034)),b=f(q*2.1+a*1.7+vec2(-t*.042,t*.058)),v=b*.62+a*.55;
 // the sun on the lids: deep red, lighter towards where it stands
 vec3 c=mix(vec3(.050,.014,.008),vec3(.225,.066,.022),smoothstep(.30,.86,v));vec2 s=p-vec2(.42,.62)*uR*.5;c+=vec3(.27,.090,.028)*exp(-dot(s,s)*1.25)*(.62+.38*a+.10*uB);
 vec3 C=uC,D=mix(uC,vec3(1.,.90,.72),.45);float l=0.,k=0.,w;vec2 z=p/max(r,.02);
 if((w=uW[0])>.004){float g=log(r+.16),m=sin(9.*g-t*.21+3.2*a)*sin(3.*atan(p.y,p.x)+4.*b+t*.13);m*=smoothstep(.04,.42,r);l+=w*(.34*smoothstep(.20,.95,m)+.34*pow(smoothstep(.36,.80,b),2.));k+=w*.10*smoothstep(.55,.98,m);}
 if((w=uW[1])>.004){float u=f(vec2(q.x*2.7+.5*sin(q.y*2.+t*.7),q.y*1.25-t*.62)),e=1.-abs(2.*u-1.),y=smoothstep(1.05,-.85,p.y/uR.y*2.);l+=w*(.62*pow(e,4.)*y+.34*y*y*smoothstep(.4,.8,b));k+=w*.42*pow(e,16.)*y*y*(.6+.4*sin(t*1.9+a*9.));}
 if((w=uW[2])>.004){float u=f(vec2(q.x*2.4+.30*sin(q.y*1.7+t*.16),q.y*.42+t*.085)),y=smoothstep(1.,-1.,p.y/uR.y*2.);float e=smoothstep(.40,.74,u);l+=w*(.44*e*(.4+.6*y)+.17*y);k+=w*.13*pow(1.-abs(2.*u-1.),10.)*(.4+.6*y);l+=w*.12*y*smoothstep(.3,1.,sin((p.y+.05*a)*30.+t*.5+7.*b));}
 if((w=uW[3])>.004){float g=log(r+.05),j=n(z*3.+vec2(t*1.6,g*3.)),m=sin(15.*g+t*.9+2.6*j+5.*a);l+=w*(.40*pow(.5+.5*m,5.)*smoothstep(.10,.60,r)+.16*smoothstep(.2,.9,r));k+=w*.20*pow(.5+.5*m,18.)*smoothstep(.16,.7,r)*(.6+.4*n(vec2(t*7.,g*2.)));c*=1.-.45*w*smoothstep(.55,.0,r);}
 if((w=uW[4])>.004){vec2 e=vec2(abs(p.x)-.40,p.y*.92+.04+.03*sin(t*.9));e+=.10*vec2(a-.5,b-.5);float m=exp(-dot(e,e)*(5.6-1.4*uB));l+=w*(.60*m+.20*smoothstep(.35,.8,v));k+=w*.13*m*m;}
 if((w=uW[5])>.004){float g=log(r+.10),m=pow(.5+.5*sin(6.*atan(p.y,p.x)+4.4*g-t*.20+1.4*a),4.),e=0.;vec2 u=q*5.2+vec2(.4*sin(t*.2+q.y*3.),-t*.24),i=floor(u);float o=h(i+3.7);u=fract(u)-.5-.3*vec2(o-.5,h(i)-.5);e=step(.52,o)*smoothstep(.13,.0,length(u))*(.45+.55*sin(t*(.6+o)+o*40.));l+=w*(.34*m*exp(-r*1.1)+.26*exp(-r*r*3.4)*(.8+.3*uB)+.10*b);k+=w*(.55*max(e,0.)+.16*exp(-r*r*9.));}
 if((w=uW[6])>.004){float m=.5+.5*sin(10.5*r-t*.62+1.6*a),e=smoothstep(.46,.80,f(q*2.6+vec2(t*.03,.04*t)));l+=w*(.22*m*m*exp(-r*.9)+.30*e*(.55+.45*a)+.12*exp(-r*r*2.));k+=w*(.20*pow(e,3.)+.06*m*m*m*exp(-r*1.4));}
 float g=(.72+.36*uE)*(.88+.17*uB);c=mix(c,c*.30+dot(c,vec3(.62,.30,.08))*(C*1.05+.10),uA);c+=C*l*g*.74+D*k*g*.72;c*=1.-.42*smoothstep(.45,1.25,r/length(uR*.5)*1.1);
 c=c/(1.+.34*max(c.r,max(c.g,c.b)));gl_FragColor=vec4(c*uK+(h(gl_FragCoord.xy+fract(t)*71.)-.5)*.011,1.);}`;
const QUAD = `precision highp float;varying vec2 vUv;uniform sampler2D tP;uniform float uM,uK,uT,uP,uL,uN,uX,uH,uQ;uniform vec2 uZ;uniform vec3 uC;${HASH}
float tri(float x){return abs(fract(x*.15915+.25)*4.-2.)-1.;}
void main(){if(uM<.5){gl_FragColor=vec4(texture2D(tP,vec2(vUv.x,1.-vUv.y)).rgb+(h(gl_FragCoord.xy)-.5)*.006,1.);return;}
 if(uM<1.5){vec2 p=vUv*2.-1.;float g=atan(p.y,p.x),r=pow(pow(abs(p.x),2.6)+pow(abs(p.y),2.6),.3846),e=.030*sin(3.*g+uT*.7+uP)+.022*sin(5.*g-uT*.9+uP*2.)+uN*.05*sin(uX*g+uT*1.7);float A=smoothstep(.985,.66,r+e);
  vec2 u=vUv+.0035*vec2(sin(vUv.y*11.+uT*.8+uP),sin(vUv.x*9.-uT*.7));u=clamp(mix(vec2(.5),u,uL),.004,.996);vec3 c=texture2D(tP,vec2(u.x,1.-u.y)*uH).rgb;c=mix(c,c*(.60+.62*uC),.34)*(1.-.30*smoothstep(.35,1.,r));float o=exp(-pow(max(0.,r+e-.80)*6.5,2.))*.30;gl_FragColor=vec4(mix(uC*.8,c,A),max(A,o)*uK);return;}
 vec2 q=vUv*uZ;float y=q.y-uZ.y*.5,x=(q.x-14.)/(uZ.x-28.),E=smoothstep(0.,.06,x),s=mix(sin(6.2832*uN*x-uP),tri(6.2832*uN*x-uP),uQ),y0=E*uH*(s*.8+.35*sin(6.2832*uN*.43*x+uP*.7+1.));
 float w=(uZ.x-28.),X=uL*w,px=q.x-14.,on=smoothstep(X+.8,X-.8,px)*step(-1.5,px),d=abs(y-y0*smoothstep(X+2.,X-26.,px)),dx=max(px-X,-px),b=length(vec2(max(dx,0.),max(d-2.6,0.))),core=smoothstep(1.9,.5,b),gl=exp(-b*b*.030)*.42+exp(-b*.42)*.34;
 float line=smoothstep(1.,.3,abs(y))*step(0.,px)*step(px,w)*.30,m=smoothstep(1.1,.4,abs(px-uX*w))*smoothstep(8.,7.,abs(y))*.72;vec3 c=mix(uC,vec3(1.,.95,.84),core*(.30+.30*smoothstep(X-22.,X,px)));float A=max(max(core,gl*(.8+.2*sin(uT*1.1))),max(line,m));gl_FragColor=vec4(mix(vec3(1.,.93,.80),c,clamp((core+gl)/max(A,.001),0.,1.)),A*uK);}`;
const FULL = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy*2.,0.,1.);}', FLAT = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}';

export default function (G) {
  const { ui, input, renderer: R, cam } = G, H = G.house, HOME = H.HOME, F = G.feel, still = !!G.still, C = G.c, views = G.world.views, S = G.state ??= { did: {}, healed: [] }, V = () => new THREE.Vector3(), v0 = V(), v1 = V(), v2 = V();
  const word = (l, me = G.me) => (typeof l === 'string' ? l : l[me.id]).replaceAll('{o}', G.other.name), pick = L => L[floor(random() * L.length)], KEY = { a: 'anger', s: 'sadness', f: 'fear', e: 'embarrassment', m: 'manifestation', g: 'gratitude' };
  const parse = t => Object.fromEntries((t ?? '').split(' ').filter(Boolean).map(q => [KEY[q[0]], +q.slice(1) / 100])), T = () => S.story?.t ?? {}, clock = () => S.story?.clock ?? G.time, had = k => k && (T()[k] !== undefined || S.did?.[k] !== undefined), last = k => S.did?.[k]?.last ?? null;

  // ==== the memories of a feeling
  const pearl = () => { const d = G.dog; return d?.pos && G.scene.getObjectByName('dog') ? d : null; };
  // the rooms whose pictures are on the chip: with a head about, a phone has put away those of the rooms that can't be seen from here
  const there = part => { if (!H.parts[part] || H.missing?.includes(part)) return false; if (!LITE || !(G.demons?.current || G.demons?.coming) || part === 'shell') return true; const { ids, seen } = H.near(G.me.pos.x, G.me.pos.z); return ids.slice(0, max(1, seen)).includes(part); };
  const shown = s => s === 'other' ? !!G.other : s === 'pearl' ? !!pearl() : s === 'head' ? !!G.demons?.current?.object : !!SHOTS[s] && there(SHOTS[s][0]);
  const make = (id, m) => { const done = had(m.k), ch = last(m.k), c = done && m.d ? m.d[ch] ?? m.d[''] ?? m.c : m.c, t = done && m.done ? m.done[ch] ?? m.done[''] ?? m.t : m.t; return { id: `${id}:${m.p ?? m.s}`, shot: m.p ?? m.s, key: m.k, done, caption: m.p === 'other' ? G.other.name : m.p === 'pearl' ? 'Pearl' : word(typeof c === 'function' ? c(G) : c), say: word(pick(t)), by: parse(m.by) }; };
  const memories = (id, n = 5) => {
    if (id === 'mind') return onMind(n); const L = [], now = clock(), at = S.healed ?? []; for (const h of F.heads(id)) if (at.includes(h) && HEADS[h]) L.push({ q: 4 + random(), m: { id: `${id}:${h}`, shot: 'string', head: h, caption: HEADS[h][0], say: HEADS[h][1], by: F.by[id].up ? { [id]: .07 } : { [id]: -.07, gratitude: .04 } } });
    for (const m of MEM[id] ?? []) { if (m.if && !m.if(G)) continue; let q = random() * 2; if (m.p) q += m.p === 'other' ? 5 : ['sadness', 'gratitude'].includes(id) ? .9 : -.1; else if (had(m.k)) { const ch = last(m.k), d = F.of?.(m.k, ch) ?? {}; q += 2.2 + 6 * abs(d[id] ?? 0) + 2.5 * exp(-max(0, now - (T()[m.k] ?? now - 400)) / 240) + (m.done?.[ch] || m.d?.[ch] ? 1.2 : 0); } if ((seenLast[id] ?? []).includes(m.p ?? m.s) && !had(m.k) && m.p !== 'other') q -= 1.4; L.push({ q, m: make(id, m) }); }
    const used = new Set(), out = []; for (const { m } of L.sort((a, b) => b.q - a.q)) { if (out.length >= n) break; if (used.has(m.shot) || !shown(m.shot)) continue; used.add(m.shot); out.push(m); } seenLast[id] = out.map(m => m.shot); return out; };
  const seenLast = {}, find = k => { for (const id in MEM) for (const m of MEM[id]) if (m.k === k) return [id, m]; return null; };
  // two or three things that are on the mind now: a head that waits, the last deed, a letter, Pearl, the other one
  function onMind(n = 3) {
    const L = [], t = T(), done = Object.keys(t).filter(k => !k.includes('=') && /^\w+:/.test(k) && !k.startsWith('room:')).sort((a, b) => t[b] - t[a]), d = G.demons?.current;
    if (d && !d.friend && d.state === 'drift') L.push({ id: 'mind:head', shot: 'head', caption: 'Somebody is waiting', say: 'It can wait. It has waited for years. When you open your eyes, it will still be there, and so will you.', by: { fear: -.04 } });
    for (const k of done) { const f = find(k), s = f?.[1].s ?? DEED[k]; if (!s || L.some(q => q.shot === s) || !shown(s)) continue; const m = f ? make(f[0], f[1]) : { shot: s, caption: s === 'pearl' ? 'Pearl' : 'A moment ago', say: pick(AFTER), by: { gratitude: .03 } }; L.push({ ...m, id: 'mind:' + s, say: f && m.done ? m.say : pick(AFTER) }); if (L.length >= 1 + !!(d && !d.friend)) break; }
    if (had('office:letter') && shown('letter') && !L.some(q => q.shot === 'letter')) L.push({ ...make('sadness', MEM.sadness[0]), id: 'mind:letter' });
    if (shown('other')) L.push({ id: 'mind:other', shot: 'other', caption: G.other.name, say: pick([`${G.other.name} is right there, on the other side of your eyelids.`, 'Still breathing next to you. You can hear it if you’re quiet.', 'What would you like them to know today?']), by: { gratitude: .05 } });
    if (L.length < n && shown('pearl') && !L.some(q => q.shot === 'pearl')) L.push({ ...make('gratitude', MEM.gratitude.at(-1)), id: 'mind:pearl', say: 'Pearl is dreaming about you, or about ham. It’s hard to tell from the paws.' });
    for (const s of ['stove', 'feel', 'sand']) if (L.length < min(3, n) && shown(s)) L.push({ id: 'mind:' + s, shot: s, caption: s === 'sand' ? 'The whole day' : 'The house', say: s === 'sand' ? 'All of it still out there, and none of it in a hurry.' : 'Quiet, warm, and full of things you put there.', by: { gratitude: .03 } });
    const o = L.findIndex(q => q.shot === 'other'); if (o >= n) L.splice(n - 1, 0, L.splice(o, 1)[0]); return L.slice(0, n);
  }

  // ==== the camera at a memory. False: no good place to stand
  const sees = (p, d, l) => !(H.cast(p, d, l) < l) && hypot(p.x + d.x * l - G.me.pos.x, p.z + d.z * l - G.me.pos.z) > .34;
  const apart = (p, d, l) => ![G.me, G.other].some(w => { if (!w?.pos) return false; const x = w.pos.x - p.x, z = w.pos.z - p.z, k = min(l + .1, max(0, (x * d.x + z * d.z) / (d.x * d.x + d.z * d.z || 1))); return hypot(x - d.x * k, z - d.z * k) < .42; });   // nobody's legs before the picture, nor the camera inside them
  const FACE = { mind: [.42, .80, 27], anger: [.12, .84, 27], sadness: [-.95, .86, 28], fear: [.80, .95, 27], embarrassment: [-.35, .80, 26], manifestation: [1.15, 1.0, 30], gratitude: [.30, .74, 29] };   // from where the other one is seen: a little differently in every feeling [turn, how far, opening]
  const face = (w, h) => { const L = w.b.eyeL, Q = w.b.eyeR; if (!L || !Q) return w.yaw; L.getWorldPosition(v1); Q.getWorldPosition(v2); return atan2((v1.x + v2.x) / 2 - h.x, (v1.z + v2.z) / 2 - h.z); };   // where the face points, not the body
  let spot = null; const POSE = {
    other() { const [turn, l, f] = FACE[at], w = G.other, h = w.b?.head; if (!h) return false; h.getWorldPosition(v0); const yaw = face(w, v0); v0.y += .042; for (const off of [turn, -turn, .42, -.42, .1, .75, -.75, 1.1, -1.1]) { const y = yaw + off; v1.set(sin(y), .02, cos(y)); if (!sees(v0, v1, l + .1)) continue; return [v2.copy(v0).addScaledVector(v1, l), v0, f]; } return false; },
    pearl() { const d = pearl(), g = G.scene.getObjectByName('dog'), h = g?.getObjectByName('head'), t = g?.getObjectByName('hips'); if (!d || !h || !t) return false; h.getWorldPosition(v0); t.getWorldPosition(v1); const yaw = atan2(v0.x - v1.x, v0.z - v1.z), low = v0.y - d.pos.y < .24; v0.lerp(v1, .32); if (!low) v0.y -= .03; for (const off of [.6, -.6, .2, 1.1, -1.1, 1.7, -1.7]) { v1.set(sin(yaw + off), low ? .62 : .30, cos(yaw + off)); if (!sees(v0, v1, 1.12) || !apart(v0, v1, 1.02) || spot !== off && !free(v2.copy(v0).addScaledVector(v1, 1.02), v0)) continue; spot = off; return [v2.copy(v0).addScaledVector(v1, 1.02), v0, 40]; } return false; },
    head() { const d = G.demons?.current; if (!d?.object) return false; v0.copy(d.object.position); const y = d.object.rotation.y; for (const off of [.25, -.25, .7, -.7]) { v1.set(sin(y + off), .04, cos(y + off)); const l = 1.5 * (d.size || 1); if (!sees(v0, v1, l)) continue; return [v2.copy(v0).addScaledVector(v1, l), v0, 46]; } return false; } };
  // what stands in between and is no wall (a plant, a chair): looked for once for each place a picture of Pearl could be taken from
  const beam = new THREE.Raycaster(), free = (from, to) => { const d = v3_.subVectors(to, from), l = d.length(); beam.set(from, d.divideScalar(l)); beam.far = l - .24; beam.camera = cam; const L = []; for (const id in H.parts) if (H.parts[id].root.visible) H.parts[id].root.traverseVisible(o => { if (o.isMesh && !o.isSkinnedMesh && o.geometry?.attributes?.position && !Array.isArray(o.material)) L.push(o); }); return !beam.intersectObjects(L, false).length; }, v3_ = new THREE.Vector3();
  function pose(s) {
    let e, a, f; if (POSE[s]) { const q = POSE[s](); if (!q) return false; [e, a, f] = q; } else { const [, p, q, o] = SHOTS[s]; e = v2.set(HOME.x + p[0], H.FLOOR + p[1], HOME.z + p[2]); a = v0.set(HOME.x + q[0], H.FLOOR + q[1], HOME.z + q[2]); f = o ?? 46; if (!H.roomAt(e.x, e.z)) { const g = G.height(e.x, e.z) + .9; if (e.y < g) e.y = g; } }
    cam.fov = f; cam.aspect = 1; cam.updateProjectionMatrix(); cam.position.copy(e); cam.lookAt(a); cam.updateMatrixWorld(); return true;
  }

  // ==== the page. Everything on it is placed once per place and once per change of size, never while it moves
  doc.head.append(Object.assign(doc.createElement('style'), { textContent: css })); const el = (t, c, h = '') => { const e = doc.createElement(t); if (t === 'button') e.type = 'button'; e.className = c; e.innerHTML = h; return e; };
  const page = el('div', ''); page.id = 'mind'; page.tabIndex = -1; page.dataset.own = ''; page.setAttribute('role', 'dialog'); page.setAttribute('aria-label', 'Eyes closed');
  const who = el('p', 'who go'), name = el('h2', 'name go'), hi = el('p', 'hi go'), help = el('p', 'help go'), kept = el('button', 'kept go'), words = el('div', 'words go'), foot = el('div', 'foot go'), talkB = el('button', 'talk', 'Talk to it'), openB = el('button', 'eyes', 'Open your eyes'), veil = el('button', 'veil go'), look = el('div', 'open go'), host = el('div', 'host go'), back = el('button', 'back go', 'That’s all'), lid = el('button', 'lid', '<svg viewBox="0 0 40 24" aria-hidden="true"><path d="M3 9q17 13 34 0M9 14.500l-2.500 3.500M20 16.500v4M31 14.500l2.500 3.500"/></svg>'), rows = F.list.map(e => { const b = el('button', 'row go', `<span>${e.name}</span><i></i>`); b.onclick = () => go(e.id, 1); return b; });
  hi.setAttribute('role', 'status'); look.setAttribute('role', 'status'); lid.setAttribute('aria-label', 'Open your eyes'); veil.setAttribute('aria-label', 'Back'); words.dataset.scroll = ''; foot.append(talkB, openB); page.append(who, name, hi, ...rows, help, kept, foot, words, veil, look, host, back, lid); doc.body.append(page);
  const all = [who, name, hi, ...rows, help, kept, words, foot, veil, look, host, back], put = (e, x, y, w, h) => { const s = e.style; s.left = x + 'px'; s.top = y + 'px'; s.width = w === undefined ? '' : w + 'px'; s.height = h === undefined ? '' : h + 'px'; }, show = (e, on) => { if (on) e.classList.remove('off', 'up', 'dn'); else if (!e.classList.contains('off')) e.classList.add('off'); };
  const probe = el('div', ''); probe.style.cssText = 'position:fixed;visibility:hidden;pointer-events:none;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)'; doc.body.append(probe);

  let open = false, at = 'mind', leaving = null, inside = null, painting = false, busy = 0, t = 0, W = 0, Hh = 0, safe = [0, 0, 0, 0], wide = false, things = [], now = null, talking = false, listing = false, breath = 0, breaths = 0, sink = 0, sinkTo = 0, flash = 0, dim = 0, dimTo = 1, sung = 0, asked = 0, home = null, yaw0 = 0, pitch0 = 0, level0 = 0, off = null, box = {}, token = 0;
  const weight = Object.fromEntries(RING.map(id => [id, 0])), col = [1, .7, .4], bars = {}, lookedAt = {}, been = {};

  // ==== what is drawn
  let g = null; const SIDE = LITE ? 256 : 512;
  function build() {
    const geo = new THREE.PlaneGeometry(1, 1), lights = new THREE.ShaderMaterial({ vertexShader: FULL, fragmentShader: LIGHTS, depthTest: false, depthWrite: false, toneMapped: false, uniforms: { uT: { value: 0 }, uB: { value: 0 }, uS: { value: 0 }, uE: { value: 0 }, uK: { value: 1 }, uA: { value: 0 }, uW: { value: new Array(7).fill(0) }, uR: { value: new THREE.Vector2(1, 1) }, uC: { value: new THREE.Vector3(1, .7, .4) } } });
    const quad = (m, tex = null) => { const q = new THREE.Mesh(geo, new THREE.ShaderMaterial({ vertexShader: FLAT, fragmentShader: QUAD, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, uniforms: { tP: { value: tex }, uM: { value: m }, uK: { value: 0 }, uT: { value: 0 }, uP: { value: 0 }, uL: { value: 1 }, uN: { value: 0 }, uX: { value: 0 }, uH: { value: 1 }, uQ: { value: 0 }, uZ: { value: new THREE.Vector2(1, 1) }, uC: { value: new THREE.Vector3(1, .8, .6) } } })); q.frustumCulled = false; q.visible = false; return q; };
    const back_ = new THREE.Scene(), front = new THREE.Scene(), b = new THREE.Mesh(geo, lights); b.frustumCulled = false; back_.add(b); const small = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, generateMipmaps: false }), whole = quad(0, small.texture); whole.visible = true; whole.renderOrder = 0;
    const mem = Array.from({ length: 5 }, () => { const tx = new THREE.FramebufferTexture(SIDE, SIDE); tx.minFilter = tx.magFilter = THREE.LinearFilter; const q = quad(1, tx); q.renderOrder = 2; return q; }), bar = F.list.map((e, i) => { const q = quad(2); q.renderOrder = 3; q.material.uniforms.uC.value.set(...e.colour); return q; }); front.add(whole, ...mem, ...bar);
    g = { geo, lights, small, whole, mem, bar, back_, front, lens: new THREE.OrthographicCamera(0, 1, 0, 1, -1, 1) }; g.lens.position.set(0, 0, 0);
  }
  const drop = () => { if (!g) return; g.small.dispose(); g.geo.dispose(); for (const q of g.mem) q.material.uniforms.tP.value.dispose(); /* the materials stay: their two programs are kept for the next time */ g.idle = true; };
  const rect = (q, x, y, w, h) => { q.position.set(x + w / 2, y + h / 2, 0); q.scale.set(w, h, 1); };

  function measure() {
    const s = getComputedStyle(probe); safe = [s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft].map(x => parseFloat(x) || 0); W = innerWidth; Hh = innerHeight; wide = W > Hh; g.lens.right = W; g.lens.bottom = Hh; g.lens.updateProjectionMatrix(); rect(g.whole, 0, 0, W, Hh);
    const k = min(1, 230 / min(W, Hh)); g.small.setSize(max(8, round(W * k)), max(8, round(Hh * k))); const m = min(W, Hh); g.lights.uniforms.uR.value.set(W / m * 1.15, Hh / m * 1.15);
  }
  // Where everything stands. Upright: one above the other. Lying: words on the left, pictures on the right
  function layout() {
    const [st, sr, sb, sl] = safe, big = min(1.35, max(1, min(W / (wide ? 900 : 390), Hh / (wide ? 560 : 664)))), top = st + 4, L = {}; page.style.fontSize = round(17 * big) + 'px'; put(lid, W / 2, top); lid.style.left = ''; lid.style.display = G.third?.el ? 'none' : '';
    const foot_ = Hh - max(sb, 12) - 46, one = !wide, m = at === 'mind', x0 = sl + 22, x1 = W - sr - 22; let rowH = 44;
    if (one) {
      const cw = min(420, x1 - x0), cx = (W - cw) / 2; put(foot, 0, foot_, W);
      if (m) { const y = top + 56; rowH = max(44, min(54, (Hh - 400) / 6)); put(who, cx, y + 10); who.style.textAlign = ''; put(name, cx, y); name.style.cssText += `;right:auto;width:${cw}px`; who.style.left = ''; who.style.right = W - cx - cw + 'px'; const r0 = y + 40; L.bar = i => [cx, r0 + rowH * i, cw, rowH]; const p0 = r0 + rowH * 6 + 12, p1 = foot_ - 34, n = max(1, things.length), cap = 38, s = max(64, min(122, p1 - p0 - cap, (cw + 20) / n - 22)), gap = min(30, (cw - s * n) / max(1, n - 1)); L.slot = i => [W / 2 - (s * n + gap * (n - 1)) / 2 + i * (s + gap), p0 + max(0, (p1 - p0 - cap - s) / 2) + (i % 2 ? 5 : 0), s]; put(help, x0, foot_ - 28, x1 - x0); }
      else { const y = top + 54; put(name, cx, y, cw); name.style.textAlign = 'center'; L.bar1 = [cx + 14, y + 33, cw - 28, 34]; put(hi, x0 + 4, y + 68, x1 - x0 - 8); hi.style.textAlign = 'center'; const has = kept.has, p0 = y + 72 + max(46, hi.offsetHeight), h1 = foot_ - 30, p1 = has ? h1 - 44 : h1; put(help, x0, h1 + 2, x1 - x0); put(kept, x0, h1 - 44, x1 - x0); L.area = [x0 - 8, p0, x1 - x0 + 16, p1 - p0]; }
      L.talk = [max(12, x0 - 8), top + 128, min(560, W - 2 * max(12, x0 - 8)), foot_ + 46 - top - 128]; if (L.talk[2] < W - 40) L.talk[0] = (W - L.talk[2]) / 2; const s = min(W * .80, (foot_ - top - 60) * .56, 380); L.big = [(W - s) / 2, top + 62, s]; L.text = [max(20, (W - 460) / 2), top + 62 + s + 10, min(460, W - 40)];
    } else {
      const lw = min(430, W * .44 - x0), rx = x0 + lw + 34, rw = x1 - rx, mid = Hh > 520; const y0 = mid ? max(70, Hh * .16) : top + 8, tx = mid ? x0 : x0 + 44;
      if (m) { rowH = max(44, min(58, (foot_ - y0 - 46) / 6)); put(name, tx, y0); name.style.textAlign = ''; put(who, 0, y0 + 10); who.style.left = ''; who.style.right = W - x0 - lw + 'px'; const r0 = y0 + (mid ? 54 : 40); L.bar = i => [x0, r0 + rowH * i, lw, rowH]; const n = max(1, things.length), s = min(210, (rw - 26 * (n - 1)) / n, foot_ - 150); L.slot = i => [rx + (rw - s * n - 26 * (n - 1)) / 2 + i * (s + 26), (y0 + foot_) / 2 - s / 2 - 12 + (i % 2 ? 10 : -6), s]; put(foot, rx, foot_, rw); put(help, rx, foot_ - 32, rw); if (Hh < 420) L.few = true; }
      else { put(name, tx, y0, lw - (tx - x0)); name.style.textAlign = ''; L.bar1 = [x0 - 14, y0 + (mid ? 40 : 40), lw + 28, 34]; put(hi, x0, y0 + 78, lw); hi.style.textAlign = ''; put(kept, x0, foot_ - 78, lw); put(help, x0, foot_ - 28, lw); put(foot, x0, foot_, lw); L.area = [rx, top + 52, rw, Hh - max(sb, 10) - top - 56]; }
      foot.style.justifyContent = m ? 'center' : 'flex-start'; help.style.textAlign = m ? 'center' : 'left'; kept.style.justifyContent = 'flex-start'; L.talk = [rx, top + 56, rw, Hh - max(sb, 10) - top - 60]; const s = min(Hh - top - 78, W * .4, 460); L.big = [x0 + (lw - min(s, lw)) / 2, top + 58, min(s, lw + 20)]; L.text = [rx, max(top + 70, Hh * .34), min(rw, 460)];
    }
    if (one) { foot.style.justifyContent = 'center'; help.style.textAlign = 'center'; kept.style.justifyContent = 'center'; if (m) name.style.textAlign = ''; }
    if (L.area) { const [x, y, w, h] = L.area, n = things.length, cap = round(36 * big); const tall = h > 235, a = !tall ? [[...Array(n).keys()]] : n > 4 ? [[0, 1], [2, 3, 4]] : n > 3 ? [[0, 1], [2, 3]] : n > 2 ? [[0, 1], [2]] : [[0, 1]], spot = [], rh = h / a.length; a.forEach((q, r) => { const c = q.length, s = max(56, min(168 * big, w / c - 24, rh - cap - 4)), gap = min(46, (w - s * c) / (c + 1)), xx = x + (w - s * c - gap * (c - 1)) / 2; q.forEach((i, j) => { const dy = (rh - cap - s) / 2; spot[i] = [xx + j * (s + gap) + (a.length > 1 ? (r ? 0 : j ? 4 : -4) : 0), y + r * rh + max(0, dy) + (j % 2 ? min(8, dy) : -min(5, dy)), s]; }); }); L.slot = i => spot[i] ?? spot[0]; }
    box = L; for (const [i, b] of rows.entries()) { const r = m ? L.bar(i) : [0, 0, 0, 0]; put(b, r[0], r[1], r[2], r[3]); } things.forEach((q, i) => { q.slot = L.slot(i); put(q.b, ...q.slot.slice(0, 2), q.slot[2], q.slot[2]); }); put(look, ...L.text); put(host, ...L.talk); const w_ = L.talk; put(words, w_[0], w_[1], w_[2], w_[3] - 56); put(back, w_[0] + w_[2] / 2 - 60 * big, w_[1] + w_[3] - 48, 120 * big);
    F.list.forEach((e, i) => { const q = g.bar[i], r = m ? L.bar(i) : L.bar1; q.goal = m ? [r[0] - 14, r[1] + round(20 * big) + (rowH < 48 ? 0 : 2), r[2] + 28, 28] : at === e.id ? r : null; if (q.goal) { rect(q, ...q.goal); q.material.uniforms.uZ.value.set(q.goal[2], q.goal[3]); } });
  }

  // ==== going from place to place
  const queue = [], device = () => G.raw?.device === 'pad' ? 'pad' : G.raw?.device === 'touch' || matchMedia('(pointer: coarse)').matches ? 'touch' : 'keys';
  const HELP = { mind: { touch: 'Swipe down to sink into a feeling.', keys: 'Arrow down sinks into a feeling, arrow up opens your eyes.', pad: 'Down sinks into a feeling, up opens your eyes.' }, feel: { touch: 'Stay a while. Breathe with the light.', keys: 'Stay a while. Breathe with the light.', pad: 'Stay a while. Breathe with the light.' } };
  function fill(id) {   // the words of a place
    at = id; const m = id === 'mind', e = F.by[id]; name.textContent = m ? 'On your mind' : e.name; who.textContent = G.me.name; hi.textContent = m ? '' : say(id); help.textContent = (m ? HELP.mind : HELP.feel)[device()]; openB.hidden = false; talkB.hidden = m; talkB.textContent = 'Talk to it'; said();
    for (const q of things) { q.b.classList.add('off'); const b = q.b; setTimeout(() => b.remove(), 600); } const n = m ? 3 : wide && Hh < 420 ? 4 : !wide && Hh < 600 ? 3 : 5; things = (been[id] ??= memories(id, n)).filter(q => shown(q.shot)).map((q, i) => { const b = el('button', 'm off', '<span></span>'); b.firstChild.textContent = q.caption; b.onclick = () => gaze(i); page.insertBefore(b, help); return { ...q, b, i, k: 0, ready: false, big: 0, ph: random() * 6 }; });
    page.setAttribute('aria-label', `Eyes closed. ${name.textContent}`);
  }
  const said_ = {}; const say = id => { const L = FEEL[id].hi; said_[id] = ((said_[id] ?? floor(random() * 3) - 1) + 1) % L.length; return L[said_[id]]; };
  const kind = () => { const m = at === 'mind'; return new Map([[who, m && !now && !talking], [name, !now], [hi, !m && !now && !talking && (!listing || wide)], ...rows.map(b => [b, m && !now]), [help, !now && !talking && !listing && !!help.textContent], [kept, !m && kept.has && !now && !talking && !listing], [words, listing], [back, listing], [foot, !now && !talking && !listing], [veil, !!now], [look, !!now], [host, talking]]); };
  const settle = () => { for (const [e, on] of kind()) show(e, on); page.classList.toggle('look', !!(now || talking || listing)); };
  async function go(id, dir = 1) {
    if (!open || leaving || busy) return; if (id === at && things.length) return; busy = 1; const me = ++token; close(); try {
      for (const e of all) if (!e.classList.contains('off')) e.classList.add('off', dir > 0 ? 'up' : 'dn'); for (const q of things) q.b.classList.add('off'); queue.length = 0; G.dog?.posed?.(false); sinkTo += dir * .85; flash = 1; G.audio?.play('bowl', { gain: id === 'mind' ? .22 : .34 });
      things.forEach(q => { q.out = true; }); await after(still ? .15 : .34); if (leaving || me !== token) return; land(id, dir);
    } finally { busy = 0; }
  }
  // whoever goes into a feeling feels it more at first: it rises, and then staying and talking make it softer. Coming back soon wakes it only a little
  const woke = {}, wake_ = id => { const e = F.by[id]; if (!e) return; const n = G.time - (woke[id] ?? -999), k = n < 60 ? .25 : n < 180 ? .6 : 1; woke[id] = G.time; F.change({ [id]: min(e.up ? .10 : .15, max(0, .50 - F.level(id, G.me))) * k }, { who: G.me, key: 'mind:in', quiet: true }); };
  function land(id, dir = 1) {
    for (const q of g.mem) q.visible = false; fill(id); layout(); for (const q of things) { queue.push({ q, age: 0 }); } breath = 0; breaths = 0; asked = 0; wake_(id); G.emit('mind', 'at', id);
    for (const [e, on] of kind()) if (on) { e.classList.remove('up', 'dn'); if (!still) { e.style.transition = 'none'; e.classList.add('off', dir > 0 ? 'dn' : 'up'); } } if (!still) { void page.offsetWidth; for (const e of all) e.style.transition = ''; } settle();
  }
  const step = d => { const i = RING.indexOf(at), n = RING.length; if (d < 0 && i === 0) return leave(); return go(RING[(i + d + n) % n], d); };
  const after = s => new Promise(r => { let k = s; const f = G.addUpdate(dt => { if ((k -= dt) <= 0 || leaving) { f(); r(); } }); }), over = (s, f) => new Promise(r => { let k = 0; const o = G.addUpdate(dt => { k += dt / s; f(ease(min(1, k))); if (k >= 1) { o(); r(); } }); });

  // ==== one memory, from near
  function gaze(i) { const q = things[i]; if (!q?.ready || now || talking || listing || busy || leaving) return; now = q; look.innerHTML = '<b></b><span></span>'; look.firstChild.textContent = q.caption; look.lastChild.textContent = q.say; settle(); const k = lookedAt[q.id] ?? -99; if (G.time - k > 60) { lookedAt[q.id] = G.time; F.change(relief(F, q.by, G.me), { who: G.me, key: q.id, why: q.caption }); } G.audio?.play('harp', { gain: .22 }); G.emit('mind', 'memory', q.id); }
  function close() { let any = false; if (now) { now = null; any = true; } if (listing) { listing = false; any = true; } if (any) settle(); return any; }
  veil.onclick = back.onclick = close; openB.onclick = () => leave(); lid.onclick = () => leave();

  // ==== the words that were said here before
  const list = () => { try { return at === 'mind' ? [] : G.words?.list?.(at) ?? []; } catch { return []; } }, day = w => { if (w.day) return typeof w.day === 'number' ? `day ${w.day}` : w.day; const d = new Date(+w.t < 1e11 ? NaN : +w.t); if (isNaN(d)) return ''; const n = round((new Date().setHours(0, 0, 0, 0) - new Date(d).setHours(0, 0, 0, 0)) / 864e5); return n <= 0 ? 'today' : n === 1 ? 'yesterday' : n < 7 ? DAYS[d.getDay()] : d.toLocaleDateString(undefined, { day: 'numeric', month: 'long' }); }, whose = w => ({ him: G.him.name, her: G.her.name })[w.who?.id ?? w.who] ?? '';
  function said() { const L = list(), w = L.reduce((a, b) => !a || +b.t >= +a.t ? b : a, null); kept.has = !!w; if (!w) { kept.replaceChildren(); return; } const q = el('q', ''), i = el('i', ''); q.textContent = w.text; i.textContent = L.length > 1 ? `${L.length} kept` : day(w); kept.replaceChildren(q, i); kept.setAttribute('aria-label', 'What you said here before'); }
  function openWords() { const L = [...list()].sort((a, b) => +b.t - +a.t); if (!L.length) return; words.replaceChildren(...L.map(w => { const p = el('p', '', '<span></span><button type="button">Let go</button>'), s = p.firstChild, m = el('small', ''); s.textContent = w.text; m.textContent = [whose(w), day(w)].filter(Boolean).join(', '); s.append(m); p.lastChild.onclick = () => { if (p.classList.contains('gone')) return; p.classList.add('gone'); G.audio?.play('chime', { gain: .25 }); try { G.words.remove(at, w.t); } catch (e) { console.error('words', e); } const b = F.by[at]; F.change(relief(F, b.up ? { [at]: .02 } : { [at]: -.04 }, G.me), { who: G.me, key: 'mind:let go' }); setTimeout(() => { p.remove(); said(); if (listing && !words.childElementCount) { close(); layout(); } }, 1000); }; return p; })); words.scrollTop = 0; listing = true; settle(); }
  kept.onclick = openWords;
  async function talk() {
    if (at === 'mind' || talking || leaving || busy) return; close(); const id = at; talking = true; host.replaceChildren(); settle(); const L = FEEL[id].ask;
    try { const r = await Promise.race([Promise.resolve(G.talk?.({ id, prompt: L[asked++ % L.length], who: G.me.id, host, colour: F.by[id].colour })).catch(e => { console.error('talk', e); return null; }), new Promise(r => { stopTalk = v => { r(v); try { G.talk?.close?.(); } catch (e) { console.error('talk', e); } }; })]); if (r?.text && at === id && !leaving) { if (!r.heavy) { let a = ''; try { a = G.talk.answer?.(id, r.text, G.me.id) ?? ''; } catch (e) { console.error('talk', e); } hi.textContent = a || 'It heard you.'; help.textContent = ''; talkB.textContent = 'Say more'; } else { hi.textContent = 'I’m glad you said it. Please say it to somebody close to you, too.'; help.textContent = ''; } G.emit('mind', 'said', id); } }
    finally { stopTalk = null; talking = false; host.replaceChildren(); if (open && at === id) { said(); layout(); settle(); } }
  } let stopTalk = null; talkB.onclick = talk;

  // ==== every frame
  const pace = (a, b, k, dt) => a + (b - a) * (1 - exp(-k * dt));
  function frame(dt, i) {
    look_(); if (!open) { input.flick = can() ? 'walk' : null; if (i.press.has('mind')) enter(); else if (i.press.has('shut')) { restore(); enter(); } return; }
    input.flick = 'mind'; C.yaw = yaw0; C.pitch = pitch0; t += dt; if (G.quality && G.quality.level < level0) G.quality.set(level0);
    if (inside && !leaving && !busy) {
      const p = i.press, typing = !!doc.activeElement?.closest?.('input,textarea,[contenteditable]'); if (p.has('mind')) leave();
      else if (talking || typing) { if (p.has('open') && !typing && !G.talk?.guard?.()) stopTalk?.(null); }
      else if (now || listing) { for (const k of ['back', 'open', 'shut', 'next', 'prev', 'up', 'down', 'left', 'right', 'ok']) if (p.has(k)) { close(); break; } }
      else if (p.has('shut') || p.has('down') || p.has('next') || p.has('right')) step(1); else if (p.has('open') || p.has('up') || p.has('prev') || p.has('left')) step(p.has('left') || p.has('prev') ? at === 'mind' ? 6 : -1 : -1);
      else if (p.has('back')) leave(); else if (p.has('y')) talk(); else if (p.has('ok')) { const a = doc.activeElement; if (page.contains(a) && a.matches('button')) { if (device() === 'pad') a.click(); } else if (things.length) { asked_ = (asked_ + 1) % things.length; gaze(asked_); } }
    }
    sung -= dt; if (sung < 0 && inside && !leaving) { sung = 30; G.audio?.music?.('tender'); }
    // breathing: in for four, out for six. Whoever stays feels it change
    if (inside && !leaving) { breath += dt; if (breath >= IN + OUT) { breath -= IN + OUT; if (at !== 'mind' && !talking) { breaths++; F.change(relief(F, { [at]: F.by[at].up ? .02 : -.03 }, G.me), { who: G.me, key: 'mind:breath', quiet: true }); if (breaths === 2 && !now) { const M = S.mind ??= {}; if (!M[F.by[at].up ? 'grew' : 'eased']) { M[F.by[at].up ? 'grew' : 'eased'] = 1; hi.textContent = F.by[at].up ? 'You stayed, and it grew a little.' : 'You stayed, and it got a little softer.'; } help.classList.add('off'); help.textContent = ''; } } } }
  } let asked_ = -1;
  // the way they looked before the flick: what the finger turned is taken back
  const trail = []; const look_ = () => { if (open) return; const n = performance.now(); trail.push([n, C.yaw, C.pitch]); while (trail.length > 2 && n - trail[1][0] > 900) trail.shift(); }, restore = () => { const f = input.flicked - 8; let q = trail[0]; for (const p of trail) if (p[0] <= f) q = p; if (q) { C.yaw = q[1]; C.pitch = q[2]; } };

  function drive(dt) {
    const q = queue[0]; if (q && inside && !leaving && !busy) { if (!q.age) { spot = null; if (q.q.shot === 'pearl') { G.dog?.posed?.(true); G.dog?.object?.updateMatrixWorld?.(true); } } if (!q.age && !pose(q.q.shot)) { if (q.q.shot === 'pearl') G.dog?.posed?.(false); miss(queue.shift().q); return; } if (q.age) pose(q.q.shot); else adapt(); q.age++; away = true; return; }
    if (home) { cam.position.copy(home.p); cam.quaternion.copy(home.q); cam.fov = home.f; cam.aspect = home.a; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); if (away) { away = false; adapt(); } }
  } let away = false; const adapt = () => { try { H.light?.update?.(6); } catch (e) { console.warn('mind', e.message); } };   // the eye gets used to the light of that place at once
  const miss = q => { q.b.remove(); things = things.filter(o => o !== q); };
  function shoot({ q }) {
    const m = g.mem[q.i], pr = R.getPixelRatio(), s = min(SIDE, R.domElement.width, R.domElement.height), u = m.material.uniforms, sees_ = H.sees; adapt(); G.showSelf?.(true);
    try { if (POSE[q.shot]) H.sees = () => true;   /* on a dune the house would take a face this near for hidden */ R.getViewport(port); R.setViewport(0, 0, s / pr, s / pr); real(cam, true); R.copyFramebufferToTexture(u.tP.value); } finally { H.sees = sees_; R.setViewport(port); G.showSelf?.(false); }
    u.uH.value = s / SIDE; u.uP.value = q.ph; u.uL.value = 1; q.ready = true; q.b.classList.remove('off'); m.visible = true;
  } const port = new THREE.Vector4(), real = views.draw; let ticks = 0, lastT = 0;
  function paint() {
    if (queue[0] && queue[0].age >= (queue[0].q.shot === 'pearl' ? 4 : 2) && !busy && !leaving) { const j = queue.shift(); try { shoot(j); } catch (e) { console.error('memory', j.q.shot, e); miss(j.q); } finally { if (j.q.shot === 'pearl') G.dog?.posed?.(false); } }
    const dt = min(.1, max(0, G.time - lastT)); lastT = G.time; const u = g.lights.uniforms, mood = F.mood(G.me), id = at, m = id === 'mind', own = m ? mood.colour : F.by[id].colour, speed = still ? .25 : 1, L = F.levels(G.me);
    for (const [i, k] of RING.entries()) { weight[k] = pace(weight[k], k === id ? 1 : 0, 3.2, dt); u.uW.value[i] = weight[k]; } for (let i = 0; i < 3; i++) col[i] = pace(col[i], own[i], 3, dt); u.uC.value.set(...col); sink = still ? sinkTo : pace(sink, sinkTo, 2.6, dt); flash = max(0, flash - dt * 1.7); dim = pace(dim, dimTo, 5, dt);
    const b = breath < IN ? ease(breath / IN) : 1 - ease((breath - IN) / OUT), lv = m ? mood.energy : L[id], rate = m ? .6 + mood.rate * .5 : .7 + F.by[id].wave.rate * .28; phase += dt * speed * rate * (.7 + .6 * lv); u.uT.value = phase; u.uB.value = b; u.uS.value = sink % 40; u.uE.value = lv; u.uA.value = 1 - weight.mind * .75; const q_ = now || listing || talking; calm_ = pace(calm_, q_ ? .55 : 1, 5, dt); u.uK.value = dim * calm_ * (.93 + .12 * b) * (1 - .35 * sin(flash * 3.14));
    for (const [i, e] of F.list.entries()) { const q = g.bar[i], o = bars[e.id] ??= { l: L[e.id], p: random() * 6, k: 0 }, v = q.material.uniforms, on = m || e.id === id; o.l = pace(o.l, L[e.id], 2.2, dt); o.p += dt * speed * (e.wave.rate * 1.2 + .5); o.k = pace(o.k, on && !busy && !leaving && !now ? 1 : 0, busy ? 9 : 4, dt); if (!q.goal && o.k > .02) o.k *= .8; q.visible = o.k > .02; v.uK.value = o.k * dim; v.uL.value = o.l; v.uX.value = F.rest[e.id]; v.uP.value = o.p; v.uT.value = t + i; v.uN.value = max(2, e.wave.n * .8); v.uQ.value = e.wave.sharp; v.uH.value = (1.6 + 30 * e.wave.amp * (.35 + o.l)) * (m ? 1 : 1.25);
      if (m && (ticks + i) % 9 === 0) { const w = LOUD[min(4, floor(o.l * 5))]; if (o.w !== w || rows[i].lastChild.textContent !== w) { o.w = w; rows[i].lastChild.textContent = w; } } }
    ticks++; for (const q of things) { const o = g.mem[q.i], v = o.material.uniforms, big = q === now; if (!q.ready) continue; q.k = pace(q.k, q.out || leaving ? 0 : now ? big ? 1 : 0 : talking || listing ? 0 : 1, q.out ? 11 : now ? 6 : 2.4, dt); q.big = pace(q.big, big ? 1 : 0, 5, dt); if (!q.slot) continue; const k = q.big, B = box.big, [x, y, s] = q.slot, d = still ? 0 : 1 - k, X = mix(x, B[0], k) + 3 * d * sin(t * .50 + q.ph), Y = mix(y, B[1], k) + 4 * d * sin(t * .37 + q.ph * 2), Z = mix(s, B[2], k) * (1.10 + .012 * b); rect(o, X - Z * .05, Y - Z * .05, Z, Z); o.renderOrder = k > .02 ? 4 : 2; o.visible = q.k > .01; v.uK.value = q.k * dim; v.uT.value = still ? 0 : t; v.uC.value.set(...col); const w = m ? mood : F.by[id].wave; v.uN.value = min(1, w.amp * 6) * (.3 + lv); v.uX.value = w.n ?? 4; }
    R.setRenderTarget(g.small); R.render(g.back_, g.lens); R.setRenderTarget(null); R.render(g.front, g.lens);
  } let phase = random() * 50, calm_ = 1;
  views.draw = (c, all_) => { if (!painting) return real(c, all_); try { paint(); } catch (e) { console.error('mind', e); painting = false; R.setRenderTarget(null); leave(true); real(c, true); } };

  // ==== shutting and opening
  let swapping = false; if (G.swap) { const swap = G.swap; G.swap = async (...a) => { if (open || swapping) return; swapping = true; try { return await swap(...a); } finally { swapping = false; } }; }
  const seated = () => ui.choosing && G.interact.busy && !!G.moves?.seated?.(G.me);   // on the couch, the bench, in the big chair: what they ask there can wait
  const can = () => !open && G.mode === 'walk' && (seated() || !ui.choosing && !G.interact.busy && !G.driveCam) && !swapping && !G.trade?.on && !G.talk?.open && !G.fight?.now && !/arrive|fight/.test(G.demons?.current?.state ?? '');
  const lidsEl = doc.getElementById('lids'), uiEl = doc.getElementById('ui'), veiled = (k, s) => { if (lidsEl) { lidsEl.style.transition = `opacity ${s}s`; lidsEl.style.opacity = k; } };
  function enter(id) { if (open) { if (id && id !== at) go(id); return Promise.resolve(true); } if (!can()) return Promise.resolve(false); if (seated()) return new Promise(done => { session(RING.includes(id) ? id : 'mind', done, true); }); return new Promise(done => { G.interact.run({ id: 'mind', use: () => session(RING.includes(id) ? id : 'mind', done) }); if (!open) done(false); }); }
  let left = Promise.resolve(), leftNow = () => {}; function leave(now_) { if (open && !leaving && (now_ === true || !talking || !G.talk?.guard?.())) { /* words that nobody has kept yet are shown first */ leaving = true; stopTalk?.(null); wake?.(); } return left; } let wake = null;
  async function session(id, done, sits) {
    const cam0 = G.driveCam; if (sits) ui.held = true; open = true; leaving = null; inside = null; left = new Promise(r => { leftNow = r; }); const me = G.me, s = still ? .16 : .46, mode = G.mode, lock = input.lock; yaw0 = C.yaw; pitch0 = C.pitch; level0 = G.quality?.level ?? 0; G.mode = 'busy'; input.flick = 'mind'; let ok = false;
    try {
      G.emit('mind', 'close'); ui.hush(); input.lock = false; input.release(); page.classList.add('on', 'dark'); for (const e of all) e.classList.add('off'); await over(s, k => { ui.lids(1 - k); me.shut = k; }); ui.lids(0); if (uiEl) uiEl.style.visibility = 'hidden';
      home = { p: cam.position.clone(), q: cam.quaternion.clone(), f: cam.fov, a: cam.aspect }; if (!g) build(); g.idle = false; measure(); for (const k in been) delete been[k]; things = []; now = null; listing = talking = false; busy = 0; queue.length = 0; at = id; for (const k of RING) weight[k] = k === id ? 1 : 0; const c = id === 'mind' ? F.mood(G.me).colour : F.by[id].colour; for (let i = 0; i < 3; i++) col[i] = c[i]; for (const k in bars) bars[k].k = 0; dim = 0; dimTo = 1; sung = 0; lastT = G.time; G.driveCam = drive; painting = true; me.shut = .22; addEventListener('resize', resized);
      await G.wait(.12); veiled(0, still ? .2 : .9); page.classList.remove('dark'); inside = true; land(id); page.focus({ preventScroll: true }); G.audio?.play('bowl', { gain: .4 }); ok = true; done(true); await new Promise(r => { wake = r; if (leaving) r(); });
      page.classList.add('dark'); dimTo = 0; veiled(1, still ? .15 : .4); await G.wait(still ? .16 : .42);
    } catch (e) { console.error('mind', e); } finally {
      const safely = f => { try { f(); } catch (e) { console.error('mind', e); } }; leaving = true; inside = null; wake = null; painting = false; queue.length = 0; G.dog?.posed?.(false); if (G.driveCam === drive) G.driveCam = cam0 ?? null; safely(() => { removeEventListener('resize', resized); for (const q of things) q.b.remove(); things = []; if (g) { for (const q of g.mem) q.visible = false; drop(); } }); safely(() => { page.classList.remove('on', 'dark', 'look'); host.replaceChildren(); if (page.contains(doc.activeElement)) doc.activeElement.blur(); G.canvas.focus({ preventScroll: true }); });
      if (uiEl) uiEl.style.visibility = ''; if (lidsEl) lidsEl.style.transition = lidsEl.style.opacity = ''; safely(() => { if (home) { cam.fov = home.f; cam.aspect = innerWidth / innerHeight; cam.position.copy(home.p); cam.quaternion.copy(home.q); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); adapt(); if (G.quality && G.quality.level < level0) G.quality.set(level0); } }); home = null; C.yaw = C.y2 = yaw0; C.pitch = C.p2 = pitch0; input.lock = lock;
      try { ui.lids(0); me.shut = 1; await G.wait(.1); await over(still ? .16 : .75, k => { ui.lids(k); me.shut = 1 - min(1, k * 1.15); C.yaw = yaw0; C.pitch = pitch0; }); } catch (e) { console.error('mind', e); } finally { ui.lids(1); me.shut = 0; if (G.mode === 'busy') G.mode = mode; open = false; leaving = null; at = 'mind'; input.flick = null; safely(() => G.audio?.music?.('home')); G.emit('mind', 'open'); if (sits) ui.held = false; if (!ok) done(false); leftNow(); }
    }
  }
  const resized = () => { if (!painting) return; try { measure(); layout(); } catch (e) { console.error('mind', e); } };

  input.swipe?.(page); page.addEventListener('touchmove', e => { if (!e.target.closest?.('[data-scroll],input,textarea')) e.preventDefault(); }, { passive: false });
  G.addUpdate(frame);
  G.mind = { get open() { return open; }, get at() { return at; }, can, enter, leave, go: id => go(id, RING.indexOf(id) >= RING.indexOf(at) ? 1 : -1), memories, talk, shots: SHOTS, pose, get still() { return !!inside && !busy && !queue.length; } };
}
