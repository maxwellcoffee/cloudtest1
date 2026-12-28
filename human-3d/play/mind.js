// Eyes closed. What one sees then are places: a desert at night with one's own sleeping face at its end, and six rooms of feeling that obey no physics (dream.js builds and moves them, dream_<id>.js are the places).
//   G.mind.open            are the eyes shut?          .at    'mind' (the first place, all six) | the id of a feeling          .depth  1..3, how far in one is
//         .can()           may they be shut now?       .enter(id?)  shuts them and goes there; resolves inside with true (false: not now)      .leave()  opens them; resolves when all is as before
//         .memories(id)    [{ id, shot, caption, say, by }]  what belongs to a feeling (or to 'mind') for whoever looks now      .go(id)  to another place while they are shut
//         .dream(id, { depth, level })   for tests: straight into a place, at that depth, as if the feeling were that strong      .engine  dream.js itself      .pause = true  time stands still, engine.frame(dt) moves it by hand
// Events: 'mind' with 'close' | 'at', id | 'deep', id, n | 'memory', id | 'said', id | 'open'.
// The house is not drawn meanwhile (this file stands in for world.views.draw), and everything is taken away again when the eyes open.
import { createDream } from './dream.js';
import { ease } from './num.js';
import { relief } from './relief.js';
const { sin, min, max, abs, exp, hypot, random, round, floor, PI } = Math, sat = x => min(1, max(0, x)), doc = document;
const RING = ['mind', 'anger', 'sadness', 'fear', 'embarrassment', 'manifestation', 'gratitude'], IN = 4, OUT = 6;

