// More words for the fights, laid over lessons.js. When an answer didn't help, the same question comes back another way.
//   again    the question, shorter and closer          avoid, force   what that answer cost last time (shown under it)
//   first    [who, line]: after two tries one of them says it first, and the third answer lights up
//   prompt, reply, max, kuanyin   replace a line of lessons.js that needs a room around it: in a fight there is only sand and sky
export const AGAIN = {
  shame: [
    { again: 'Same hands. Same hot cheeks. Now what?', avoid: 'Last time it grew two hands.', force: 'Last time it took notes.', first: ['Max', 'My ears are burning. I’m staying anyway.'] },
    { again: 'The truck is still parked between you.', avoid: 'Every reason made it heavier.', force: 'Now it has a list, too.', first: ['Kuan Yin', 'It stung when you forgot. I’d rather say so.'] },
    { again: 'It asks again, quieter: “Do you, though?”', avoid: 'It only heard “silly”.', force: 'The hands closed tighter.', first: ['Max', 'I eat cereal in the car so nobody sees. There.'] }],
  fear: [
    { again: 'Still shaking. All of you, by the look of it.', avoid: 'It’s saving “probably” for 3 a.m.', force: 'A dozen new eyes.', first: ['Kuan Yin', 'All right. I’m scared too.'] },
    { again: 'The shadows wait. Not all of them are real.', avoid: 'They got taller behind the candle.', force: 'Now it worries about fire.', first: ['Max', 'I’ll start. That one is just my coat.'] },
    { prompt: 'It’s shaking behind a rock, guarding a worry neither of you has said aloud.', again: 'The worry is still back there. It has your names on it.', avoid: 'It saw your knuckles.', force: 'It wants that in writing.', first: ['Kuan Yin', 'I worry about losing you. That’s the one.'] }],
  unworthy: [
    { again: 'You’re still under the crown. It’s still heavy.', avoid: 'You sank another inch.', force: 'It added a jewel.', first: ['Kuan Yin', 'I feel like I’m not enough. A lot, actually.'] },
    { prompt: 'It scatters compliments across the sand and dares you to pick one up.', again: 'One compliment is left, right by your foot.', avoid: 'You wore the last one out.', force: 'You’re not convinced yet.', first: ['Max', 'You’re good at this. Don’t hand it back.'] },
    { again: '“They could do better.” You both flinched. You both saw.', avoid: 'It’s speaking his lines for him.', force: 'It has opened a calendar.', first: ['Max', 'I’d like to know why you picked me. Really.'] }],
  rage: [
    { again: 'Your jaws are still tight. It can see that.', avoid: 'Something started ticking.', force: 'It fetched more wood.', first: ['Kuan Yin', 'Fine. I’m angry. I’m very angry.'], reply: { avoid: 'The smoke slips under the sand. Something down there begins to tick.' } },
    { again: 'It’s limping. It hopes you didn’t notice.', avoid: 'It brought you the wrong tools.', force: 'It hid the sore side.', first: ['Max', 'I get loud when something hurts, too.'] },
    { again: 'Same fire, still between you. Not about dishes.', avoid: 'It’s waiting for a family dinner.', force: 'Court sat until two.', first: ['Max', 'I felt alone in it. That’s all it was.'] }],
  jealousy: [
    { again: 'Both faces are still watching you not say it.', avoid: 'One of them wrote it down.', force: 'It’s coming back Thursday.', first: ['Kuan Yin', 'I’m jealous sometimes. There, I lived.'] },
    { again: 'The windows are still shining. What’s in there for you?', avoid: 'The funny one had a pool, too.', force: 'Now every shard is smiling.', first: ['Max', 'It isn’t the pool. It’s the afternoon off.'] },
    { again: 'It whispers again. You both miss somebody. Guess who.', avoid: 'Still waiting. Still tapping.', force: 'It wanted page two.', first: ['Max', 'I miss you. And you’re right here.'] }],
  control: [
    { prompt: 'Wires drop out of the empty sky and loop your wrists. Everything must go its way.', again: 'The wires are still on. Whose hands are shaking?', avoid: 'You got a bow tie.', force: 'Dinner went flying.', first: ['Max', 'If I let go I’m scared it all falls down.'], reply: { force: 'Now three of you are pulling. Somewhere far off, a lamp, two chairs and dinner go flying.' } },
    { again: 'More plates. You have, between you, four hands.', avoid: 'It started three more.', force: 'Your arms gave out at ninety.', first: ['Kuan Yin', 'I can hold two. I’m letting the towels go.'] },
    { again: 'One wire left. You can both feel it hum.', avoid: 'It hummed all the louder.', force: 'You both sat down hard.', first: ['Kuan Yin', 'I pull because I’m afraid to ask.'], reply: { force: 'It snaps. You both sit down very suddenly, a long way apart.' } }],
  abandon: [
    { prompt: 'The flame gutters. The sand stretches until you’re specks at opposite ends of it.', again: 'Still small. Still far. The ache hasn’t moved.', avoid: 'Its flame went small and blue.', force: 'It tied your ankles together.', first: ['Kuan Yin', 'It hurts right here. I’m not going anywhere.'], kuanyin: 'You’re two steps away. Why does it feel like a mile?' },
    { again: 'It’s still holding out a mask. Do you mind, or don’t you?', avoid: 'Nobody asked how you were.', force: 'There was another test.', first: ['Kuan Yin', 'I do mind. I minded on Tuesday as well.'] },
    { prompt: 'One of you turns to go. The ribbon snaps tight.', again: 'The ribbon is still tight. It only wants to know one thing.', avoid: 'Nobody heard the real word.', force: 'Now nobody can fetch firewood.', first: ['Max', 'Ten minutes. Then I’m back. I’ll whistle.'], reply: { feel: 'It counts to a hundred. Footsteps in the sand! It counts them twice, delighted.' } }],
  grief: [
    { prompt: 'It starts to rain. Your swords rust in your hands and your arms turn heavy.', again: 'It’s still raining. It isn’t raining at you.', avoid: 'You mopped. It rained.', force: 'It looked for its watch.', first: ['Max', 'My legs are tired of standing up to it.'] },
    { prompt: 'It sets down a box so heavy the sand groans. The label says “Everything.”', again: 'The box is still here. The lid isn’t locked.', avoid: 'The shelf is bending.', force: 'The rain came down harder.', first: ['Max', 'I miss a coffee mug. It’s a stupid thing to miss.'] },
    { again: 'It’s sitting in the gap. There’s room on both sides.', avoid: 'Now it rains in two rooms.', force: 'It asked if there’s a rule.', first: ['Kuan Yin', 'I still miss it. I thought I was the only one.'] }],
  numb: [
    { again: 'Still frost. Still nothing. Start smaller.', avoid: 'It tucked the snow around you.', force: 'The frost got thicker.', first: ['Max', 'My toes are cold. That’s all I’ve got.'] },
    { again: 'There it is again. Tap, tap. Very polite.', avoid: 'It stopped knocking for a while.', force: 'The ice came back double.', first: ['Kuan Yin', 'I hear you. Take as long as you like.'] },
    { again: 'Fog again. That makes twelve “fine”s.', avoid: 'Dinner was also fine.', force: 'The fog ordered for the table.', first: ['Max', 'I’m not fine. I’m a bit lost today.'], reply: { avoid: 'Dinner is also fine. It writes “twelve” in the air, in frost.' } }]
};
// what it says when they leave it for another day
export const LATER = {
  shame: 'That’s all right. I’m good at waiting in corners.', fear: 'Good. Rest. I’ll keep watch. I was going to anyway.', unworthy: 'Of course. Whenever it suits you. Truly.', rage: 'Hm. All right. I’ll go and be loud somewhere else.', jealousy: 'Tomorrow, then. We’ll both look forward to it.',
  control: 'It wasn’t on the schedule. I’ll move it.', abandon: 'You’ll come back, though? You can say when.', grief: 'There’s no hurry. There never was.', numb: 'Mm. Some other time, then.'
};
