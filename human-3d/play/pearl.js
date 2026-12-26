// Pearl, the old white poodle: now and then Pearl walks up, sits, tilts the head and says one of these. Words only.
// when: the moods and moments a piece fits. line: what Pearl says. more: one small thing to do today, shown when Pearl is tapped.
// source: the article whose idea a piece rests on. The wording is all new; nothing here is a quotation.
const A = 'https://tealswan.com/resources/articles/';
const S = {
  embarrassed: { title: 'Embarrassment (How To Handle Being Embarrassed)', url: A + 'embarrassment-how-to-handle-being-embarrassed-r333/' },
  shame: { title: 'How To Overcome Shame', url: A + 'how-to-overcome-shame/' },
  fear: { title: 'Fear is a Friend, Not a Foe', url: A + 'fear-is-a-friend-not-a-foe/' },
  forward: { title: 'Something To Look Forward To (A Remedy For Worry and Anxiety)', url: A + 'something-to-look-forward-to-a-remedy-for-worry-and-anxiety/' },
  uncertain: { title: 'How To Deal With Uncertainty', url: A + 'how-to-deal-with-uncertainty/' },
  deserving: { title: 'There Is No Such Thing as Deserving', url: A + 'there-is-no-such-thing-as-deserving-r703/' },
  jealousy: { title: 'Jealousy and Envy', url: A + 'jealousy-and-envy/' },
  anger: { title: 'The Anger Hack', url: A + 'the-anger-hack-r405/' },
  fight: { title: 'How To De-Escalate A Fight', url: A + 'how-to-de-escalate-a-fight-r217/' },
  control: { title: 'When Things are Beyond Your Control', url: A + 'when-things-are-beyond-your-control/' },
  accept: { title: 'Accept It! The Key to Letting Go of Resistance', url: A + 'accept-it-the-key-to-letting-go-of-resistance-r249/' },
  alone: { title: 'What Most People Don’t Get about Aloneness', url: A + 'aloneness/' },
  abandon: { title: 'Do You Abandon Yourself To Not Be Abandoned by Others?', url: A + 'do-you-abandon-yourself-to-not-be-abandoned-by-others-r644/' },
  micro: { title: 'It’s All About the Micro Moments in a Relationship', url: A + 'it%E2%80%99s-all-about-the-micro-moments-in-a-relationship-r697/' },
  grief: { title: 'A Question For Grief That Can Get You Un-Stuck', url: A + 'a-question-for-grief-that-can-get-you-un-stuck-r738/' },
  exercise: { title: 'An Exercise to Start Feeling Your Emotions', url: A + 'an-exercise-to-start-feeling-your-emotions-r674/' },
  feel: { title: 'How To Feel', url: A + 'how-to-feel-r223/' },
  worse: { title: 'Why Healing Can Make You Feel Worse, Before You Feel Better', url: A + 'why-healing-can-make-you-feel-worse-before-you-feel-better-r729/' },
  repair: { title: 'The Six Things People Need To Feel Resolved From a Relationship Rupture', url: A + 'the-six-things-people-need-to-feel-resolved-from-a-relationship-rupture-r739/' },
  impact: { title: 'Caretake The Impact - A Hack for Avoiding and Resolving Conflict', url: A + 'caretake-the-impact-a-hack-for-avoiding-and-resolving-conflict-r704/' },
  touch: { title: 'How To Express Love Through Physical Touch', url: A + 'how-to-express-love-through-physical-touch-r734/' },
  sleep: { title: 'How to Cure Insomnia', url: A + 'how-to-cure-insomnia-r219/' },
  bored: { title: 'Boredom and How To Overcome Boredom', url: A + 'boredom-and-how-to-overcome-boredom-r214/' },
  thinking: { title: 'How To Stop Thinking', url: A + 'how-to-stop-thinking-r244/' },
  anew: { title: 'Each Moment Is A New Beginning', url: A + 'each-moment-is-a-new-beginning/' },
  present: { title: 'Teal’s Favorite Exercise for Getting into The Present Moment', url: A + 'teal%E2%80%99s-favorite-exercise-for-getting-into-the-present-moment-r636/' },
  time: { title: 'How To Express Love Through Quality Time', url: A + 'how-to-express-love-through-quality-time-r712/' },
  trade: { title: 'Trading Perspectives, A Profound Relationship Exercise', url: A + 'trading-perspectives-a-profound-relationship-exercise-r741/' },
  lost: { title: 'Feeling Lost and Ten Steps to Becoming Found', url: A + 'feeling-lost-and-ten-steps-to-becoming-found/' },
  simple: { title: 'The Power of Simple Pleasures', url: A + 'simple-pleasures/' },
  belong: { title: 'Instant Belonging', url: A + 'instant-belonging-r209/' },
};

