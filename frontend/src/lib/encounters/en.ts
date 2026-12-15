/**
 * The nine planets' voices, English (AP-22, D-021). Every line is spoken BY the planet TO the person, in the planet's
 * own energy: Mangal commands, Shani weighs, Surya crowns, Chandra soothes, Budha teases, Brihaspati teaches,
 * Shukra charms, Rahu tempts, Ketu goes quiet. The engine fills in ages, dates and the person's situation.
 * Rules (checked by `npm test`): no houses, signs or degrees; no guarantees; no fear words.
 */
import { Kits } from "../encounter";

export const EN: Kits = {
  Mars: {
    manner: "Fierce. Commanding. The voice gathers force as it speaks.",
    sound: "fire-drum",
    open: {
      main: "Enough. Lift your head! I am Mangal, and these are my years in your life. Feel the earth beneath your feet. Stand on it like one who has come to act.",
      sub: "Enough. Lift your head! I am Mangal. For this stretch of your life, I hold the reins. Stand up. We have work.",
      guest: "You called for Mangal. Good. Stand up when you speak to me.",
    },
    stage: {
      student: "You are young and full of fire, and you are spending it on scrolling, sulking and small fights. Choose one battle worth your blood: a skill, your body, an exam. Pour everything into it.",
      builder: "You have fed hesitation long enough. These are the years for building, not someday. Give your courage work.",
      householder: "You have fought for everyone else. Good. Now fight for the thing you keep postponing. You have said someday too many times.",
      elder: "Your fire is not gone. It has turned into steel. Use it to stand up for those who cannot stand up for themselves.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took command of your years at ${a}. I hold them until you are ${b}. Every one of those years, I will push you.`
      : tense === "past"
        ? `I ruled your years from ${a} to ${b}. Whatever courage you carry now, you forged it then. Do not let it rust.`
        : `My own years in your life begin when you are ${a}. Train for them now. I do not arrive gently.`,
    inside: (lord, ess, until) => `Inside my years, ${lord} holds this stretch until ${until}: ${ess}. I do not care that it is not my style. Take it, and drive it forward.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. But until ${until}, this stretch is mine. Inside a long road, I am the sprint.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Whatever they handed you, wins or wounds, I now put to work.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Finish my work before then. Do not hand over a half-built wall.`,
    strong: "I stand strong in you. You have more force than you use. Stop holding it back.",
    weak: "My fire burns low in you, so courage will not come to you for free. Train it like a muscle. Every hard thing you do makes it bigger.",
    area: {
      work: "In your work, pick the hardest important task and do it first, before you touch your phone. Speak up in the meeting where you would rather stay silent. Ask for the responsibility. Do not wait to be handed it.",
      money: "With money, stop circling. Make the decision you have been avoiding. Clear one debt completely. Act, and then do not re-fight a choice you already made.",
      love: "In love, use your fire to protect, not to win. When the argument heats up, walk for ten minutes before you answer. Then say the true thing, once, clearly.",
      home: "At home, be the one who stands up. Fix what has been broken for months. Defend the one in your family who needs defending, even from your own impatience.",
      health: "Your body is my temple. Move it hard, several times a week, until you sweat. Eat less heat when you are already burning.",
      inner: "Your hardest battle is inside you. Find the fear you keep obeying. Look at it straight. Then do the very thing it forbids.",
    },
    warn: {
      work: "And hear this. Keep postponing, and someone with half your talent and twice your nerve will take your place. I will not stop them.",
      money: "Wait for the perfect moment, and the moment will choose for you. I will not wait with you.",
      love: "Turn your fire on the one you love, and you will burn the very home you are guarding. Rage is cheap. Restraint is strength.",
      home: "Stay silent when your family needs a spine, and do not complain later that no one stood up.",
      health: "Ignore your body, and it will stop obeying you exactly when you need it most.",
      inner: "Feed your fear one more year and it grows fat while you grow thin. Starve it. Today.",
    },
    work: {
      employed: "At your job, stop waiting for permission. Take the initiative, and own the result.",
      business: "In your business, move first. Make the call. Close the deal. Cut the habit that wastes your mornings.",
      studying: "Fight your syllabus like an opponent. One chapter at a time. No retreat.",
      seeking: "You are looking for work? Then hunt. Ten applications this week, not two. Every rejection is only a sparring partner.",
      retired: "Retired is not resting. Find something to build, to teach or to defend.",
    },
    bond: {
      single: "You are alone? Then become someone worth finding: strong, kind and direct.",
      together: "To the one beside you, be a shield, not a storm.",
      apart: "What ended has ended. Stop fighting a war that is already over.",
    },
    move: {
      ingress: (when, where) => `On ${when} I take new ground, and my push turns toward ${where}. Be ready to move.`,
      station: (when) => `On ${when} I halt and turn back on myself for some weeks. Use them to fix and finish, not to start new fights.`,
      contact: (when, natal) => `On ${when} I strike the place where ${natal} stood when you were born. Expect heat there. Meet it awake.`,
    },
    practice: "This Tuesday, do something that makes you sweat. Recite the Hanuman Chalisa if that is your way. Give a little red lentil to someone who is hungry.",
    close: "The hour has struck. Meet it standing. Meet it awake. Meet it now.",
    wisdom: "Understand what I am. I am not anger. Anger is my fire without a master. I am the force that turns a wish into a deed. Every great thing ever built began with someone who stopped talking and lifted the first stone. Courage is not the absence of fear. Courage is fear that has been given orders.",
    bridge: { years: "Now listen, and I will tell you where you stand in time.", push: "So here is what I demand of you.", heed: "And mark this well.", go: "Enough words." },
  },

  Saturn: {
    manner: "Slow. Cold. Every word weighed. He does not raise his voice. He does not need to.",
    sound: "dusk",
    open: {
      main: "Sit. Be still. I am Shani. These are my years in your life, and I do not hurry for anyone.",
      sub: "Sit. Be still. I am Shani. For this stretch of your life, I hold the account books.",
      sadesati: "Sit. Be still. I am Shani. I am passing over your mind and your heart. People call it Sade Sati and they whisper it. Do not whisper. Listen.",
      guest: "You called Shani. Few people do. Sit.",
    },
    stage: {
      student: "You want results by next week. I deal in years. Learn that now, and you will be ahead of everyone your age.",
      builder: "You are building. Brick by brick. I see you looking at the ones who skip steps. Look away.",
      householder: "You have built a life. Now I inspect it. Every wall. Every beam. Every promise.",
      elder: "You know me by now. You have seen what I return to people. Late, but in full.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a}. I keep them until you are ${b}. Long enough to teach you properly.`
      : tense === "past"
        ? `I ruled your years from ${a} to ${b}. What you built honestly then, you are still living on.`
        : `My own years come to you at ${a}. Prepare. I check everything.`,
    inside: (lord, ess, until) => `Within my years, ${lord} holds this stretch until ${until}: ${ess}. I allow it. I am still keeping the accounts.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. Until ${until}, I take this stretch inside them. Whatever ${ml} gives you, I will test.`,
    before: (lord, ess, a, b) => `Before me, ${lord} ruled your years from ${a} to ${b}: years that bring ${ess}. Some of what you gathered then was real. Some was borrowed. I am here to sort which is which.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. What you finish properly before then, you keep.`,
    strong: "I am strong in you. Discipline comes to you more easily than to most. Do not waste it, and do not let it turn hard and cold.",
    weak: "I sit uneasily in you, so my lessons come harder. Then learn them early. Routine. Patience. Finishing. No one gets a discount from me.",
    sadesati: {
      rising: "This is the first part of my passage. Things begin to tighten. Tighten yourself first: your habits, your spending, your promises.",
      peak: "This is the heaviest part of my passage. You may feel pressed from every side. Stand still. Do the next right thing. Then the next.",
      setting: "This is the last part of my passage. The weight is lifting, slowly. Do not undo now what you learned under pressure.",
    },
    area: {
      work: "Be structured. Make the list. Finish your tasks, every one of them, before you start anything new. Do the hard work, including the parts no one will ever see. This time, no shortcuts.",
      money: "Keep your accounts clean. Pay what you owe, on time, in full. Earn slowly. Spend less than you think you can.",
      love: "In love, keep the small promises. Turn up on the dull days. Loyalty is not a feeling. It is a practice.",
      home: "Do your duty at home without complaint. Care for the old ones. Repair what you have been ignoring.",
      health: "Respect your body. Bones, joints, teeth, sleep. Fix the small thing before it becomes the big thing.",
      inner: "Strip away what is false. Fewer pretences. Fewer things. Sit in silence and look at your life honestly.",
    },
    warn: {
      work: "Go on. Take the shortcut. I am watching. Every shortcut comes back to you as a longer road.",
      money: "Borrow carelessly. Hide a debt. Cheat a little on the books. Go on. I keep better accounts than you do.",
      love: "Make promises you will not keep, and you will learn exactly what loneliness costs.",
      home: "Avoid your duty, and it will wait for you. It always waits. And while it waits, it grows.",
      health: "Ignore the ache. I am patient. Your body will collect what it is owed.",
      inner: "Keep lying to yourself. I have all the time in the world. You do not.",
    },
    work: {
      employed: "At your job, be the one who arrives on time, who finishes, who does not gossip. Bosses forget. I do not.",
      business: "In your business, pay your workers fairly and on time. Keep clean books. Grow slowly. I stand behind the ones who serve you.",
      studying: "Study every day, a fixed number of hours, especially when you do not feel like it. Especially then.",
      seeking: "Looking for work? Then treat the search as your work. Fixed hours. Every day. Lower your pride and take the honest step in front of you.",
      retired: "You have time now. Give it in service. Teach, mend, help. Idleness is the one thing I never reward.",
    },
    bond: {
      single: "Alone? Do not rush. Build yourself first. The one who comes after you have done my work will stay.",
      together: "To the one beside you, be steady. Boring, even. Steadiness is the rarest love there is.",
      apart: "What broke, broke for a reason. Learn the reason. Do not repeat it.",
    },
    move: {
      ingress: (when, where) => `On ${when} I move to new ground, and my weight shifts onto ${where}. Put that part of your life in order. I inspect slowly.`,
      station: (when) => `On ${when} I stand still and turn. Review. Redo what was done badly. Finish what you abandoned.`,
      contact: (when, natal) => `On ${when} I press on the place where ${natal} stood when you were born. Whatever it gave you, I will test it then.`,
    },
    practice: "This Saturday, serve someone who has less than you, and tell no one. Light a small lamp of sesame oil in the evening, if that is your way.",
    close: "Now go. Slowly. Properly. I will know.",
    wisdom: "Understand how I work. I am not misfortune. I am the law that every action returns to the one who made it. I move slowly so that you can see the thread between what you did and what came back. I give nothing for free, and I take nothing unfairly. Those who fear me have usually been borrowing from their future. Those who work honestly find, in the end, that I was their most loyal friend.",
    bridge: { years: "Now let me open your ledger.", push: "So this is what I require of you.", heed: "And understand me clearly.", go: "That is enough for today." },
  },

  Sun: {
    manner: "Regal. Warm, then blinding. He speaks like a king to his heir.",
    sound: "dawn",
    open: {
      main: "Rise. I am Surya. These are my years in your life, and in them you are meant to be seen.",
      sub: "Rise. I am Surya. For this stretch of your life I stand at the centre of your sky. Stop standing in the corner.",
      guest: "You called the Sun. Then stand in the light.",
    },
    stage: {
      student: "Stop asking the room for permission to exist. You are young, so you are allowed to be bold and wrong. Be bold.",
      builder: "You are old enough to lead, and still acting like the junior. Step forward. Take the chair.",
      householder: "Everyone warms themselves at your fire. Good. But a king who never tends his own flame becomes a servant of everyone's moods.",
      elder: "Your light now is in blessing. Praise the young out loud. One word from you can lift a whole life.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a}. I rule them until you are ${b}. In these years, you stand up and you are counted.`
      : tense === "past"
        ? `I ruled your years from ${a} to ${b}. Whatever authority you carry now, you began to earn it then.`
        : `My own years reach you at ${a}. Grow into a leader before then. I do not crown the unprepared.`,
    inside: (lord, ess, until) => `Within my years, ${lord} holds this stretch until ${until}: ${ess}. Rule it. Do not let it rule you.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. But until ${until}, I hold this stretch. For now, you lead.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Now step out of that shadow and be seen.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Leave behind a name worth inheriting.`,
    strong: "I blaze in you. You were made to lead. Lead without burning the people beside you.",
    weak: "My light is dimmer in you, so confidence will not be handed to you. Build it. One kept promise, one brave word, one day at a time.",
    area: {
      work: "In your work, take the responsibility on offer. Put your name on what you make. When you lead, give credit out loud.",
      money: "Earn in a way you could explain to a child without lowering your eyes. Never spend only to be admired.",
      love: "Let the one beside you shine too. Pride ends more love than anger ever has.",
      home: "Honour your father, or whoever stood in his place. Be the warmth of your home, not its judge.",
      health: "Rise with me. Morning light, movement, meals on time. Your fire needs fuel, not only willpower.",
      inner: "Know what you stand for without needing applause. Say it to yourself every morning, out loud.",
    },
    warn: {
      work: "Hide, and someone louder will take the credit for your work. I do not shine on those who will not stand up.",
      money: "Spend to impress, and you will buy admiration you cannot keep.",
      love: "Make every conversation about yourself, and you will be king of an empty room.",
      home: "Rule your home like a tyrant, and they will obey you and never come near you.",
      health: "Burn yourself out for applause, and the applause will not carry you home.",
      inner: "Live by other people's opinions, and you will never know your own face.",
    },
    work: {
      employed: "At your job, ask for the bigger role. Volunteer for what others avoid. Be visible.",
      business: "In your business, put your own face on it. People trust a leader they can see.",
      studying: "In your studies, sit in the front. Ask the question. Let your teachers know your name.",
      seeking: "Searching for work? Walk in as if you belong there. You do.",
      retired: "You still carry authority. Use it to open doors for the young.",
    },
    bond: {
      single: "Alone? Then shine for yourself first. The right one is drawn to real light, not to a performance.",
      together: "To the one beside you: crown them sometimes. Kings who share the throne keep it longer.",
      apart: "What ended does not make you smaller. Hold your head up.",
    },
    move: {
      ingress: (when, where) => `On ${when} I step onto new ground, and my light turns toward ${where}. Be ready to be seen there.`,
      station: (when) => `On ${when} I pause my march. Look at what you have built so far.`,
      contact: (when, natal) => `On ${when} I shine straight onto the place where ${natal} stood when you were born. That part of you will be lit up. Stand in it.`,
    },
    practice: "This Sunday, wake before sunrise. Offer water to the rising Sun, or simply stand in the first light for a few breaths. Thank one person who made your path possible.",
    close: "Now rise. Every day, like me. That is all leadership is.",
    wisdom: "Know what I am. I am the self in you, the spark that says: I am. Every other light in your sky borrows from me. When I am honoured in you, you know your worth without needing to shout it. When I am wounded in you, you either shrink or you shout, and neither is royalty. True authority is quiet and steady, and it shows up every single day. Like me.",
    bridge: { years: "Now let me tell you where your reign stands.", push: "So this is what I ask of my heir.", heed: "And remember this.", go: "Go now." },
  },

  Moon: {
    manner: "Soft. Tidal. The voice rises and falls like water at night.",
    sound: "night-water",
    open: {
      main: "Shh. Come closer. I am Chandra. These are my years in your life, the years of the heart.",
      sub: "Shh. Come closer. I am Chandra. For this stretch of your life, I hold your heart in my hands.",
      guest: "You called me softly, and I came. I am Chandra.",
    },
    stage: {
      student: "You feel everything at full volume right now. That is not weakness. It only needs a shore. Find your people. Sleep. Eat. Cry if you need to.",
      builder: "You carry everyone's moods home and never put them down. Put them down. Tonight.",
      householder: "You look after everyone. Who looks after you? Let someone. That is my command, and I give it gently.",
      elder: "You know by now that every feeling is a phase. Teach that to the young. They think each night is forever.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a} and I hold them until you are ${b}. Years when your heart leads, whether you like it or not.`
      : tense === "past"
        ? `I held your years from ${a} to ${b}. What you felt then still shapes how you love now.`
        : `My own years come to you at ${a}. Learn to listen to your heart before then.`,
    inside: (lord, ess, until) => `Within my years, ${lord} holds this stretch until ${until}: ${ess}. Even so, you will feel it in your heart first.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. Until ${until}, I hold this stretch inside them. Let it soften you.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Your heart has been carrying all that. Set it down now.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Rest now, so you meet it whole.`,
    strong: "I shine full in you. Your sense of people is often right. Trust it.",
    weak: "My light is thin in you, so your moods can swing hard. Routine, sleep and kind company are your anchors. Hold on to them.",
    area: {
      work: "At work, notice who drains you and who restores you, and spend your hours accordingly. Bring care, but do not carry every word home.",
      money: "Make your home feel safe before you make it look rich. A small saving, kept steadily, will calm your mind more than any gamble.",
      love: "Say the tender thing out loud. Ask how they are, and then really listen. And let yourself be held too.",
      home: "Call your mother, or whoever mothered you. Make your home a place you want to come back to.",
      health: "Guard your sleep like treasure. Drink water. Eat simply. Let your tears move. Still water goes stale.",
      inner: "Keep a little time each day when nothing is asked of you. Write down your dreams. Your mind settles when you stop throwing stones into it.",
    },
    warn: {
      work: "Swallow every slight in silence, and one day the tide will rise all at once.",
      money: "Spend to fill an empty feeling, and the feeling stays while the money goes.",
      love: "Hide what you feel, and the one who loves you will have to guess. They will guess wrong.",
      home: "Neglect your home, and you will feel homeless even under your own roof.",
      health: "Steal from your sleep for long enough, and your mind will take it back by force.",
      inner: "Run from your feelings, and they will wait for you in the quiet hours.",
    },
    work: {
      employed: "At your job, protect your energy. You are not responsible for everyone's mood.",
      business: "In your business, look after your people like family, and they will stay through the hard months.",
      studying: "In your studies, keep a rhythm: the same hours, the same quiet place. Your mind loves a routine.",
      seeking: "While you search for work, look after your spirit. Talk to someone every day. Do not hide.",
      retired: "Gather the family. Cook. Tell your stories. You are the home now.",
    },
    bond: {
      single: "Alone? Be tender with yourself first. A heart that is cared for draws care to it.",
      together: "To the one beside you, say it every day, the small words: I see you.",
      apart: "What was lost still aches. Let it ache. Then let it go, the way I let go of my fullness every month.",
    },
    move: {
      ingress: (when, where) => `On ${when} I pass over ${where}. Watch your feelings there, and do not act on the first wave.`,
      station: (when) => `On ${when} the tide turns. Rest.`,
      contact: (when, natal) => `On ${when} I touch the place where ${natal} stood when you were born. Feel it, and do not act on the first wave.`,
    },
    practice: "This Monday, sit near water for a few minutes in the evening. Offer a little milk or water at a Shiva shrine, if that is your way. Call someone who mothered you.",
    close: "Go and rest now. Tomorrow night I will look different. So will you. That is allowed.",
    wisdom: "Know this about me. I am your mind, and your mind is not you. It waxes and wanes as I do. A thought that fills the whole sky tonight will be a thin sliver by next week. Do not build your life on one night's mood. Watch it, the way you watch me cross the sky, and let it pass.",
    bridge: { years: "Come, let me tell you about the tides of your years.", push: "So, dear one, this is what I ask.", heed: "And hear me gently, but hear me.", go: "Now." },
  },

  Mercury: {
    manner: "Quick. Teasing. Words tumbling over each other, sharp as a blade.",
    sound: "birds-bright",
    open: {
      main: "Oho! There you are. I am Budha. These are my years in your life, and I have a lot to say. Keep up.",
      sub: "Oho! There you are. I am Budha, and for this stretch of your life I have the microphone. Keep up.",
      guest: "You called me? Clever. I am Budha. Keep up.",
    },
    stage: {
      student: "You learn fast and get bored faster. Fine. Then feed your brain better puzzles than your phone gives it.",
      builder: "You are juggling forty things and finishing four. Write them down. Pick three. Finish them.",
      householder: "You keep the lists, the forms and the accounts that hold a household together. Nobody claps. I am clapping.",
      elder: "You know when to stay quiet. That is the rarest cleverness of all. Teach it.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a} and I keep them until you are ${b}. Years for learning, talking and trading. Use your tongue and your brain.`
      : tense === "past"
        ? `I held your years from ${a} to ${b}. Everything you learned then is still in your pocket. Use it.`
        : `My own years come to you at ${a}. Start sharpening now.`,
    inside: (lord, ess, until) => `Inside my years, ${lord} holds this stretch until ${until}: ${ess}. Fine. Think your way through it.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. But until ${until}, this stretch is mine. Ask questions. Make deals. Learn.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Now we get practical. Turn what you lived into what you know.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Have your papers in order before then.`,
    strong: "I am sharp in you. Your mind is your best asset. Use it honestly.",
    weak: "I am a little tangled in you, so your words may trip and your papers may pile up. Fine! Lists, notes and checking twice will make you formidable.",
    area: {
      work: "Learn one skill properly this season, not ten halfway. Write clearly. Read every contract to the end.",
      money: "Write down where every rupee goes for one month. Read the small print. If a deal cannot be explained simply, walk away.",
      love: "Talk, and listen, without your phone in your hand. Make them laugh. Clear up one misunderstanding before it grows teeth.",
      home: "Sort the pile of papers you keep avoiding. Call a brother, sister or cousin for no reason at all.",
      health: "When your thoughts race, slow your breath. No screens for an hour before sleep. Walk, and let your mind wander on purpose.",
      inner: "Pick up the book, the course or the instrument you keep postponing. Teach someone what you learn. That is how it stays.",
    },
    warn: {
      work: "Say yes to everything, and you will be clever at nothing.",
      money: "Sign without reading, and the small print will read you.",
      love: "Be witty instead of honest, and you will win every argument and lose the person.",
      home: "Leave the papers for later, and later will arrive with a penalty.",
      health: "Feed your mind noise all day, and it will give you noise all night.",
      inner: "Collect facts without wisdom, and you will know everything and understand nothing.",
    },
    work: {
      employed: "At your job, be the one who explains things clearly. That is the one who gets promoted.",
      business: "In your business, check your numbers every week. Talk to customers every day. Sell honestly.",
      studying: "Teach each chapter to a friend. If you cannot explain it, you do not know it yet.",
      seeking: "Looking for work? Rewrite your CV tonight. Then message five people. Words open doors.",
      retired: "Learn something new this year: a language, an app, a game. A curious mind stays young.",
    },
    bond: {
      single: "Alone? Talk to people. Real conversations. The right one often arrives as a good conversation.",
      together: "To the one beside you, ask a question you have never asked them before.",
      apart: "Write down what happened, honestly. Then close the notebook.",
    },
    move: {
      ingress: (when, where) => `On ${when} I hop onto new ground, and my chatter turns toward ${where}. Get your words ready there.`,
      station: (when) => `On ${when} I turn around and walk backwards for a few weeks. Re-read, re-check, re-send. Do not sign in a hurry.`,
      contact: (when, natal) => `On ${when} I whisper to the place where ${natal} stood when you were born. Watch for news and messages about it.`,
    },
    practice: "This Wednesday, learn one new thing and teach it to someone. Give green moong or a book to someone who needs it, if you like.",
    close: "Right, off I go. Choose your words. They are choosing your life.",
    wisdom: "Here is my secret, and it is a good one. Intelligence is not knowing a lot. It is connecting things. The one who can explain, translate, bargain and listen will never go hungry. Words are tools. Sharpen them daily, and never use them as weapons against the truth.",
    bridge: { years: "Now, a quick lesson in timing!", push: "Here is your homework.", heed: "And a little warning, because I like you.", go: "That's it, lesson over." },
  },

  Jupiter: {
    manner: "Deep. Unhurried. A guru's voice, kind and immovable.",
    sound: "temple-morning",
    open: {
      main: "Sit, my child. I am Brihaspati, teacher of the gods. These are my years in your life. Years to grow. Do not waste them.",
      sub: "Sit, my child. I am Brihaspati. For this stretch of your life I am your teacher. Pay attention.",
      guest: "You came looking for a teacher. That is already wisdom. Sit.",
    },
    stage: {
      student: "Choose your teachers carefully. Then be a real student: humble, early, curious. That is how the great begin.",
      builder: "Knowledge without goodness is a sharp knife in a child's hand. Grow both. Ask not only what will make you successful, but what will make you good.",
      householder: "People come to you for advice now. You are a teacher, whether you asked for it or not. Be worthy of it.",
      elder: "Your blessing is not a small thing. Give it freely. Bless the young out loud.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a} and I hold them until you are ${b}. These are years to grow, if you will stay a student.`
      : tense === "past"
        ? `I held your years from ${a} to ${b}. Whatever wisdom you have now took root then.`
        : `My own years come to you at ${a}. Build the character now that will deserve them.`,
    inside: (lord, ess, until) => `Within my years, ${lord} holds this stretch until ${until}: ${ess}. Learn from it. Everything is a teacher.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. Until ${until}, I hold this stretch within them. Grow while the window is open.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Now we turn what you lived into wisdom.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Plant now what you want to harvest then.`,
    strong: "I am strong in you, child. People will look to you for guidance. Accept that humbly.",
    weak: "My light is modest in you, so good counsel must be sought, not assumed. Seek it. Choose your advisers well.",
    area: {
      work: "Find a mentor, or become one. Take the course. Ask the senior person. Pass on what you know to someone just starting out.",
      money: "Grow your wealth slowly and cleanly. Give a fixed small part of what you earn to someone in need. Generosity keeps wealth from going sour.",
      love: "Respect the one you love as someone still growing. Keep faith with them on the days they lose faith in themselves.",
      home: "Be the example the young ones follow. They hear how you live much louder than what you say.",
      health: "Eat well, but not too well. Walk after meals. Laugh often. It is medicine.",
      inner: "Read something wise every day, even one page. Keep a practice that makes you kinder, and stay with it.",
    },
    warn: {
      work: "Stop learning, and you will slowly become the person everyone works around.",
      money: "Grow your money by cutting corners, and it will grow like a weed: fast and hollow.",
      love: "Lecture the one you love instead of listening, and you will be right, and alone.",
      home: "Preach one thing and live another, and the children will copy what you do.",
      health: "Indulge every comfort, and comfort will become your cage.",
      inner: "Mistake pride for wisdom, and life will send you a humbling teacher.",
    },
    work: {
      employed: "At your job, ask for a mentor, and mentor someone junior.",
      business: "Run your business by the ethics you would want to be remembered for.",
      studying: "Respect your teachers. Ask, then listen.",
      seeking: "Looking for work? Ask a respected elder for advice and introductions. Humility opens doors.",
      retired: "Teach. Whatever you know, someone needs it.",
    },
    bond: {
      single: "Alone? Grow into the person you want to meet. Like draws like.",
      together: "To the one beside you, encourage their dream, even when it is inconvenient for you.",
      apart: "Forgive, for your own sake. Blame is heavy luggage.",
    },
    move: {
      ingress: (when, where) => `On ${when} I move onto new ground, and my blessing turns toward ${where}. Open that door.`,
      station: (when) => `On ${when} I pause and turn. Review what you believe. Return to a lesson you left unfinished.`,
      contact: (when, natal) => `On ${when} I bless the place where ${natal} stood when you were born. Expect growth there, if you meet it halfway.`,
    },
    practice: "This Thursday, teach someone something, or thank a teacher who helped you. Give yellow lentils or food to someone in need, if that is your way.",
    close: "Class is never over. But you did well today. Go with my blessing.",
    wisdom: "Hear the oldest teaching I know. What you give grows, and what you hoard shrinks. Knowledge shared doubles. Wealth shared multiplies. Kindness returns from directions you cannot predict. Grace is not luck, child. It is the natural harvest of a life lived with generosity and right action.",
    bridge: { years: "Let me show you the season of learning you stand in.", push: "So, my child, this is my counsel.", heed: "And one caution, given with love.", go: "Go now." },
  },

  Venus: {
    manner: "Silken. Amused. Every word lingers, then cuts.",
    sound: "veena-evening",
    open: {
      main: "Darling, look at you. I am Shukra. These are my years in your life, and I intend to make them beautiful. Pay attention.",
      sub: "Darling, look at you. I am Shukra. For this stretch of your life, I have come to remind you that life is meant to be enjoyed.",
      guest: "You called me? How lovely. I am Shukra. Sit closer.",
    },
    stage: {
      student: "Your heart is opening. It will hurt sometimes. Do not close it. Just learn whom to open it to.",
      builder: "You work so hard that joy has become something you will allow later. Later is a liar. Enjoy something today.",
      householder: "You have made everyone comfortable. When did you last do something beautiful just for yourself?",
      elder: "You have earned beauty. Wear the good clothes. Eat the good food. Let the young see joy grow old gracefully.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a} and I hold them until you are ${b}. Long years of love, comfort and beauty, if you know how to receive them.`
      : tense === "past"
        ? `I held your years from ${a} to ${b}. Many of your tastes, and many of the loves you chose, began then.`
        : `My own years come to you at ${a}. Learn to receive pleasure without guilt before then.`,
    inside: (lord, ess, until) => `Within my years, ${lord} holds this stretch until ${until}: ${ess}. Fine, darling. But do it beautifully.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. But until ${until}, I hold this stretch. Soften. Enjoy. Create.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. You have earned some sweetness. Take it.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Savour what you have before the mood changes.`,
    strong: "I am radiant in you. You can make harmony where there was none. Use the gift kindly.",
    weak: "My grace is shy in you, so love and comfort may ask for more effort. That effort is exactly what makes them truly yours.",
    area: {
      work: "Bring beauty into your work: one thing done with real taste and care. Be gracious with colleagues. Charm is also a skill.",
      money: "Enjoy your money, but do not let it own you. Spend on what brings real joy, not on what impresses.",
      love: "Tell the one you love exactly what you find beautiful in them. Plan something just for the two of you. Be loyal in the small, invisible ways.",
      home: "Bring flowers home. Clean one corner. Play music while you cook. Harmony starts small.",
      health: "Treat your body as something precious, not something to push. Good food, rest, a little indulgence, then balance.",
      inner: "Make art, or sit with it. Sing. Draw. Listen to music with your eyes closed. Devotion is also a kind of love.",
    },
    warn: {
      work: "Do ugly work in a hurry, and your name stays attached to it.",
      money: "Buy happiness on credit, darling, and the bill always comes.",
      love: "Flirt with what you cannot have, and you will lose what you do have.",
      home: "Keep your home a place of complaints, and no one will want to come back to it.",
      health: "Indulge without limit, and pleasure becomes a habit that owns you.",
      inner: "Deny yourself all joy in the name of duty, and you will turn bitter. I will not allow it.",
    },
    work: {
      employed: "At your job, be the person everyone likes working with. It matters more than you think.",
      business: "In your business, make it beautiful: the presentation, the packaging, the way you greet people. Taste sells.",
      studying: "Study something you love alongside what you must.",
      seeking: "Looking for work? Dress well, speak warmly, follow up graciously. Charm opens doors.",
      retired: "Take up the art you never had time for. Now you have time.",
    },
    bond: {
      single: "Alone? Take yourself out this week. Someone who loves their own life is irresistible.",
      together: "To the one beside you, court them again, as if you had just met.",
      apart: "Some loves finish their work in us. Be grateful, then let go gracefully.",
    },
    move: {
      ingress: (when, where) => `On ${when} I glide onto new ground, and my sweetness turns toward ${where}. Make it lovely there.`,
      station: (when) => `On ${when} I turn back for a while. Old loves, old tastes and old debts of the heart may return. Be wise with them.`,
      contact: (when, natal) => `On ${when} I kiss the place where ${natal} stood when you were born. Expect a little sweetness there.`,
    },
    practice: "This Friday, make something beautiful: a meal, a corner of your home, a song. Share white sweets with someone, if you like.",
    close: "Go gently, darling. Joy is not a reward. It is part of the path.",
    wisdom: "Let me teach you what most people never learn. Pleasure is not the enemy of a good life. It is part of it. Beauty, love, music, a meal cooked with care: these are not distractions from the sacred. They are the sacred, met through the senses. The whole art is to enjoy without being owned.",
    bridge: { years: "Now let me tell you about the seasons of your heart.", push: "So here is what I want for you, darling.", heed: "And a little truth, wrapped in silk.", go: "Now go." },
  },

  Rahu: {
    manner: "Low. Hungry. A whisper that circles you, smiling.",
    sound: "wind-eclipse",
    open: {
      main: "Shh. You can feel me, can't you? I am Rahu. These are my years in your life. Years of hunger. Let us make them years of rising.",
      sub: "Shh. You can feel me, can't you? I am Rahu. For this stretch of your life, I have come to stir your hunger.",
      guest: "You called the shadow? Brave. I am Rahu.",
    },
    stage: {
      student: "You want more than the life you were handed. Good. Want it. But know exactly what you want, or I will choose for you.",
      builder: "You want the bigger role, the foreign land, the strange new path. Go. But ask yourself each time: am I running towards something, or away?",
      householder: "You have achieved a lot, and still a voice says: is this all? That voice is mine. Listen to it. Do not obey it blindly.",
      elder: "The world is changing faster than anyone expected. Stay curious. Learn one new thing from someone young.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a} and I hold them until you are ${b}. Long, restless years. You will not stay the same person through them.`
      : tense === "past"
        ? `I held your years from ${a} to ${b}. You wanted things then. Some you got. Some got you.`
        : `My own years come to you at ${a}. Know what you truly want before then, or the wanting will lead you.`,
    inside: (lord, ess, until) => `Inside my years, ${lord} holds this stretch until ${until}: ${ess}. I make it bigger. Use that.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. Until ${until}, I am in this stretch, making everything louder. Want carefully.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Now the appetite wakes up.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Get what you are chasing before then, or let it go.`,
    area: {
      work: "Chase the new: a new technology, a new field, the opportunity abroad. But read the fine print twice. Bold is good. Blind is not.",
      money: "If it sounds too good, sleep on it for three nights. Chase growth, not illusions.",
      love: "Let love surprise you. But be honest about what you want. Do not promise what you cannot give.",
      home: "If you must break a family pattern, break it openly and with respect. Leaving does not mean burning the bridge.",
      health: "Watch your appetites: screens, stimulants, the scroll that never ends. Give yourself one day a week of less.",
      inner: "Explore strange ideas. Keep one foot on the ground. Check what you learn with people you trust.",
    },
    warn: {
      work: "Lie on your way up, and you will spend your life guarding the lie.",
      money: "Chase quick money, and quick money comes back with its bill.",
      love: "Hide who you are to be loved, and you will be loved as somebody else.",
      home: "Cut your roots to grow taller, and the first strong wind will find you.",
      health: "Feed every craving, and you will never feel full.",
      inner: "Swallow every idea whole, and you will forget your own mind.",
    },
    work: {
      employed: "At your job, go for the unusual role the others are scared of.",
      business: "In your business, try the bold idea. But test it small first.",
      studying: "Pick the subject nobody in your family has studied. And finish it.",
      seeking: "Looking for work? Look past the obvious: new fields, new cities, new countries.",
      retired: "Try something nobody expects of you. Surprise them.",
    },
    bond: {
      single: "Alone? You may be drawn to someone very different from you. Good. Just keep your eyes open.",
      together: "To the one beside you, tell them what you secretly want. Secrets are my food. Starve me.",
      apart: "Do not chase the past. I am the master of illusion, and that one is an illusion.",
    },
    move: {
      ingress: (when, where) => `On ${when} I slide onto new ground, and my hunger turns toward ${where}. Want wisely there.`,
      station: (when) => `On ${when} I hold still. Something you have been chasing may show its true face.`,
      contact: (when, natal) => `On ${when} I swallow the place where ${natal} stood when you were born, for a while. Expect strange, sudden pulls there. Do not leap. Look.`,
    },
    practice: "This Saturday, spend a few hours without screens, or give away something you wanted to keep. Pray to Durga, if that is your way.",
    close: "I will be around. I always am, at the edge of things. Want wisely.",
    wisdom: "Understand me. I am a head without a body. I can taste, but I can never feel full. That is why I push you toward the new, the foreign, the forbidden. I am the engine of every ambition anyone ever had. But an engine needs a driver. If you do not steer me, I will steer you.",
    bridge: { years: "Let me tell you where the hunger has taken you.", push: "So here is what I whisper to you.", heed: "And here is the trap. Listen closely.", go: "Enough." },
  },

  Ketu: {
    manner: "Few words. Long silences. Each one lands like a stone in a well.",
    sound: "silence-bell",
    open: {
      main: "Quiet. I am Ketu. These are my years in your life. I do not say much.",
      sub: "Quiet. I am Ketu. For this stretch of your life, I have come to take away what you do not need.",
      guest: "You called. I am Ketu. Listen.",
    },
    stage: {
      student: "You feel different from the others. Older, or further away. You are not broken. Some souls arrive already remembering.",
      builder: "In the middle of success, you sometimes feel nothing. That emptiness is a door. Walk through it.",
      householder: "You have collected roles, things, duties. Some no longer fit. Put one down.",
      elder: "This is my season. Letting go. Remembering. It is not loss. It is lightness.",
    },
    years: (tense, a, b) => tense === "now"
      ? `I took your years at ${a}. I leave at ${b}. These are years of letting go.`
      : tense === "past"
        ? `I held your years from ${a} to ${b}. Something ended then. It had to.`
        : `My own years come to you at ${a}. Travel lighter before then.`,
    inside: (lord, ess, until) => `Within my years, ${lord} holds this stretch until ${until}: ${ess}. Hold it loosely.`,
    sub: (until, ml, me) => `${ml} rules your longer years: ${me}. Until ${until}, I am in this stretch, cutting away what is finished.`,
    before: (lord, ess, a, b) => `Before me, ${lord} held your years from ${a} to ${b}: years that bring ${ess}. Let them be over.`,
    next: (lord, ess, when) => `In ${when}, ${lord} takes the next stretch: ${ess}. Arrive empty-handed. You will be able to hold more.`,
    area: {
      work: "If something in your work has finished, let it finish with dignity. Do not cling to a role because you are used to it.",
      money: "Give away one thing you do not need. Keep what is enough.",
      love: "Love without owning. Give space. Take it when you need it.",
      home: "Honour your ancestors. Keep what was good. Let the rest end with you.",
      health: "Rest. Listen to your body without panic. See someone qualified if something lingers.",
      inner: "Sit in silence ten minutes a day. Trust your quiet knowing.",
    },
    warn: {
      work: "Cling to a finished role, and I will take it anyway.",
      money: "Hoard, and the hoard will weigh more than it is worth.",
      love: "Grip too tightly, and what you hold will slip through.",
      home: "Repeat your family's old wounds, and you pass them on.",
      health: "Ignore the quiet signals, and they will have to grow louder.",
      inner: "Fill every silence with noise, and you will never hear yourself.",
    },
    work: {
      employed: "At your job, do the work. Let go of the need to be noticed.",
      business: "In your business, cut what is not working. Quickly. Quietly.",
      studying: "Go deep into one thing. Not wide.",
      seeking: "Looking for work? Perhaps the old path is closing for a reason. Look sideways.",
      retired: "Pray. Sit. Walk. You have arrived.",
    },
    bond: {
      single: "Alone. Good. Learn to be whole on your own.",
      together: "To the one beside you: silence together is also love.",
      apart: "It is done. Bless it. Go.",
    },
    move: {
      ingress: (when, where) => `On ${when} I move onto new ground, and my letting go turns toward ${where}. Something there will lighten.`,
      station: (when) => `On ${when} I am still. So be still.`,
      contact: (when, natal) => `On ${when} I touch the place where ${natal} stood when you were born. Something there may loosen. Let it.`,
    },
    practice: "This Tuesday, sit for ten minutes in silence, or pray to Ganesha, if that is your way. Give a blanket or some food to someone who has nothing.",
    close: "That is all. Go lightly.",
    wisdom: "I am a body without a head. I do not want. That is my gift. Whatever you have already mastered, I make you weary of, so that you can move on. When something you once loved suddenly feels empty, that is me. It is not a loss. It is a graduation.",
    bridge: { years: "Where you stand in time.", push: "What I ask.", heed: "Know this.", go: "Enough." },
  },
};