// ==== what belongs to what. s which thing (dream_mind.js knows what it looks like), k what they may have done there, c caption, d the caption when it was done ('' any way, or by choice), t lines (a line may be { him, her }), done: lines for when it was done, by: how a look at it moves them
// {o} is the other one's name. p: the other one, and Pearl, as they stand there now; head: the light of a feeling they took in; if: only then
const MEM = {
  anger: [
    { s: 'pillow', k: 'living:pillow', c: 'The cushion', d: { throw: 'The cushion that flew' }, t: ['Square, soft, and it never holds a grudge. If something has to fly, let it be this.'], done: { throw: ['It flew well. Nobody was hurt, and something got said.'] }, by: 'a-6 g2' },
    { s: 'synth', k: 'living:synth', c: 'A very loud sound', d: { wild: 'What you played' }, t: ['There is a very loud sound in there. It has your name on it.'], done: { wild: ['It wasn’t music. It was better than that: it was true.'] }, by: 'a-5 m3' },
    { s: 'tramp', k: 'movement:trampoline', c: 'The trampoline', d: { '': 'Up, down, up' }, t: ['Some things don’t want to be understood. They want to be jumped.'], done: { '': ['Even fury gets out of breath after a while. Yours lasted nine jumps.'] }, by: 'a-6' },
    { s: 'stove', k: 'living:stove', c: 'A fire with a door', t: ['The heat was never the problem. It only wanted a door, and somebody who stays with it.'], by: 'a-5 g3' },
    { s: 'broom', k: 'kitchen:sweep', c: 'Who swept last?', d: { me: 'You swept. Again.' }, t: ['You both know who swept last. Neither of you is going to bring it up.'], done: { me: ['Small resentments live in corners. So does a surprising amount of rice.'] }, by: 'a-4 e2' },
    { s: 'sink', k: 'kitchen:sink', c: 'The dishes', t: ['Warm water, two busy hands, and nobody asking what’s wrong. Half of all peace talks happen here.'], by: 'a-5' },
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
    { s: 'candle', k: 'dining:candle', c: 'A small light', d: { release: 'What you let go of', love: 'For somebody you love' }, t: ['For whoever isn’t here. It doesn’t need to be a big flame.'], done: { release: ['You let it go, and it didn’t go far. That’s all right. It can come and visit.'], love: ['You thought of a name. It’s still warm in there.'] }, by: 's-5 g4' },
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
    { s: 'weaving', c: 'The front door', t: ['It opens from the inside. It always has.'], by: 'f-4 m3' },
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
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

const css = `
#mind{position:fixed;inset:0;z-index:3;display:none;overflow:hidden;outline:none;touch-action:none;color:#fff6ea;font:500 17px/1.32 "Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;text-shadow:0 1px 2px #120604d0,0 0 5px #120604a8,0 0 14px #120604a0;--t:env(safe-area-inset-top,0px);--b:max(env(safe-area-inset-bottom,0px),10px)}
#mind.on{display:block}
#mind *{touch-action:none}
#mind button{font:inherit;color:inherit;text-shadow:inherit;letter-spacing:inherit;border:0;background:none;padding:0;cursor:pointer}
#mind button:focus{outline:none}
#mind button:focus-visible{outline:2px solid #ffd9a0;outline-offset:2px;border-radius:4px}
#mind>*{position:absolute;margin:0;transition:opacity .5s,transform .7s cubic-bezier(.3,.1,.3,1)}
#mind>.off,#mind.dark>*{opacity:0!important;pointer-events:none;visibility:hidden;transition:opacity .35s,visibility 0s .35s}
#mind .top,#mind .line,#mind .foot,#mind .kept{isolation:isolate}
#mind .top::before,#mind .line::before,#mind .foot button::before,#mind .kept::before{content:"";position:absolute;z-index:-1;inset:-22px -46px;background:radial-gradient(closest-side,var(--p1),var(--p2) 45%,var(--p3) 74%,#0000);pointer-events:none;transition:opacity .6s}
#mind .foot button::before{inset:-6px -22px}
#mind .top::before{inset:-26px -40px -22px}
#mind .top.calm::before{opacity:.35;inset:-18px -40px 45%}
#mind{--p1:#0a050898;--p2:#0a050874;--p3:#0a050826}
#mind.ink{--p1:#fff8ecd0;--p2:#fff8ec9c;--p3:#fff8ec38;color:#3a1d0c;text-shadow:0 0 6px #fff6e6,0 0 2px #fff6e6}
#mind.ink .foot button:active,#mind.ink .words button{color:#8a3f10}
#mind.ink .live .r{stroke:#fff6ea}
#mind .top{left:50%;top:calc(var(--t) + 58px);transform:translateX(-50%);width:max-content;max-width:88vw;display:grid;justify-items:center;text-align:center;pointer-events:none;transform-origin:50% 0}
#mind .name{font-size:1.65em;line-height:1.1;font-weight:500;margin:0}
#mind .live{width:190px;height:40px;overflow:visible;margin:4px 0 0}
#mind .live text{fill:currentColor;font-size:15px;transition:opacity 1.2s}#mind .live .us{font-size:12.5px;text-anchor:middle}#mind .live.known text{opacity:0}
#mind .hi{margin:1px 0 0;max-width:min(330px,78vw);text-wrap:balance;transition:opacity 1.2s}
#mind .top.calm{transform:translateX(-50%) scale(.72);opacity:.84}
#mind .top.calm .hi,#mind.quiet .hi,#mind .hi.gone{opacity:0}
@keyframes ask{50%{opacity:1;color:#ffe2b4;text-shadow:0 0 5px #120604a8,0 0 16px #ffb45ec0,0 0 30px #ffb45e80}}#mind .foot .talk.ask{opacity:.85;animation:ask 3.6s ease-in-out infinite}
#mind .line{left:50%;transform:translateX(-50%);width:max-content;max-width:calc(100vw - 52px);bottom:calc(var(--b) + 62px);text-align:center;text-wrap:balance;font-size:1.06em;pointer-events:none}
#mind .foot{left:0;right:0;bottom:var(--b);display:flex;gap:26px;justify-content:center;pointer-events:none}
#mind .foot button{position:relative;isolation:isolate;pointer-events:auto;min-height:44px;padding:0 12px;opacity:.62;transition:opacity .5s;white-space:nowrap}
#mind.awake .foot button{opacity:1}
#mind .foot button:active{color:#ffd9a0}
@media (hover:hover){#mind .foot button:hover{opacity:1;color:#ffd9a0}}
#mind .kept{left:50%;transform:translateX(-50%);max-width:74vw;top:calc(var(--t) + 134px);min-height:44px;font-size:.9em;line-height:1.2;text-align:center;opacity:.85}
#mind.greet .kept{opacity:0!important;pointer-events:none}
#mind .kept q{display:block;font-style:italic;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#mind .kept small{display:block;font-size:.82em;opacity:.8;margin-top:2px}
#mind .tag{left:0;top:0;min-width:48px;min-height:44px;padding:4px 3px;text-shadow:0 0 3px #0a0514,0 0 7px #0a0514,0 1px 12px #0a0514;line-height:1.08;text-align:center;opacity:0;visibility:hidden;color:var(--c,#fff6ea);transition:opacity .5s;will-change:transform;pointer-events:none}
#mind .tag.on{opacity:1;visibility:visible}
#mind button.tag.on{pointer-events:auto}
#mind .tag b{display:block;font-weight:500;font-size:17px;white-space:nowrap}
#mind .tag i{display:block;font-size:14px;white-space:nowrap;transition:opacity .6s}
#mind .tag.tip,#mind .tag.usual{min-width:0;min-height:0;padding:0}
#mind .tag.six{padding:22px 3px 2px}
#mind .tag.usual i{font-size:12.5px;opacity:.8}
#mind.quiet .tag{opacity:0;pointer-events:none}
#mind .host,#mind .words{left:50%;width:min(560px,calc(100vw - 24px));transform:translateX(-50%)}
#mind .host{top:calc(var(--t) + 64px);bottom:var(--b);display:grid;align-content:center}
#mind .host:empty{display:none}
#mind .host{isolation:isolate}#mind .host::before{content:"";position:absolute;z-index:-1;inset:0 -4%;background:radial-gradient(closest-side,#0a0508b8,#0a050894 55%,#0a050830 82%,#0000);pointer-events:none}
#mind .words{top:calc(var(--t) + 130px);bottom:calc(var(--b) + 56px);overflow-y:auto;overscroll-behavior:contain;touch-action:pan-y;-webkit-overflow-scrolling:touch;-webkit-mask:linear-gradient(#0000,#000 14px,#000 calc(100% - 18px),#0000);mask:linear-gradient(#0000,#000 14px,#000 calc(100% - 18px),#0000);padding:14px 12px 20px;box-sizing:border-box}
#mind .words *{touch-action:pan-y}
#mind .words p{display:flex;align-items:center;gap:12px;margin:0 0 6px;transition:opacity .9s,transform 1.1s}
#mind .words p.gone{opacity:0;transform:translateY(-26px)}
#mind .words span{flex:1;min-width:0;overflow-wrap:anywhere;font-style:italic}
#mind .words small{display:block;font-style:normal;font-size:.8em;opacity:.7}
#mind .words button{flex:none;min-height:44px;padding:0 12px;font-size:.9em;color:#ffd9a0}
#mind .back{left:50%;bottom:var(--b);transform:translateX(-50%);min-height:44px;padding:0 20px;white-space:nowrap}
#mind .lid{left:50%;top:var(--t);width:56px;height:56px;margin-left:-28px;display:grid;place-items:center}
#mind .lid svg{width:40px;height:24px;fill:none;stroke:#ffd9a0;stroke-width:1.6;stroke-linecap:round}
@media (orientation:landscape) and (max-height:520px){#mind .top{left:calc(max(12px,env(safe-area-inset-left)) + 56px);transform:none;top:calc(var(--t) + 12px);justify-items:start;text-align:left;transform-origin:0 0}#mind .top.calm{transform:scale(.8)}#mind .name{font-size:1.4em}#mind .hi{max-width:230px;font-size:.94em}#mind .live{width:160px}#mind .line{bottom:calc(var(--b) + 48px)}#mind .kept{left:calc(max(12px,env(safe-area-inset-left)) + 56px);transform:none;max-width:230px;text-align:left;top:calc(var(--t) + 84px)}#mind .words{top:56px}#mind .tag b{font-size:16px}#mind .tag i{font-size:13px}}
@media (min-width:900px) and (min-height:600px){#mind{font-size:20px}#mind .tag b{font-size:19px}#mind .tag i{font-size:15px}}
@media (prefers-reduced-motion:reduce){#mind>*,#mind .words p{transition:opacity .2s;transform:none}#mind .top.calm{transform:translateX(-50%);opacity:.6}#mind .top,#mind .line,#mind .host,#mind .words,#mind .back,#mind .kept{transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce) and (orientation:landscape) and (max-height:520px){#mind .top,#mind .top.calm{transform:none}}`;

export default function (G) {
  const { ui, input, cam } = G, H = G.house, F = G.feel, still = !!G.still, C = G.c, views = G.world.views, S = G.state ??= { did: {}, healed: [] };
  const word = (l, me = G.me) => (typeof l === 'string' ? l : l[me.id]).replaceAll('{o}', G.other.name), pick = L => L[floor(random() * L.length)], KEY = { a: 'anger', s: 'sadness', f: 'fear', e: 'embarrassment', m: 'manifestation', g: 'gratitude' };
  const parse = t => Object.fromEntries((t ?? '').split(' ').filter(Boolean).map(q => [KEY[q[0]], +q.slice(1) / 100])), T = () => S.story?.t ?? {}, clock = () => S.story?.clock ?? G.time, had = k => k && (T()[k] !== undefined || S.did?.[k] !== undefined), last = k => S.did?.[k]?.last ?? null;

  // ==== the memories of a feeling
  const pearl = () => { const d = G.dog; return d?.pos && G.scene.getObjectByName('dog') ? d : null; };
  const shown = s => s === 'other' ? !!G.other : s === 'pearl' ? !!pearl() : s === 'head' ? !!G.demons?.current?.object : true;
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


  // ==== the page: a name, a line, two quiet buttons. All the rest is the place itself
  doc.head.append(Object.assign(doc.createElement('style'), { textContent: css })); const el = (t, c, h = '') => { const e = doc.createElement(t); if (t === 'button') e.type = 'button'; e.className = c; e.innerHTML = h; return e; };
  const page = el('div', ''); page.id = 'mind'; page.tabIndex = -1; page.dataset.own = ''; page.setAttribute('role', 'dialog'); page.setAttribute('aria-label', 'Eyes closed');
  const top = el('div', 'top', '<h2 class="name"></h2><svg class="live" viewBox="0 0 190 40" aria-hidden="true"><path fill="none" stroke="#0a0508" stroke-width="17" stroke-linecap="round" opacity=".5" d="M6 13H184"/><path class="w g" fill="none" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" opacity=".3"/><path class="w" fill="none" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/><path class="r" fill="none" stroke="#fff6ea" stroke-width="2"/><text class="us" y="36">usual</text><text class="lv" y="18"></text></svg><p class="hi"></p>'), [name, live, hi] = top.children, waves = live.querySelectorAll('.w'), mark = live.querySelector('.r'), usual = live.querySelector('.us'), much = live.querySelector('.lv');
  const line = el('p', 'line off'), kept = el('button', 'kept off'), words = el('div', 'words off'), foot = el('div', 'foot'), talkB = el('button', 'talk', 'Talk to it'), openB = el('button', 'eyes', 'Open your eyes'), host = el('div', 'host'), back = el('button', 'back off', 'That’s all'), lid = el('button', 'lid', '<svg viewBox="0 0 40 24" aria-hidden="true"><path d="M3 9q17 13 34 0M9 14.500l-2.500 3.500M20 16.500v4M31 14.500l2.500 3.500"/></svg>');
  hi.setAttribute('role', 'status'); line.setAttribute('role', 'status'); lid.setAttribute('aria-label', 'Open your eyes'); words.dataset.scroll = ''; foot.append(talkB, openB); page.append(top, line, kept, foot, words, host, back, lid); doc.body.append(page);
  const show = (e, on) => e.classList.toggle('off', !on);

  let open = false, at = 'mind', leaving = null, inside = null, painting = false, dark_ = false, busy = 0, talking = false, listing = false, breaths = 0, was = 0, sung = 0, asked = 0, home = null, way = 1, tnow = 0, yaw0 = 0, pitch0 = 0, level0 = 0, calm = 0, told = 0, pending = 0, ahead = 0, ph = 0, shownL = 0, tick = 0, api_pause = false;
  const dream = createDream(G); dream.host = page; dream.minds = () => memories('mind', 4); const touched = {};
  dream.onSay = (D, t, secs) => { if (asking > 0) wanted = [t, secs]; else tell(t, secs); }; dream.onWords = () => openWords(); dream.onInk = k => page.classList.toggle('ink', !!k); dream.onTouch = (D, t) => { unask(); const id = `${at}:${t.id}`; if (t.by && G.time - (touched[id] ?? -99) > 60) { touched[id] = G.time; F.change(relief(F, typeof t.by === 'string' ? parse(t.by) : t.by, G.me), { who: G.me, key: 'dream:' + id, why: t.why }); } G.emit('mind', 'memory', id); };
  // an answer with a question in it stays until somebody says more, touches something, goes on, or twenty seconds are over. What the place wanted to say meanwhile comes after it
  let asking = 0, wanted = null; const unask = late => { if (!asking && !talkB.classList.contains('ask')) return; asking = 0; talkB.classList.remove('ask'); dream.linger(0); told = min(told, .01); const w = wanted; wanted = null; if (late && w) setTimeout(() => { if (inside && !busy && !talking && !asking) tell(...w); }, 700); };
  const tell = (t, secs = 5.5) => { line.textContent = word(t); show(line, true); told = secs; };
  const device = () => G.raw?.device === 'pad' ? 'pad' : G.raw?.device === 'touch' || matchMedia('(pointer: coarse)').matches ? 'touch' : 'keys';
  const said_ = {}, greet = id => { const L = FEEL[id].hi; said_[id] = ((said_[id] ?? floor(random() * 3) - 1) + 1) % L.length; return L[said_[id]]; };
  const wakeUp = () => { calm = 0; page.classList.add('awake'); top.classList.remove('calm'); };
  const settle = () => { const q = busy || talking || listing; show(top, !busy && !talking); show(foot, !q); show(words, listing); show(back, listing); page.classList.toggle('quiet', !!(talking || listing)); talkB.hidden = at === 'mind'; show(kept, !q && at !== 'mind' && kept.has && !dream.place?.things.some(t => t.words && (!t.when || t.when()))); if (q) show(line, false); lid.style.display = G.third?.el ? 'none' : ''; dream.dim(listing ? .30 : talking ? .42 : 1); dream.held = talking || listing; };
  // the whole rule in one line. It is told once, on the first visit, and never again
  const HOW = () => device() === 'touch' ? 'Swipe down to go deeper, sideways for the next feeling, up to go back.' : 'Down goes deeper, left and right to the next feeling, up goes back.';
  // whoever goes into a feeling feels it more at first: it rises, and then staying and talking make it softer. Coming back soon wakes it only a little
  const woke = {}, wake_ = id => { const e = F.by[id]; if (!e) return; const n = G.time - (woke[id] ?? -999), k = n < 60 ? .25 : n < 180 ? .6 : 1; woke[id] = G.time; F.change({ [id]: min(e.up ? .10 : .15, max(0, .50 - F.level(id, G.me))) * k }, { who: G.me, key: 'mind:in', quiet: true }); };
  function land(id) { wake_(id);
    at = id; page.classList.toggle('ink', !!dream.place?.inked); const m = id === 'mind'; name.textContent = m ? 'On your mind' : F.by[id].name; hi.textContent = m ? S.mind?.way ? '' : HOW() : greet(id); live.style.display = m ? 'none' : ''; if (!m) { const c = `rgb(${F.by[id].colour.map(v => round(110 + 145 * v)).join()})`; for (const w of waves) w.setAttribute('stroke', c); S.mind ??= {}; if (told_) S.mind.way = 1; told_ = false; } else told_ = !S.mind?.way;
    page.setAttribute('aria-label', `Eyes closed. ${name.textContent}`); talkB.textContent = 'Talk to it'; said(); breaths = 0; was = dream.phase; asked = 0; ahead = 1; shownL = F.level(m ? 'gratitude' : id); told = 0; show(line, false); unask(); fresh = m ? 10 : 7; hi.classList.remove('gone'); page.classList.add('greet'); live.classList.remove('known'); wakeUp(); hint = S.mind?.way ? 0 : m ? 6 : 5; settle(); G.emit('mind', 'at', id);
  } let hint = 0, told_ = false, fresh = 0;

  // whoever comes to the bottom of a feeling takes something with them: a hard one gets really softer, the more the louder it was, a good one grows. The third eye shows it when the eyes open
  const deep = {}; G.on('mind', (s, id, n) => { const e = F.by[id]; if (s === 'deep' && inside && !busy && !talking) settle(); if (s !== 'deep' || n !== 3 || !e || G.time - (deep[id] ?? -999) < 90) return; deep[id] = G.time; const l = F.level(id, G.me); F.change(e.up ? { [id]: .03 + .15 * (1 - l) } : relief(F, { [id]: -(.05 + .40 * max(0, l - F.rest[id])), gratitude: .04 }, G.me), { who: G.me, key: 'mind:deep' }); });

  // ==== from place to place: always through a thing
  async function go(id, dir = 1) {
    if (!open || !inside || leaving || !RING.includes(id)) return; if (id === at && !busy) return; if (busy) { pending = id; return; } busy = 1; pending = 0; close(); settle(); let there = false; try { there = await dream.go(id, dir); } catch (e) { console.error('mind', e); } finally { busy = 0; } if (leaving || !open) return; if (!there && dream.at === at) { pending = 0; settle(); tell('Not yet. Try again in a moment.'); return; } land(dream.at ?? at); if (pending) { const d = pending; pending = 0; RING.includes(d) ? go(d) : move(d); }
  }
  // one rule everywhere. down: a layer deeper, and from the third into the next feeling. up: back to the threshold, and from there the eyes open. next, prev (sideways): another feeling
  // the bottom of a feeling is what one came for: a swipe down that comes too soon after arriving there is kept, and goes on when the picture has had its moment
  const STAY = 8; let low = { id: 0, t: -99 }, soon = 0; G.on('mind', (s, id, n) => { if (s === 'deep' && n === 3) low = { id, t: G.time }; else soon = 0; });
  const early = d => { const left = low.t + STAY - G.time; if (d !== 'down' || at === 'mind' || dream.depth < 3 || low.id !== at || left <= 0) { soon = 0; return false; } if (!soon) { const k = soon = {}; G.wait(left + .05).then(() => { if (soon !== k) return; soon = 0; if (open && inside && !leaving && !busy && !talking && !listing && dream.depth === 3 && at === low.id) move('down'); }); } return true; };
  const move = d => { if (busy) { pending = d; return; } if (early(d)) return; unask(); const i = RING.indexOf(at), n = RING.length; wakeUp(); if (d === 'up') return at === 'mind' ? leave() : go('mind', -1); if (d === 'down' && at !== 'mind' && dream.depth < 3) { S.mind.way = 1; hint = 0; dream.down('swipe'); return; } const k = way = d === 'prev' ? -1 : 1; return go(RING[(i + k + n) % n], k); };
  // lids and passages keep to the time that truly went by, also where pictures come slowly
  const real = (t => dt => { const n = performance.now(), d = (n - t) / 1000; t = n; return max(dt, min(d, .16)); }), over = (s, f) => new Promise(r => { let k = 0; const T = real(performance.now()), o = G.addUpdate(dt => { k += T(dt) / s; f(ease(min(1, k))); if (k >= 1) { o(); r(); } }); });
  let away = []; const veil = on => { for (const o of away) o.visible = true; away = on ? (dream.place?.things ?? []).filter(t => t.words && t.object?.visible).map(t => t.object) : []; for (const o of away) o.visible = false; };   // away: the same sentences in the place itself, out of sight while the list is read or somebody speaks
  function close() { if (!listing) return false; listing = false; veil(false); settle(); return true; }
  back.onclick = close; openB.onclick = () => leave(); lid.onclick = () => leave();

  // ==== the words that were said here before
  const list = () => { try { return at === 'mind' ? [] : G.words?.list?.(at) ?? []; } catch { return []; } }, day = w => { if (w.day) return typeof w.day === 'number' ? `day ${w.day}` : w.day; const d = new Date(+w.t < 1e11 ? NaN : +w.t); if (isNaN(d)) return ''; const n = round((new Date().setHours(0, 0, 0, 0) - new Date(d).setHours(0, 0, 0, 0)) / 864e5); return n <= 0 ? 'today' : n === 1 ? 'yesterday' : n < 7 ? DAYS[d.getDay()] : d.toLocaleDateString(undefined, { day: 'numeric', month: 'long' }); }, whose = w => ({ him: G.him.name, her: G.her.name })[w.who?.id ?? w.who] ?? '';
  function said() { const L = list(), w = L.reduce((a, b) => !a || +b.t >= +a.t ? b : a, null); kept.has = !!w; if (!w) { kept.replaceChildren(); return; } const q = el('q', ''), i = el('small', ''); q.textContent = w.text; i.textContent = L.length > 1 ? `${day(w)}, and ${L.length - 1} more` : day(w); kept.replaceChildren(q, i); kept.setAttribute('aria-label', 'What you said here before'); }
  function openWords() { const L = [...list()].sort((a, b) => +b.t - +a.t); if (!L.length) return; words.replaceChildren(...L.map(w => { const p = el('p', '', '<span></span><button type="button">Let go</button>'), s = p.firstChild, m = el('small', ''); s.textContent = w.text; m.textContent = [whose(w), day(w)].filter(Boolean).join(', '); s.append(m); p.lastChild.onclick = () => { if (p.classList.contains('gone')) return; p.classList.add('gone'); G.audio?.play('chime', { gain: .25 }); try { G.words.remove(at, w.t); } catch (e) { console.error('words', e); } dream.forget(w); const b = F.by[at]; F.change(relief(F, b.up ? { [at]: .02 } : { [at]: -.04 }, G.me), { who: G.me, key: 'mind:let go' }); setTimeout(() => { p.remove(); said(); if (listing && !words.childElementCount) close(); }, 1000); }; return p; })); words.scrollTop = 0; listing = true; veil(true); settle(); }
  kept.onclick = openWords;
  async function talk() {
    if (at === 'mind' || talking || leaving || busy) return; close(); unask(); wanted = null; const id = at; talking = true; veil(true); host.replaceChildren(); settle(); const L = FEEL[id].ask;
    try { const r = await Promise.race([Promise.resolve(G.talk?.({ id, prompt: L[asked++ % L.length], who: G.me.id, host, colour: F.by[id].colour })).catch(e => { console.error('talk', e); return null; }), new Promise(r => { stopTalk = v => { r(v); try { G.talk?.close?.(); } catch (e) { console.error('talk', e); } }; })]); veil(false); if (r?.text && at === id && !leaving) { let a = ''; if (!r.heavy) { try { a = G.talk.answer?.(id, r.text, G.me.id) ?? ''; } catch (e) { console.error('talk', e); } talkB.textContent = 'Say more'; } talking = false; tell(r.heavy ? 'I’m glad you said it. Please say it to somebody close to you, too.' : a || 'It heard you.', 21); asking = 20; dream.linger(20); if (!r.heavy) talkB.classList.add('ask'); G.emit('mind', 'said', id); let own; try { own = dream.place?.place?.said?.(r); } catch (e) { console.error('dream', e); } if (own !== true && !r.heavy && dream.depth < 3) { const D = dream.place, n = D.depth; answer = () => dream.after(3.6).then(() => { if (dream.place === D && D.depth === n) dream.down('said'); }); } } }
    finally { stopTalk = null; talking = false; veil(false); host.replaceChildren(); if (open && at === id) { said(); answer?.(); answer = null; const l = !line.classList.contains('off'); settle(); if (l) show(line, true); } }
  } let stopTalk = null, answer = null; talkB.onclick = talk;

  // ==== the finger: a drag looks round, a tap touches, a flick goes on (input.js finds the flick; what it turned is taken back)
  let f0 = null; page.addEventListener('pointerdown', e => { if (!inside || busy || e.target.closest('button,input,textarea,a,.words,.host')) return; wakeUp(); f0 = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), far: 0 }; dream.hold(true); });
  page.addEventListener('pointermove', e => { if (f0?.id !== e.pointerId) return; const dx = e.clientX - f0.x, dy = e.clientY - f0.y; f0.x = e.clientX; f0.y = e.clientY; f0.far = max(f0.far, hypot(e.clientX - f0.x0, e.clientY - f0.y0)); if (f0.far > 7) dream.look(dx, dy); });
  const up = e => { if (f0?.id !== e.pointerId) return; const f = f0; f0 = null; dream.hold(false); if (e.type === 'pointerup' && f.far < 11 && performance.now() - f.t < 600 && inside && !busy && !talking && !listing) dream.tap(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); }; page.addEventListener('pointerup', up); page.addEventListener('pointercancel', up);
  page.addEventListener('wheel', () => wakeUp(), { passive: true });

  // ==== every frame
  let turn = -1; function frame(dt, i) {
    look_(); if (!open) { input.flick = can() ? 'walk' : null; if (i.press.has('mind')) enter(); else if (i.press.has('shut')) { restore(); enter(); } return; }
    input.flick = 'mind'; C.yaw = yaw0; C.pitch = pitch0; if (G.quality && G.quality.level < level0) G.quality.set(level0); { const n = performance.now(), d = (n - tnow) / 1000; tnow = n; if (painting && !api_pause) dream.frame(min(dt, .1), d); }
    if (!inside || leaving) return; const p = i.press, typing = !!doc.activeElement?.closest?.('input,textarea,[contenteditable]');
    if (!busy && !talking && !typing && (i.lookX || i.lookY)) { dream.look(-(i.lookX || 0) * 420, -(i.lookY || 0) * 420); if (abs(i.lookX) + abs(i.lookY) > .002) wakeUp(); }
    if (p.size) wakeUp(); if (p.has('mind')) leave();
    else if (talking || typing) { if (p.has('open') && !typing && !G.talk?.guard?.()) stopTalk?.(null); }
    else if (listing) { for (const k of ['back', 'open', 'shut', 'next', 'prev', 'up', 'down', 'left', 'right', 'ok']) if (p.has(k)) { close(); break; } }
    else { const flick = p.has('shut') || p.has('open') || p.has('next') || p.has('prev'); if (flick) dream.unlook(); if (p.has('shut') || p.has('down')) move('down'); else if (p.has('next') || p.has('right')) move('next'); else if (p.has('prev') || p.has('left')) move('prev'); else if (p.has('open') || p.has('up')) move('up');
      else if (p.has('back')) leave(); else if (p.has('y')) talk(); else if (p.has('ok') && !busy) { const a = doc.activeElement; if (page.contains(a) && a.matches('button')) { if (device() === 'pad') a.click(); } else { const L = dream.reach(); if (L.length) { turn = (turn + 1) % L.length; dream.touch(L[turn]); } } } }
    sung -= dt; if (sung < 0) { sung = 30; G.audio?.music?.('tender'); }
    if (busy) return; if (fresh > 0 && !listing && !talking && (fresh -= dt) <= 0) { page.classList.remove('greet'); hi.classList.add('gone'); live.classList.add('known'); } if (asking > 0 && !talking && (asking -= dt) <= 0) unask(true); calm += dt; if (calm > 5.5 && !talking && !listing) { page.classList.remove('awake'); top.classList.add('calm'); } if (told > 0 && (told -= dt) <= 0) show(line, false); if (hint > 0 && told <= 0 && !talking && !listing && (hint -= dt) <= 0) { (S.mind ??= {}).way = 1; if (at !== 'mind') tell(HOW(), 6); } if (ahead > 0 && (ahead -= dt) <= 0) { if (dream.settled) dream.ahead(RING[(RING.indexOf(at) + (at === 'mind' ? 1 : way) + RING.length) % RING.length]); else ahead = .3; }   // the next one is got ready as soon as this one is complete: the way one went last, one goes on
    // breathing: in for four, out for six. Whoever stays feels it change
    const b = dream.phase; if (b < was && at !== 'mind' && !talking) { breaths++; const u = F.by[at].up; F.change(relief(F, { [at]: u ? .02 : -.03 }, G.me), { who: G.me, key: 'mind:breath', quiet: true }); if (breaths === 2 && told <= 0) { const M = S.mind ??= {}, k = u ? 'grew' : 'eased'; if (!M[k]) { M[k] = 1; tell(u ? 'You stayed, and it grew a little.' : 'You stayed, and it got a little softer.'); } } } was = b;
    if (at !== 'mind' && !(tick++ & 1)) bar(dt * 2);
  }
  function bar(dt) { const e = F.by[at], w = e.wave, L = F.level(at); shownL += (L - shownL) * (1 - exp(-2.2 * dt)); ph += dt * (w.rate * 1.2 + .5) * (still ? .25 : 1); const X = 6 + 178 * shownL, n = 40; let d = ''; for (let i = 0; i <= n; i++) { const x = 6 + (X - 6) * i / n, k = (x - 6) / 178, a = 2 * PI * max(2, w.n * .8) * k - ph, s = sin(a), y = 13 - min(4.4, 1 + 16 * w.amp * (.35 + shownL)) * sat(k * 16) * sat((X - x) / 20) * ((s + (2 / PI * Math.asin(s) - s) * w.sharp) * .8 + .35 * sin(a * .43 + 1)); d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); } for (const q of waves) q.setAttribute('d', d); const r = 6 + 178 * F.rest[at]; mark.setAttribute('d', `M${r} 3V24`); usual.setAttribute('x', r); much.setAttribute('x', X + 12); const l = LOUD[min(4, floor(shownL * 5))]; if (much.textContent !== l) much.textContent = l; }
  const LOUD = ['quiet', 'a little', 'there', 'strong', 'huge'];
  // the way they looked before the flick: what the finger turned is taken back
  const trail = []; const look_ = () => { if (open) return; const n = performance.now(); trail.push([n, C.yaw, C.pitch]); while (trail.length > 2 && n - trail[1][0] > 900) trail.shift(); }, restore = () => { const f = input.flicked - 8; let q = trail[0]; for (const p of trail) if (p[0] <= f) q = p; if (q) { C.yaw = q[1]; C.pitch = q[2]; } };
  const drive = () => { if (home) { cam.position.copy(home.p); cam.quaternion.copy(home.q); cam.fov = home.f; cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); } };
  const home_ = views.draw; views.draw = (c, all_) => { if (dark_) return dream.taste(12); if (!painting) return home_(c, all_); try { dream.draw(); } catch (e) { console.error('mind', e); painting = false; leave(true); } };

  // ==== shutting and opening
  let swapping = false; if (G.swap) { const swap = G.swap; G.swap = async (...a) => { if (open || swapping) return; swapping = true; try { return await swap(...a); } finally { swapping = false; } }; }
  const seated = () => ui.choosing && G.interact.busy && !!G.moves?.seated?.(G.me);
  const can = () => !open && G.mode === 'walk' && (seated() || !ui.choosing && !G.interact.busy && !G.driveCam) && !swapping && !G.trade?.on && !G.talk?.open && !G.fight?.now && !/arrive|fight/.test(G.demons?.current?.state ?? '');
  const lidsEl = doc.getElementById('lids'), uiEl = doc.getElementById('ui'), veiled = (k, s) => { if (lidsEl) { lidsEl.style.transition = `opacity ${s}s`; lidsEl.style.opacity = k; } };
  function enter(id, o) { if (open) { if (id && id !== at) go(id); return Promise.resolve(true); } if (!can()) return Promise.resolve(false); if (seated()) return new Promise(done => { session(RING.includes(id) ? id : 'mind', done, o, true); }); return new Promise(done => { G.interact.run({ id: 'mind', use: () => session(RING.includes(id) ? id : 'mind', done, o) }); if (!open) done(false); }); }
  let left = Promise.resolve(), leftNow = () => {}; function leave(now_) { if (open && !leaving && (now_ === true || !talking || !G.talk?.guard?.())) { leaving = true; stopTalk?.(null); wake?.(); } return left; } let wake = null;
  async function session(id, done, o, sits) {
    const cam0 = G.driveCam; if (sits) ui.held = true; open = true; leaving = null; inside = null; left = new Promise(r => { leftNow = r; }); const me = G.me, oth = G.other, s = still ? .16 : .46, mode = G.mode, lock = input.lock; yaw0 = C.yaw; pitch0 = C.pitch; level0 = G.quality?.level ?? 0; G.mode = 'busy'; input.flick = 'mind'; let ok = false;
    try {
      G.emit('mind', 'close'); ui.hush(); input.lock = false; input.release(); page.classList.add('on', 'dark'); settle(); if (oth) oth.shut = 1; const built = dream.enter(id, o);   // it is built while the lids fall; people are taken only once their eyes are shut
      await over(s, k => { ui.lids(1 - k); me.shut = k; }); ui.lids(0); me.shut = 1; dark_ = true; if (uiEl) uiEl.style.visibility = 'hidden';
      home = { p: cam.position.clone(), q: cam.quaternion.clone(), f: cam.fov }; busy = 0; pending = 0; listing = talking = false; at = id; sung = 0; G.driveCam = drive; if (!await built) throw new Error('nothing to see'); dark_ = false; painting = true; addEventListener('resize', resized); dream.resize();
      await G.wait(.05); veiled(0, still ? .2 : .7); page.classList.remove('dark'); inside = true; land(id); page.focus({ preventScroll: true }); G.audio?.play('bowl', { gain: .4 }); ok = true; done(true); await new Promise(r => { wake = r; if (leaving) r(); });
      page.classList.add('dark'); dream.dim(0); veiled(1, still ? .15 : .4); await G.wait(still ? .16 : .42);
    } catch (e) { console.error('mind', e); } finally {
      const safely = f => { try { f(); } catch (e) { console.error('mind', e); } }; leaving = true; inside = null; wake = null; painting = dark_ = false; if (G.driveCam === drive) G.driveCam = cam0 ?? null; safely(() => { removeEventListener('resize', resized); dream.leave(); }); safely(() => { page.classList.remove('on', 'dark', 'quiet', 'awake'); host.replaceChildren(); if (page.contains(doc.activeElement)) doc.activeElement.blur(); G.canvas.focus({ preventScroll: true }); });
      if (uiEl) uiEl.style.visibility = ''; if (lidsEl) lidsEl.style.transition = lidsEl.style.opacity = ''; safely(() => { if (home) { drive(); if (G.quality && G.quality.level < level0) G.quality.set(level0); } }); home = null; C.yaw = C.y2 = yaw0; C.pitch = C.p2 = pitch0; input.lock = lock; if (oth) oth.shut = 0;
      try { ui.lids(0); me.shut = 1; await G.wait(.1); await over(still ? .16 : .75, k => { ui.lids(k); me.shut = 1 - min(1, k * 1.15); C.yaw = yaw0; C.pitch = pitch0; }); } catch (e) { console.error('mind', e); } finally { ui.lids(1); me.shut = 0; if (G.mode === 'busy') G.mode = mode; open = false; leaving = null; at = 'mind'; input.flick = null; safely(() => G.audio?.music?.('home')); G.emit('mind', 'open'); if (sits) ui.held = false; if (!ok) done(false); leftNow(); }
    }
  }
  const resized = () => { try { dream.resize(); } catch (e) { console.error('mind', e); } };
  // for tests: straight to a place
  async function direct(id, o = {}) { if (!open) return enter(id, o); if (busy || leaving) return false; busy = 1; settle(); try { dream.leave(); await dream.enter(id, o); } finally { busy = 0; } land(id); return true; }

  input.swipe?.(page); page.addEventListener('touchmove', e => { if (!e.target.closest?.('[data-scroll],input,textarea')) e.preventDefault(); }, { passive: false });
  G.addUpdate(frame);
  G.mind = { get open() { return open; }, get at() { return at; }, get depth() { return dream.depth; }, can, enter: id => enter(id), leave, go: id => go(id, RING.indexOf(id) >= RING.indexOf(at) ? 1 : -1), memories, talk, dream: direct, engine: dream, get pause() { return api_pause; }, set pause(v) { api_pause = v; }, get still() { return !!inside && !busy; } };
}
