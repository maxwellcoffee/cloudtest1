// Every line the story can say. Words only; story.js decides when.
// Who speaks: H Max, K Kuan Yin, M whoever you are looking through, O the other one, '-' nobody (a quiet line of narration).
// A line may differ by what is in the player's hands: { pad, keys, touch }. {o} is the other one's name, {his} his/her.
// An exchange is a list of [who, line]. No line is ever said twice in a session, so an exchange heard before is simply skipped.
export default {
  // ================ waking up, at the mirror
  morning: [
    [['H', 'Careful. There’s a beautiful woman behind that glass.'], ['K', 'I know. She blinked first.'], ['H', 'Good morning to both of you, then.']],
    [['K', 'Is my hair doing what I think it’s doing?'], ['H', 'It’s doing something. I’m on its side.'], ['K', 'Traitor. Good morning.']],
    [['H', 'Good morning, you two.'], ['K', 'One of us is still asleep. Don’t wake her.'], ['H', 'Which one?'], ['K', 'The one who has to make the tea.']],
  ],
  wish: {
    prompt: 'No plans, no phones. What kind of day is it?',
    options: [['slow', 'A slow one'], ['silly', 'A silly one'], ['honest', 'An honest one']],
    slow: [['H', 'Slow. I’ve been in training for this my whole life.']],
    silly: [['H', 'Silly. Then I’ll just carry on as usual.']],
    honest: [['H', 'Honest. Fine. There was one tangerine left, and I ate it.'], ['K', 'I know. I count them.']],
  },
  teach: {
    walk: [['O', { pad: 'Feet first, then. Left stick walks, right stick looks around.', keys: 'Feet first, then. W, A, S, D to walk, drag the mouse to look around.', touch: 'Feet first, then. Drag on the left to walk, on the right to look around.' }], ['M', 'You say that as if I’m new here.'], ['O', 'Everybody’s new here before breakfast.']],
    touch: [['O', { pad: 'And when a small light settles on something, press X. The house likes to be touched.', keys: 'And when a small light settles on something, press E. The house likes to be touched.', touch: 'And when a small light settles on something, tap it. The house likes to be touched.' }]],
    swap: [['O', { pad: 'Want to see it from where I stand? Left bumper, and we trade eyes.', keys: 'Want to see it from where I stand? Press C, and we trade eyes.', touch: 'Want to see it from where I stand? Tap me, and we’ll trade eyes.' }]],
    view: [['O', { pad: 'If you’d rather look out of your own eyes, press Y. Press it again to float.', keys: 'If you’d rather look out of your own eyes, press V. Press it again to float.' }]],
  },
  swapped: {
    him: [['K', 'Well? How’s the weather up there?'], ['H', 'I can see the top of the fridge. We’re never telling anyone.']],
    her: [['H', 'And? Miss my knees?'], ['K', 'How do you walk on those? They’re a rumor.']],
  },
  mornings: {   // waking again after a day that ended
    2: [['H', 'You talked in your sleep.'], ['K', 'What did I say?'], ['H', '“Not the good sword.”'], ['K', 'Well. It’s a very good sword.']],
    3: [['K', 'Same mirror. Same two.'], ['H', 'Not quite the same two.'], ['K', 'No. Not quite.']],
    4: [['H', 'Good morning, trouble.'], ['K', 'Good morning, other trouble.']],
  },
  stillLit: [['H', 'The lights over the stove are still on. I looked before I looked for coffee.']],

  // ================ the first time they linger in a room, and the first steps outside
  rooms: {
    movement: [['H', 'One of us should use the trampoline before lunch.'], ['K', 'One of us did. At six.']],
    dining: [['K', 'Look how still the table holds. It’s listening.'], ['H', 'It’s a table, love.'], ['K', 'That’s what makes it so good at it.']],
    kitchen: [['H', 'I dreamt about this kitchen.'], ['K', 'What happened?'], ['H', 'Somebody washed the skillet.'], ['K', 'So it was a fantasy.']],
    hall: [['K', 'Morning, ladies.'], ['H', 'They never say it back.'], ['K', 'They’re underwater. Give them time.']],
    bathroom: [['H', 'I’d like it on record that the towels are fine.'], ['K', 'Nobody said a word about the towels.']],
    office: [['K', 'It always feels like it’s about to rain in here.'], ['H', 'That’s the forest. Or the printer.']],
    bedroom: [['H', 'The bed’s still warm. I vote we go back.'], ['K', 'You voted that yesterday. It passed.']],
  },
  outside: {
    first: [['K', 'Oh. That air.'], ['H', 'Sage, dust, and nothing to do. My favorite.']],
    back: [['K', 'Look back a second. That’s where we keep everything.'], ['H', 'It looks so small from here.'], ['K', 'It is small. That’s why we keep bumping into things.']],
    prints: [['H', 'Two sets of footprints. Look how mine wander.'], ['K', 'You were looking at me.'], ['H', 'I was.']],
    arms: [['H', 'That one’s got its arms up again.'], ['K', 'They all do. Nobody’s ever told them to calm down.']],
    wreck: [['H', 'Has that always been there?'], ['K', 'Something landed badly, a long time ago.'], ['H', 'It makes good shade now.']],
    gate: [['K', 'Somebody else’s front door.'], ['H', 'They left it open. I like them already.']],
    home: [['H', 'Half the desert just came in with us.'], ['K', 'Let it. It lives here too.']],
  },
  tree: {
    label: 'The Joshua tree', prompt: 'It was here before the road.',
    options: [['ask', 'Ask what it has seen'], ['palm', 'Put a hand on it'], ['stand', 'Stand under it together']],
    ask: [['K', 'It says: mostly weather.'], ['H', 'That’s what I say too, when I’ve just met someone.']],
    palm: [['H', 'Rough. Warm on the sunny side.'], ['K', 'I know somebody like that.']],
    stand: [['K', 'Don’t move. We look like one of them.'], ['H', 'My arms are already getting tired.'], ['K', 'So are theirs. Look at them.']],
    again: [['H', 'Hello again, tall one.'], ['K', 'It leaned. Did you see? It leaned.']],
  },

  // ================ when the player stands about. Said by the other one. key: skipped once that has been done
  idle: [
    { key: 'living:stove', H: 'The stove’s gone cold. You light it, I’ll supervise.', K: 'The stove is cold. One match, and you’re a hero.' },
    { key: 'living:feel', H: 'We haven’t said good morning to the sign. The one word, on the stove.', K: 'Come and say good morning to the sign. The one word, on the stove.' },
    { key: 'kitchen:tea', H: 'If somebody made tea, I’d drink it. That’s all I’m saying.', K: 'I can hear the kettle not boiling from here.' },
    { key: 'movement:silk', H: 'That silk in the big room’s just hanging there. Like us.', K: 'The silk in the big room wants somebody to swing in it. I asked.' },
    { key: 'dining:drawing', H: 'Two pencils and one sheet of paper, on the table. Just so you know.', K: 'Draw something with me. The paper’s already on the table.' },
    { key: 'hall:shell', H: 'The shell in the hall takes worries. No receipt needed.', K: 'You could give the shell in the hall something. It isn’t picky.' },
    { key: 'office:letter', H: 'There’s a letter in the office that nobody’s written yet.', K: 'Somebody in the office is waiting for a letter. Could be anybody.' },
    { key: 'living:couch', H: 'There’s an orange couch over there with our shape in it.', K: 'Sit with me. The couch has kept our places.' },
    { key: 'outside', H: 'The Joshua trees are having their good hour. Front door’s right there.', K: 'Come outside with me. The light’s showing off on the Joshua trees.' },
    { key: 'porch:bench', H: 'There’s a bench out front, and a lot of nothing to look at.', K: 'The porch bench is in the sun. I’d like us to be, too.' },
  ],
  stillness: [
    [['K', 'We can also just stand here. I like here.'], ['H', 'Standing’s good. Underrated.']],
    [['H', 'I’m not in a hurry. Are you?'], ['K', 'I left mine in the car.']],
    [['K', 'Hear that?'], ['H', 'No.'], ['K', 'Me neither. Lovely, isn’t it?']],
  ],

  // ================ now and then, between things. at: 'in' | 'out' | a room; bond, healed: from then on
  banter: [
    { at: 'out', say: [['H', 'What are you thinking about?'], ['K', 'Whether lizards get bored.'], ['H', 'Do they?'], ['K', 'They lie on a hot rock all day with no mail. No.']] },
    { say: [['K', 'You’re humming.'], ['H', 'I’m not.'], ['K', 'You’re humming the refrigerator.']] },
    { at: 'living', say: [['H', 'Do you think the tree knows it’s indoors?'], ['K', 'I think it brags about it to the others.']] },
    { at: 'out', say: [['K', 'I like you in this light.'], ['H', 'This light’s nice to everybody.'], ['K', 'I didn’t say everybody.']] },
    { at: 'in', say: [['H', 'I had a thought, and it’s gone.'], ['K', 'Was it a good one?'], ['H', 'It had good shoes on.']] },
    { at: 'living', say: [['K', 'If you were furniture, you’d be that couch.'], ['H', 'Loud and comfortable.'], ['K', 'I was going to say, hard to get past.']] },
    { say: [['H', 'Did we have plans today?'], ['K', 'This is them.']] },
    { at: 'in', say: [['H', 'Nobody’s knocked all day.'], ['K', 'The hummingbird did.'], ['H', 'The hummingbird lives here.']] },
    { at: 'out', say: [['K', 'Do your radio voice.'], ['H', 'You’re listening to Desert FM. It’s still sunny.']] },
    { at: 'out', say: [['H', 'You’ve got sand in your eyebrow.'], ['K', 'It’s not sand. It’s a look.']] },
    { say: [['K', 'Quiet, isn’t it?'], ['H', 'I was being quiet on purpose.'], ['K', 'I noticed. It was very loud.']] },
    { at: 'in', say: [['K', 'Who left this mug here?'], ['H', 'An earlier version of me.'], ['K', 'I liked him. He was messy, but I liked him.']] },
    { healed: 1, say: [['H', 'Where are we keeping the swords?'], ['K', 'With the umbrellas.'], ['H', 'We live in a desert.'], ['K', 'Exactly. There’s room.']] },
    { healed: 1, say: [['K', 'Do you feel any different?'], ['H', 'Five pounds lighter. You?'], ['K', 'Same weight. Fewer corners.']] },
    { healed: 2, say: [['H', 'Which one was hardest?'], ['K', 'The one that sounded like me.'], ['H', 'Funny. I thought it sounded like me.']] },
    { healed: 4, say: [['H', 'I kept thinking they’d come to wreck the house.'], ['K', 'I think they grew up in it.']] },
    { healed: 6, say: [['K', 'You didn’t reach for a sword that time. Not at first.'], ['H', 'My arm was tired.'], ['K', 'Your arm was wise.']] },
    { bond: 4, say: [['H', 'I’d like to file a compliment.'], ['K', 'With which department?'], ['H', 'You.'], ['K', '…Approved.']] },
    { bond: 8, say: [['K', 'I used to think home was a place.'], ['H', 'And now?'], ['K', 'Now it’s a place with you making noise in it.']] },
  ],
  // growing closer
  closer: [
    { bond: 2.5, how: 'hand', say: [['O', 'Give me your hand. No reason.'], ['M', 'There’s always a reason.'], ['O', 'It was empty.']] },
    { bond: 6, how: 'hug', say: [['O', 'Come here a second.']], after: [['M', 'That was more than a second.'], ['O', 'I can’t count and do that.']] },
    { bond: 11, how: 'hand', say: [['K', 'We’re good at this.'], ['H', 'At what?'], ['K', 'Staying in the room.']] },
  ],

  // ================ things done earlier that come back. did: 'room:thing' or 'room:thing=choice' (all of them), after: seconds since, at: where, gap: seconds
  echoes: [
    { did: ['kitchen:tea=mint'], at: 'out', say: [['K', 'The sage out here tastes like that tea.'], ['H', 'You licked the desert?'], ['K', 'I breathed in. Mostly.']] },
    { did: ['dining:tea=cacao'], after: 70, say: [['H', 'Oh. There it is. The chili.'], ['K', 'I told you. It likes an entrance.']] },
    { did: ['living:pillow=throw'], after: 120, at: 'in', say: [['O', 'I haven’t forgotten the cushion.'], ['M', 'Nobody forgets the cushion.']] },
    { did: ['hall:laundry=ignore'], after: 90, at: 'in', say: [['H', 'The laundry basket’s still there. I can feel it looking.'], ['K', 'Don’t make eye contact.']] },
    { did: ['hall:laundry=search'], after: 60, at: 'living', say: [['H', 'Found it.'], ['K', 'The sock?'], ['H', 'In the couch. It’s been living its own life.']] },
    { did: ['office:fort=inside'], after: 100, say: [['H', 'That fort’s the best room in the house.'], ['K', 'Don’t say it so loud. The other rooms.']] },
    { did: ['office:letter=beloved', 'office:letter_end=kept'], after: 80, say: [['O', 'That letter. Is it still under the globe?'], ['M', 'Don’t you dare.'], ['O', 'I’m only asking how the globe is.']] },
    { did: ['office:letter=beloved', 'office:letter_end=bird'], after: 80, say: [['O', 'A paper bird landed by my shoe. I didn’t unfold it.'], ['M', 'You could. It was flying to you.']] },
    { did: ['dining:candle=love'], after: 60, say: [['K', 'I said the name, by the way. Inside.'], ['H', 'I know. I saw the candle lean.']] },
    { did: ['dining:flowers=gift'], after: 70, say: [['O', 'I’m still wearing the flower. I forgot, and then I remembered.'], ['M', 'I didn’t forget once.']] },
    { did: ['living:cards=give'], after: 90, say: [['O', 'Your card’s still in my pocket. I’ve read it twice.']] },
    { did: ['living:stove=lit'], after: 60, at: 'living', back: 1, say: [['H', 'Smell that? The fire waited up for us.']] },
    { did: ['living:porchlight=on'], at: 'porch', far: 1, say: [['K', 'There’s our porch light.'], ['H', 'Somebody must live there.'], ['K', 'Two somebodies.']] },
    { did: ['hall:shell=worry'], healed: ['fear'], at: 'hall', say: [['K', 'The shell’s quieter today.'], ['H', 'So am I.']] },
    { did: ['dining:drawing=demon'], healed: 1, say: [['H', 'It looked better than our drawing.'], ['K', 'It had more hands to help with the shading.']], need: 'shame' },
    { did: ['living:synth=wild'], after: 90, at: 'out', say: [['K', 'I’ve still got that mermaid song in my teeth.']] },
    { did: ['bedroom:clock=off'], after: 80, say: [['H', 'What time is it?'], ['K', 'We fired the clock.'], ['H', 'Right. Good. It had it coming.']] },
    { did: ['bathroom:bath=flower'], after: 70, say: [['H', 'There’s a flower in the bathtub.'], ['K', 'There is.'], ['H', 'I’m only reporting it.']] },
    { did: ['kitchen:sweep=dance'], after: 90, say: [['O', 'That broom’s a better dancer than I am.'], ['M', 'It doesn’t talk while it dances. That helps.']] },
    { did: ['movement:trampoline'], after: 60, at: 'in', say: [['H', 'The floor feels rude now. After the trampoline.']] },
    { did: ['outside:tree=palm'], after: 60, at: 'in', say: [['K', 'I’ve still got the tree on my hands.'], ['H', 'It’s probably telling the others the same thing.']] },
    { did: ['outside:tree=ask'], after: 100, say: [['H', 'Mostly weather, it said.'], ['K', 'It’s shy. We’ll go back.']] },
    { did: ['kitchen:honey=share'], after: 80, say: [['O', 'I’m still sticky.'], ['M', 'I know. It’s how I find you.']] },
    { did: ['living:sheepskin'], after: 80, say: [['K', 'You’ve got sheepskin in your hair.'], ['H', 'It’s keeping me company.']] },
  ],

  // ================ things said earlier that get asked about. The player answers.
  asks: [
    { did: 'living:feel=heavy', after: 170, say: [['O', 'That heavy thing, back at the stove. Is it still with you?']], options: [
      ['Still here. Stay close.', [['O', 'Then that’s the plan for the afternoon. Close.']], 1], ['Lighter than it was', [['O', 'Good. I had the other end.']], .5], ['I forgot about it', [['O', 'Look at you, forgetting things. I’m proud.']], .3]] },
    { did: 'living:feel=light', after: 170, say: [['O', 'You said something light, before. It’s still on your face.']], options: [
      ['You put it there', [['O', 'I’ll take that. I’ll take that and frame it.']], 1], ['Must be the sun', [['O', 'Then the sun and I have the same job.']], .4]] },
    { did: 'living:feel=unsure', after: 170, say: [['O', 'Do you know yet? What’s in you?']], options: [
      ['Tired, I think', [['O', 'Tired has a name now, and it has a couch. Come on.']], .6], ['Happy, and suspicious of it', [['O', 'Let it in. It wiped its feet.']], .8], ['Still no idea', [['O', 'Me neither. I like the company, though.']], .6]] },
    { did: 'dining:tea-ask=quiet', after: 130, say: [['O', 'At the table, I went quiet. You let me.']], options: [
      ['Want to say it now?', [['O', 'I was afraid you’d see I was tired. Then you saw, and it was fine.']], 1], ['Quiet was good too', [['O', 'It was. You’ve got a very comfortable quiet.']], .6]] },
    { did: 'dining:tea-ask=really', after: 150, say: [['O', 'You didn’t try to fix it, back at the table. I noticed.']], options: [
      ['I had to sit on my hands', [['O', 'I saw. Both hands. Very brave.']], .8], ['How is it now?', [['O', 'Still a bit scared. A lot less alone about it.']], 1]] },
    { did: 'office:letter=missed', after: 150, say: [['O', 'You wrote to somebody. I didn’t read it. I just saw your shoulders.']], options: [
      ['Can I tell you about them?', [['O', 'Start anywhere. I’ve got all day, and I brought both ears.'], ['-', 'It takes a while. Nobody looks at a clock.']], 1], ['Not yet', [['O', 'All right. It’ll keep, and so will I.']], .6]] },
    { did: 'office:letter=child', after: 150, say: [['O', 'What were you like, when you were small?']], options: [
      ['Loud', [['O', 'Good. I’d have heard you from my street.']], .7], ['Careful', [['O', 'You can be loud here. I checked with the neighbors. There’s one tortoise.']], .8], ['Always up a tree', [['O', 'That explains the way you look at them.']], .7]] },
  ],

  // ================ asking {o}, by touching {his} shoulder
  partner: {
    options: { take: 'Take my hand', free: 'Let go of hands', ask: 'How are you, really?', eyes: 'Trade eyes with me' },
    H: ['Hungry and happy. In that order, but it’s close.', 'A bit foggy. Better since you asked.', 'Truthfully? I keep waiting for the day to start, and it’s been going for hours.', 'Like a tent with all the poles in.'],
    K: ['Soft today. Don’t tell the agave.', 'A little wobbly. The good kind, like a table with a history.', 'I was somewhere else. I’m back now. Hello.', 'Loved, mostly. Slightly dusty.'],
    healed: { H: 'Sore in the sword arm. Light everywhere else.', K: 'Like a window that somebody finally washed.' },
    hand: { H: [['H', 'Yours are cold.'], ['K', 'Yours are a radiator. That’s why I keep you.']], K: [['K', 'There. That’s better than pockets.']] },
  },

  // ================ the heads
  demon: {
    first: [['H', 'You see that too, right?'], ['K', 'I see it. It’s looking at us as if we owe it something.'], ['O', { pad: 'Let’s not run. Turn to it, and press X.', keys: 'Let’s not run. Turn to it, and press E.', touch: 'Let’s not run. Turn to it, and tap it.' }]],
    second: [['K', 'Another one.'], ['H', 'We know this part. Look at it first.']],
    waiting: [['H', 'It’s still there.'], ['K', 'Good. So are we.']],
    left: [
      [['H', 'It’s gone.'], ['K', 'It went into the next room. That’s not the same thing.']],
      [['K', 'We could have said hello.'], ['H', 'Next time. I’ll bring snacks.']],
      [['H', 'It looked bigger, didn’t it?'], ['K', 'They do that when nobody asks them in.']],
    ],
    visit: [['H', 'We’ve got regulars now.'], ['K', 'It remembered where we live. I think that’s nice.']],
    roof: [['H', 'Did the roof just…'], ['K', 'It’s back. Look.'], ['H', 'Good roof.']],
    force: [['K', 'You can’t win an argument with a feeling.'], ['H', 'I was ahead for a second.']],
    avoid: [['H', 'I really thought it would leave if we were charming.'], ['K', 'It had met charming before.']],
    clean: [['H', 'We didn’t duck once.'], ['K', 'We ducked constantly. We just didn’t lie.']],
    unfinished: [['H', 'I don’t think it’s finished with us.'], ['K', 'Then we’re not finished with it. After some tea.']],
    after: {
      shame: [['K', 'All those hands, and behind them a perfectly nice face.'], ['H', 'That’s what I look like at parties.']],
      fear: [['H', 'It only wanted somebody to take the next shift.'], ['K', 'I’ll take midnight. You take the noise in the car.']],
      unworthy: [['K', 'That crown was never its size.'], ['H', 'I’ve owned sweaters like that.']],
      rage: [['H', 'I didn’t expect to like it.'], ['K', 'It was guarding something. So are you, when you slam the cupboard.'], ['H', '…The cupboard sticks.']],
      jealousy: [['K', 'It asked if some of it was for it.'], ['H', 'I know. I was holding a sword and trying not to cry.']],
      control: [['H', 'It gave me one of its strings. I’ve no idea what it’s tied to.'], ['K', 'Don’t pull it. I think that’s the whole lesson.']],
      abandon: [['K', 'It checked twice that we were still there.'], ['H', 'We were.'], ['K', 'I know. I checked too.']],
      grief: [['K', 'It didn’t really leave, did it?'], ['H', 'No. It just stopped standing in the doorway.']],
      numb: [['H', 'I can feel my toes again.'], ['K', 'It’s always the toes first.']],
    },
  },
  // how a head greets them when something they did or chose has called it: [did, who, line]
  calls: [
    ['wish=slow', 'control', 'You asked for a slow day. I’ve made a schedule for it.'],
    ['wish=silly', 'shame', 'You wanted silly. Everybody saw how silly.'],
    ['wish=honest', 'unworthy', 'Honest, you said. Then let’s start with your marks.'],
    ['living:feel=heavy', 'grief', 'You told the stove it was heavy. I came to help carry.'],
    ['living:feel=light', 'jealousy', 'You two found something light. Is there any left?'],
    ['living:feel=unsure', 'numb', 'You said you didn’t know. Good. Keep on not knowing. Sit.'],
    ['living:stove=lit', 'rage', 'SO SOMEBODY LIT A FIRE. Good. I was COLD out there.'],
    ['living:pillow=throw', 'rage', 'WHO THREW THAT? I saw a cushion. WHO?'],
    ['living:synth=wild', 'rage', 'FINALLY, something LOUD. Again. LOUDER.'],
    ['living:couch=lean', 'jealousy', 'Room for two on that couch. I measured. Only two.'],
    ['kitchen:honey=share', 'jealousy', 'You gave away a spoon of honey. Was it a big spoon?'],
    ['dining:flowers=gift', 'jealousy', 'A flower. For one of you. No reason. I’m only counting.'],
    ['kitchen:sweep=me', 'control', 'You missed a bit by the stove. I’ve been watching since the door.'],
    ['hall:laundry=fold', 'control', 'Somebody folded the towels in halves. In HALVES.'],
    ['hall:laundry=ignore', 'control', '“What laundry,” you said. I heard you. I hear everything.'],
    ['bedroom:clock=off', 'control', 'You switched off the clock. So who’s in charge? Nobody? Good. Me.'],
    ['living:recliner', 'abandon', 'You got up from the big chair. Were you coming back?'],
    ['office:letter=child', 'abandon', 'You wrote to somebody small. I can read a little. Was it me?'],
    ['office:letter=missed', 'grief', 'I read the letter. I’m most of what’s in it.'],
    ['dining:candle=release', 'grief', 'You lit one for something you let go. I’m still holding the other end.'],
    ['outside:tree=ask', 'grief', 'You asked the tree what it had seen. You could have asked me.'],
    ['hall:shell=worry', 'fear', 'You put a worry in the shell. I have more. They’re alphabetized.'],
    ['living:blind=closed', 'fear', 'You closed the blinds. So you heard it too.'],
    ['living:blind=down', 'fear', 'The blind came down. What did you see? What did it see?'],
    ['living:craft=unfinished', 'unworthy', 'The garland still isn’t finished. I’m not judging. I’m only measuring.'],
    ['living:uke', 'unworthy', 'Nearly in tune. So nearly.'],
    ['bedroom:mirror=hair', 'shame', 'You fixed one hair. I saw the others.'],
    ['bathroom:towel=straight', 'shame', 'You straightened the towel in case somebody came. Somebody came.'],
    ['dining:drawing=demon', 'shame', 'You drew one of us. Is that… is that what my nose looks like?'],
    ['dining:tea-ask=quiet', 'numb', 'You didn’t say, at the table. Good. I never say either.'],
    ['office:nap', 'numb', 'You were asleep. Go back. It was so quiet in there.'],
    ['bedroom:bed=rest', 'numb', 'You closed your eyes and it was nice. Do it again. Longer.'],
  ],

  // ================ what they leave behind: a light, and the string of nine over the FEEL sign
  light: {
    first: [['O', 'It left a light behind. Where do you keep a thing like that?'], ['M', 'By the word. Over the stove.']],
    more: [[['H', 'One more for the string. This way.']], [['K', 'It’s warm. Let’s take it home to the stove.']], [['H', 'I’ve got the light. You’ve got the swords.']], [['K', 'It wants to be with the others. So would I.']]],
    waiting: [['O', 'We’re still carrying a light. The string’s over the stove.']],
    hung: {
      1: [['K', 'One. Look, it hums.'], ['H', 'And eight empty ones. No pressure.']],
      2: [['H', 'Two. Now they’ve got somebody to talk to.']],
      3: [['K', 'Three.']],
      4: [['K', 'Four. It’s starting to look as if we meant it.']],
      5: [['H', 'Five. That’s more than half. I’m only mentioning it.']],
      6: [['K', 'Six. You could read by it now.']],
      7: [['H', 'Seven. The stove’s getting jealous.']],
      8: [['K', 'Eight. Don’t count out loud. The last one’s shy.']],
      9: [['K', 'Nine. That’s the whole string.'], ['H', 'I thought I’d feel finished.'], ['K', 'And?'], ['H', 'I feel… all of it, actually. It’s quite crowded.'], ['K', 'Come to the mirror. I want to see who’s here.']],
    },
  },

  // ================ touching the string: calling the next one, or calling it a day
  string: {
    label: 'The string of lights', prompt: 'Some of the hooks are still dark.',
    options: { next: 'Who’s next?', end: 'Let the day end here', look: 'Only looking' },
    next: [
      [['K', 'Go on, then. Ask the room.'], ['H', 'Who’s next? Please wipe your feet.']],
      [['H', 'Next, please.'], ['K', 'You sound like the post office.'], ['H', 'The nice one, though.']],
      [['K', 'Listen to us. We’re inviting them now.'], ['H', 'I know. I nearly put snacks out.']],
      [['H', 'We’re open. Come as you are.']],
      [['K', 'There. I think somebody heard that.']],
    ],
    look: [
      [['H', 'I’d say don’t touch the bulbs, but I’m touching the bulbs.']],
      [['K', 'I like to check that they’re still warm.']],
    ],
  },

  // ================ the smaller ending, after three (and again after six)
  evening: {
    best: ['K', 'Best part of the day?'],
    parts: [   // the first that fits what they did
      ['living:pillow=throw', 'The cushion. I’ll never look at a cushion the same way.'], ['dining:drawing=demon', 'Drawing one of them before we’d been introduced.'], ['kitchen:honey=share', 'The honey. The honey on the chin, to be exact.'], ['office:fort=inside', 'The fort. We should rent it out.'],
      ['outside:tree=ask', 'You, asking a tree for its opinion.'], ['bathroom:bath=flower', 'The flower in the bathtub. No notes.'], ['movement:silk=push', 'The swing. One of us laughed like a hinge.'], ['living:sheepskin', 'The floor. We should have tried the floor years ago.'],
      ['living:synth', 'The music. Even the wrong notes. Mostly the wrong notes.'], ['kitchen:cook', 'Dinner over the counter, like raccoons.'], [null, 'This bit. Right here, with the stove.'],
    ],
    yours: [['H', 'Yours?'], ['K', 'You, this morning, waiting for me to open my eyes.']],
    six: [['H', 'That’s plenty for one day, if you want it to be.'], ['K', 'Half of me is asleep. The other half’s holding a sword.']],
    slow: [['H', 'You asked for slow. Parts of that were very slow. The parts between the swords.']],
    silly: [['H', 'You asked for silly. I fought a floating head before breakfast.']],
    honest: [['H', 'You asked for honest. I’d say the heads were honest.']],
    prompt: ['The day could end here, and be a good one.', 'Bed, or one more round of being alive?'], options: ['Let it end here', 'Stay up a little longer'],
    stay: [[['K', 'Good. I’m not tired either. Only warm.'], ['H', 'When you’ve had enough, touch the string. It’ll understand.']], [['H', 'A little longer, then. Famous last words.']]],
    night: [[['H', 'Come on, then. Leave the lights on.'], ['-', 'And the house kept a few small lights burning over the word.']], [['K', 'Bed. Real bed. You carry the swords.'], ['-', 'A row of small lights, and somebody snoring. Nobody ever finds out who.']],
      [['K', 'That’s the day, then. Look at us, still standing.'], ['-', 'They stayed there a little while. The lights didn’t mind.']], [['H', 'I’m asleep already. This is just my mouth.'], ['-', 'Outside, the Joshua trees kept their arms up all night, just in case.']]],
  },

  // ================ the whole string: at the mirror, where they began
  finale: {
    follow: [
      [['K', 'The mirror, love. Where we started.']],
      [['H', 'They’re all over by the mirror. Nobody wants to start without us.']],
      [['K', 'No hurry. They’ve waited longer than this.'], ['H', 'One of them is fixing its crown.']],
      [['O', 'Whenever you’re ready. I’ll save you a place at the mirror.']],
      [['H', 'The living room’s glowing like a fridge at midnight.'], ['K', 'That’s the mirror. That’s us, in a minute.']],
    ],
    named: [[], ['shame', 'fear'], ['unworthy', 'rage', 'jealousy'], ['control'], ['abandon', 'grief', 'numb']],   // whose light swells while a line of say is spoken
    say: [['K', 'Look. Everybody came.'], ['H', 'There’s the one who hides. And the one on night watch.'], ['K', 'The one with the crown. The one with the embers. The one who counts the spoons.'], ['H', 'The one with the strings. Still holding two of them. Fine.'], ['K', 'The small one with the lantern. The rain. The quiet one.'], ['H', 'That’s a lot of us for one mirror.'], ['K', 'It’s a good mirror.']],
    wish: { slow: [['H', 'You asked for a slow day. It took all nine of them.']], silly: [['H', 'You asked for a silly day. Look at us.'], ['K', 'I’m looking.']], honest: [['H', 'About that tangerine.'], ['K', 'Forgiven. Around the fourth demon.']] },
    prompt: 'What do we say to them?', options: [
      ['Good morning', [['H', 'Good morning, all of you. There’s one bathroom. Please form a line.']]],
      ['Thank you for coming', [['K', 'You were only knocking. We thought it was the pipes.']]],
      ['There’s tea', [['H', 'Kettle’s on. It’s a small pot. We’ll share.']]],
    ],
    vow: [['H', 'I’d pick this house again. And you first.'], ['K', 'Ask me every morning. It’ll be the same answer.']],
    close: [['-', 'And they closed their eyes, all eleven of them, and opened them again.']],
    after: [['H', 'So. What now?'], ['K', 'Now? Breakfast.']],
  },
};