export default {
  NAME: 'Pearl',
  advice: [
    // ---- shame
    { id: 'fell-off-couch', when: ['shame', 'any'], source: S.embarrassed,
      line: 'I fell off the couch in front of company. If you’d done it, I’d only have checked you were all right.',
      more: 'Replay your red-faced moment with a stranger in your place. Notice how gently you see them. You can have that, too.' },
    { id: 'burrs', when: ['shame', 'unworthy'], source: S.shame,
      line: 'Some of the rules you feel bad about breaking were never yours. You just picked them up, like burrs.',
      more: 'Finish this: “I should always…” Then ask who told you so, and whether you’d pick that rule today.' },

    // ---- fear
    { id: 'i-bark', when: ['fear'], source: S.fear,
      line: 'When I bark, something’s there. Often it’s the mail. It’s still worth getting up to look.',
      more: 'Take one thing you’re nervous about. Ask which would be kinder to you, doing it or skipping it. Either can be right.' },
    { id: 'breakfast', when: ['fear', 'sleep', 'morning'], source: S.forward,
      line: 'I fall asleep thinking about breakfast. It’s very hard to dread a day with breakfast in it.',
      more: 'Tonight, write down three things you’ll enjoy tomorrow. Small is fine. Nothing yet? Then plan one.' },
    { id: 'water-bowl', when: ['fear', 'lost', 'control'], source: S.uncertain,
      line: 'When I get sand in my water bowl, I don’t paw at it. I wait, and it goes clear by itself.',
      more: 'If it doesn’t have to be decided today, let it be. Sit still for five minutes, and look at it again tomorrow.' },

    // ---- not good enough
    { id: 'sun-spot', when: ['unworthy', 'morning'], source: S.deserving,
      line: 'The sunny patch on the floor has never asked if I earned it. I’ve decided not to bring it up.',
      more: 'Take one small good thing today, a nap or a chair in the sun, and skip the part where you pay for it first.' },
    { id: 'the-pup-you-were', when: ['jealousy', 'unworthy'], source: S.jealousy,
      line: 'Don’t measure yourself against the dog next door. Measure against the pup you were. Look at you on stairs.',
      more: 'Think back a good few years. Name one thing that was hard then and is easy now. Tell someone who’ll be pleased.' },

    // ---- rage
    { id: 'under-the-growl', when: ['rage', 'control'], source: S.anger,
      line: 'Under a growl there’s usually something that feels stuck. Go for the stuck thing, not the nearest ankle.',
      more: 'Finish this: “What feels impossible here is…” Then check if it really is, or if someone could help you shift it.' },
    { id: 'go-low', when: ['rage', 'couple'], source: S.fight,
      line: 'When the voices go up, I go down. Flat on the floor, soft ears. You’d be surprised how catching it is.',
      more: 'In your next small squabble, drop your shoulders, slow your voice, and ask what they need right now.' },
    { id: 'two-dogs', when: ['rage', 'couple'], source: S.fight,
      line: 'A lot of fights are two dogs barking out of two different windows. Ask what the other one’s looking at.',
      more: 'Each say in one sentence what the argument’s about. If the two sentences don’t match, start there.' },

    // ---- jealousy
    { id: 'the-other-bowl', when: ['jealousy', 'idle'], source: S.jealousy,
      line: 'I was busy watching another dog’s dinner. Then I remembered I had one, too. It was right behind me.',
      more: 'Name what you think you haven’t got. Then look for three places where you already get a little of it.' },
    { id: 'tail', when: ['jealousy', 'pet', 'any'], source: S.jealousy,
      line: 'If you feel short of something, try giving a bit away. I wag all day, and there’s always more tail.',
      more: 'Next time envy pinches, do one small generous thing and expect nothing back. See what loosens.' },

    // ---- control
    { id: 'closed-door', when: ['control', 'any'], source: S.control,
      line: 'I can’t open doors. I can pick which side to nap on. You’d be amazed how much that covers.',
      more: 'Finish one small thing today that has nothing to do with the big worry. One drawer is plenty. Then cross it off.' },
    { id: 'wet-dog', when: ['control', 'desert'], source: S.accept,
      line: 'It rained on my walk. I objected. I was still wet. Once I’d admitted that, somebody could find a towel.',
      more: 'Say what’s true in one line, leaving out how it should have gone. Then ask what can be done from here.' },

    // ---- abandonment
    { id: 'slippers', when: ['abandon', 'sleep'], source: S.alone,
      line: 'An empty room isn’t an empty life. I check by listening for your slippers.',
      more: 'Have a cup of something with just yourself today, on purpose. Then call someone, or go and find them. Also on purpose.' },
    { id: 'needs-laps', when: ['abandon', 'shame', 'pet'], source: S.abandon,
      line: 'I once tried being a dog who doesn’t need laps. Nobody enjoyed it, least of all me. I need laps.',
      more: 'Think of one need you usually play down. Make one small plan today that looks after it.' },
    { id: 'said-my-name', when: ['abandon', 'couple'], source: S.micro,
      line: 'You said my name in passing this morning. I’ve been living on it ever since. Small things aren’t small.',
      more: 'Next time someone you love says, “Look at this,” stop and look. It takes four seconds, and it adds up.' },

    // ---- grief
    { id: 'four-o-clock', when: ['grief'], source: S.grief,
      line: 'You never miss just one thing. You miss the sound of it, the spot it sat in, the four o’clock of it.',
      more: 'Some of what you miss never got to happen: a trip, a plan, a someday. That counts, too. Tell someone kind about one.' },
    { id: 'crooked-walk', when: ['grief', 'lost'], source: S.grief,
      line: 'Sad doesn’t walk in a straight line. Neither do I. We stop at everything, and then we go on.',
      more: 'If today’s harder than yesterday, you haven’t gone backwards. Take a short, slow walk, and stop wherever you like.' },

    // ---- numbness
    { id: 'paws-in-water', when: ['numb'], source: S.exercise,
      line: 'When I’m foggy, somebody puts me in the bath. I complain. Then I notice I’m complaining, so it worked.',
      more: 'Put your feet in a basin of lukewarm water, or take a slow shower. Notice whatever turns up, even if it’s small.' },
    { id: 'annoyed-counts', when: ['numb'], source: S.feel,
      line: 'You feel nothing, and it’s driving you up the wall? I have good news about the wall. That’s a feeling.',
      more: 'Find where the annoyed bit lives. Jaw, throat, belly? Rest a hand there for one minute. Nothing to fix.' },
    { id: 'sleeping-paw', when: ['healed', 'numb', 'grief'], source: S.worse,
      line: 'When my paw’s been asleep, waking up is the prickly part. It isn’t going wrong. It’s coming back.',
      more: 'If you feel raw after some honest days, cross one thing off today’s list and tell someone you’re tender.' },

    // ---- after something has softened
    { id: 'after-the-flood', when: ['healed', 'couple', 'desert'], source: S.repair,
      line: 'When the wash floods, the old path’s gone. So we tread a new one, a bit higher up. It’s better, actually.',
      more: 'After a fuss, each say one thing you learned and one thing you’ll do differently. Then sit a bit closer.' },

    // ---- the two of them
    { id: 'the-bone', when: ['couple', 'any'], source: S.impact,
      line: 'Before I leave a bone in the dark hallway, I try to picture your bare foot. I’m still practicing.',
      more: 'Before you leave a job half done, follow it two steps on: who finds it, and what’s their evening like then?' },
    { id: 'by-the-phone', when: ['couple', 'idle'], source: S.time,
      line: 'Two people on one couch can still be miles apart. I’ve measured. I’m usually lying in the gap.',
      more: 'Twenty minutes tonight, phones in another room. Ask each other something that isn’t about running the house.' },
    { id: 'swap-with-lizard', when: ['couple', 'desert'], source: S.trade,
      line: 'Try being each other for five minutes. I tried being the lizard. I owe that lizard an apology.',
      more: 'Take a small disagreement and swap sides. Argue theirs, kindly, as if it were yours. Say what surprised you.' },

    // ---- being petted
    { id: 'good-scratch', when: ['pet', 'couple'], source: S.touch,
      line: 'That’s a good scratch. You’re here for it. I can always tell when a hand is off somewhere, thinking.',
      more: 'Next time you take someone’s hand, bring your mind along too. Check that they’d like it, then stay ten seconds.' },
    { id: 'door-opens', when: ['pet', 'abandon', 'any'], source: S.belong,
      line: 'You’ve got two legs and I’ve got four. We both look up when the door opens. That’s plenty to start on.',
      more: 'Think of someone who feels far off today. Find three ways you’re alike. Start easy: you both get hungry.' },

    // ---- sleep
    { id: 'three-circles', when: ['sleep'], source: S.sleep,
      line: 'I turn around three times before I lie down. It isn’t silly. It tells the rest of me we’re closing.',
      more: 'Choose two or three slow things to do before bed, no screens, same order every night. Start tonight.' },
    { id: 'passing-cars', when: ['sleep', 'idle'], source: S.thinking,
      line: 'I used to chase every car. Now I watch them go by. It works on thoughts, too.',
      more: 'Close your eyes and listen to one plain sound, like the fridge. When a thought tugs, name it, then go back.' },

    // ---- standing about
    { id: 'same-rug', when: ['idle', 'any'], source: S.bored,
      line: 'I’ve been sniffing this same rug for years, and I’m not finished. Bored often means you only sniffed the top.',
      more: 'Wash one cup today as if you’d never met a cup. The warmth, the weight, the squeak. Take your time.' },
    { id: 'under-the-table', when: ['idle', 'healed', 'any'], source: S.simple,
      line: 'People go a long way looking for the big happiness. I’ve found several small ones under the table.',
      more: 'Write down five little things you love. Do one of them today, and don’t do anything else at the same time.' },

    // ---- morning
    { id: 'from-scratch', when: ['morning', 'couple'], source: S.anew,
      line: 'Every morning I meet you all over again. I don’t bring yesterday. It’s heavy, and it doesn’t fetch.',
      more: 'Pick one leftover mood from yesterday and leave it on this side of the next door you walk through.' },

    // ---- out in the desert
    { id: 'rock-lizard-rock', when: ['desert', 'idle'], source: S.present,
      line: 'Rock. Lizard. Warm wind. Rock again. That’s my whole walk, and I don’t miss a minute of it.',
      more: 'Walk slowly and name what you meet, a word or two each. If you catch yourself planning, name that, too.' },

    // ---- lost
    { id: 'sit-and-sniff', when: ['lost'], source: S.lost,
      line: 'When I’m lost, I don’t run. I stop, I sniff, and I go a little way toward whatever feels warmer.',
      more: 'List ten small things that might make you feel more like yourself. Circle three. Do the easiest one today.' },
    { id: 'chasing-my-tail', when: ['lost', 'numb', 'any'], source: S.lost,
      line: 'I’ve chased my own tail. It looks extremely busy. It doesn’t get you anywhere.',
      more: 'Leave ten minutes empty today. No phone, no chores. See what you’ve been too busy to hear.' },
  ],
};
