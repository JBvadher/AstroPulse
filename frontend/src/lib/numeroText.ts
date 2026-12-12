/** Meanings for the numerology tab. Written in plain language; drawn from the Pythagorean tradition
 *  (Decoz-style core numbers, cycles and planes), Cheiro's Chaldean compounds and Indian numerology's
 *  planetary rulers. Nothing here promises outcomes. */

export interface NumText {
  title: string; core: string; gifts: string[]; shadow: string[]; work: string[]; love: string; lesson: string;
  soul: string; outer: string; talent: string; birthday: string; phase: string; month: string; day: string;
}

export const NUM: Record<number, NumText> = {
  1: {
    title: "The Pioneer",
    core: "You are here to lead, start and stand on your own feet. Your energy is direct, original and self-driven: you would rather carve a new path than follow a crowded one. Life keeps handing you moments where you must decide alone, and each one makes you stronger.",
    gifts: ["Courage to go first", "Original ideas and the drive to execute them", "Decisiveness under pressure", "Self-motivation that doesn't need applause"],
    shadow: ["Impatience with slower people", "Stubbornness, the need to be right", "Loneliness from doing everything yourself", "Self-doubt hidden behind a confident face"],
    work: ["Founder or entrepreneur", "Leadership and management", "Inventor, designer or innovator", "Defence, police or sport", "Politics and public office", "Independent consulting"],
    love: "You need a partner who admires your drive but has a life of their own. Clinginess suffocates you; respect and space make you loyal and generous.",
    lesson: "Lead without dominating: real strength makes room for others.",
    soul: "Deep down you want independence and the freedom to do things your way. Being first, being original and being respected for what you achieved yourself is what fulfils you.",
    outer: "People see you as confident, capable and in charge, sometimes more forceful than you realise. You make a strong first impression.",
    talent: "Your natural talent is initiative: turning an idea into reality through sheer willpower. You do your best work when you are trusted to lead.",
    birthday: "a special gift for starting things and standing apart",
    phase: "A period of independence and new beginnings. You are pushed to stand on your own, take charge and prove what you can do.",
    month: "Start something new and take the lead.", day: "Begin, decide, act.",
  },
  2: {
    title: "The Peacemaker",
    core: "You are the diplomat and the healer of the numbers. You read moods, sense what is unsaid and bring people together. Your power is quiet: patience, tact and the ability to make others feel understood.",
    gifts: ["Deep intuition about people", "Tact and diplomacy", "Patience and an eye for detail", "A talent for partnership and teamwork"],
    shadow: ["Oversensitivity to criticism", "Indecision and fear of conflict", "Putting everyone first until you are drained", "Mood swings when unappreciated"],
    work: ["Counselling, therapy or HR", "Mediation, law or diplomacy", "Teaching and child care", "Music, art and design", "Healthcare and nursing", "Trusted number-two roles"],
    love: "Love matters enormously to you. You are devoted, romantic and attentive, and you need the same reassurance back. A calm, kind partner brings out your best.",
    lesson: "Cooperate without disappearing: your needs count too.",
    soul: "Your heart wants harmony, love and companionship. You are happiest when you belong, when the people you love are at peace and when you are truly appreciated.",
    outer: "People see you as gentle, approachable and kind: the one they confide in. You can seem shy at first.",
    talent: "Your talent is bringing people together. You notice details others miss and can make almost any partnership work.",
    birthday: "a special gift for sensing feelings and making peace",
    phase: "A period of patience, partnership and relationships. Progress comes through cooperation, not force: let things ripen.",
    month: "Cooperate, listen and be patient.", day: "Partner up, go gently.",
  },
  3: {
    title: "The Creative Communicator",
    core: "You are the creative spark: expressive, social and full of ideas. Words, art, humour and optimism come naturally, and you lift the mood of any room. In Indian numerology 3 belongs to Jupiter, which adds wisdom, faith and a love of learning.",
    gifts: ["A gift for words, writing and speaking", "Creativity and imagination", "Optimism that inspires others", "Charm and social ease", "A love of learning and teaching"],
    shadow: ["Scattering energy over too many things", "Moodiness or exaggeration", "Avoiding hard, boring work", "Sensitivity to criticism of your work"],
    work: ["Writing, media and journalism", "Teaching, training and coaching", "Acting, music and entertainment", "Marketing, sales and PR", "Design and the arts", "Law, advisory and consulting"],
    love: "You need fun, conversation and affection. A partner who laughs with you and gives you room to express yourself keeps the spark alive.",
    lesson: "Focus your gifts: depth turns talent into mastery.",
    soul: "Your heart wants to express itself and be enjoyed: to create, share ideas and bring joy to others.",
    outer: "People see you as charming, witty and fun, with a bright, friendly energy that draws people in.",
    talent: "Your talent is self-expression in every form: speaking, writing, performing, teaching. You turn ideas into something people can feel.",
    birthday: "a special gift for words, creativity and lifting people's spirits",
    phase: "A period of self-expression, creativity and social life. Your talents get noticed, and friendships and joy expand.",
    month: "Express yourself, socialise and create.", day: "Speak, write, enjoy.",
  },
  4: {
    title: "The Builder",
    core: "You are the foundation-layer: practical, disciplined and dependable. You build things that last through steady effort, systems and hard work. In Indian numerology 4 belongs to Rahu, which adds an unconventional streak: you often see a smarter, different way to do things.",
    gifts: ["Discipline and stamina", "Practical, systematic thinking", "Reliability: people can count on you", "Unconventional problem-solving", "Honesty and loyalty"],
    shadow: ["Rigidity and resistance to change", "Workaholism and worry", "Feeling that life is all struggle and delay", "Bluntness that can hurt"],
    work: ["Engineering and technology", "Accounting, finance and audit", "Architecture and construction", "Operations and management", "Research, data and IT", "Law, government and administration"],
    love: "You show love through loyalty and acts of service more than words. You want a stable, trustworthy partner and a secure home.",
    lesson: "Build steadily, but stay flexible: not every plan needs to be perfect.",
    soul: "Your heart wants security, order and a solid life you have built yourself. You feel at peace when things are organised and your future is safe.",
    outer: "People see you as serious, reliable and grounded: someone who gets things done.",
    talent: "Your talent is turning vision into structure: planning, organising and building step by step until the job is done right.",
    birthday: "a special gift for organising, building and seeing a job through",
    phase: "A period of hard work and foundations. Effort now creates long-term security; shortcuts don't pay.",
    month: "Organise, plan and work steadily.", day: "Work, fix, organise.",
  },
  5: {
    title: "The Free Spirit",
    core: "You are the adventurer: quick, curious and versatile. You learn fast, adapt to anything and come alive with variety, travel and new people. Mercury, the ruler of 5, gives you a sharp mind and a way with words and business.",
    gifts: ["Quick intelligence and wit", "Adaptability: you thrive on change", "Persuasion, sales and communication", "Courage to take calculated risks", "A youthful, magnetic energy"],
    shadow: ["Restlessness and boredom", "Unfinished projects", "Impulsiveness with money or pleasure", "Fear of commitment"],
    work: ["Sales, marketing and business", "Travel, tourism and aviation", "Media and communication", "Trading and finance", "Start-ups and digital work", "Events and entertainment"],
    love: "You need a partner who is also a friend and an adventure buddy. Routine and control push you away; freedom and fun keep you close.",
    lesson: "Use freedom wisely: discipline is what makes freedom last.",
    soul: "Your heart wants freedom, variety and experience: to travel, explore and never feel trapped.",
    outer: "People see you as lively, interesting and adventurous, the life of the conversation.",
    talent: "Your talent is versatility: communicating, selling, adapting and connecting ideas and people faster than anyone.",
    birthday: "a special gift for quick thinking, adapting and connecting with anyone",
    phase: "A period of change, movement and freedom. Expect travel, new people and openings that reward quick action.",
    month: "Embrace change, travel and network.", day: "Explore, adapt, connect.",
  },
  6: {
    title: "The Nurturer",
    core: "You are the caretaker and the harmoniser: responsible, loving and drawn to beauty. Home, family and community matter deeply to you, and people naturally turn to you for help. Venus, the ruler of 6, adds charm, taste and an eye for comfort and art.",
    gifts: ["Love, care and responsibility", "A sense of beauty, art and comfort", "Healing and counselling ability", "Loyalty and fairness", "Making any space feel like home"],
    shadow: ["Taking on everyone's problems", "Perfectionism and worry", "Interfering out of love", "Self-sacrifice that turns into resentment"],
    work: ["Healthcare, medicine and healing", "Teaching and social work", "Design, fashion, beauty and the arts", "Hospitality and food", "Counselling and HR", "Luxury, real estate and interiors"],
    love: "You are devoted and protective; love and family are central to your happiness. You need appreciation for all you give.",
    lesson: "Care without controlling, and give without losing yourself.",
    soul: "Your heart wants love, a happy home and to be needed. Harmony and beauty around you bring deep contentment.",
    outer: "People see you as warm, caring and trustworthy, with natural grace and good taste.",
    talent: "Your talent is responsibility and care: healing, teaching, beautifying and making communities work.",
    birthday: "a special gift for caring, beauty and making people feel at home",
    phase: "A period of responsibility, love and family. Home, marriage, children and community take centre stage.",
    month: "Focus on home, love and duties.", day: "Care, beautify, help.",
  },
  7: {
    title: "The Seeker",
    core: "You are the thinker and the mystic: analytical, intuitive and drawn to the deeper truths of life. You need time alone to think, and you trust what you have tested yourself. Ketu, the ruler of 7 in Indian numerology, gives strong intuition and a spiritual streak.",
    gifts: ["A deep, analytical mind", "Strong intuition and inner knowing", "Research and specialist expertise", "Spiritual insight", "Calm under pressure"],
    shadow: ["Isolation and secrecy", "Suspicion and over-analysis", "Coldness when hurt", "Perfectionism that delays action"],
    work: ["Research, science and analysis", "Technology, data and engineering", "Spirituality, astrology and philosophy", "Investigation and law", "Writing and academia", "Specialised medicine and healing"],
    love: "You open up slowly and need a partner who respects your need for space and depth. Small talk leaves you cold; a meeting of minds wins your heart.",
    lesson: "Trust life as much as your mind: faith completes knowledge.",
    soul: "Your heart wants understanding: to know why, to find the truth and to have peace and quiet to think.",
    outer: "People see you as reserved, thoughtful and a little mysterious, someone with hidden depths.",
    talent: "Your talent is depth: analysing, researching and seeing beneath the surface to what is really going on.",
    birthday: "a special gift for insight, research and intuition",
    phase: "A period of study, reflection and inner growth. Specialise, research and spend time with yourself; the reward is wisdom and mastery.",
    month: "Reflect, study and rest.", day: "Think, research, rest.",
  },
  8: {
    title: "The Powerhouse",
    core: "You are built for achievement and authority: ambitious, practical and resilient. You understand money, power and how organisations work. Saturn, the ruler of 8, makes success slower but solid: what you build tends to last.",
    gifts: ["Ambition and executive ability", "Financial and business sense", "Resilience after setbacks", "Sound judgement and authority", "Patience to play the long game"],
    shadow: ["Workaholism and stress", "Measuring your worth by money", "Controlling or harsh behaviour", "Delays and heavy duties early in life"],
    work: ["Business and leadership", "Banking, finance and investment", "Law, judiciary and government", "Real estate and construction", "Mining, energy and heavy industry", "Large organisations"],
    love: "You are loyal and protective but tend to show love by providing rather than with words. A partner who respects your ambition and softens your edges is ideal.",
    lesson: "Use power and money as tools for good, not as a measure of your worth.",
    soul: "Your heart wants success, security and respect: to build something substantial and be in control of your life.",
    outer: "People see you as capable, authoritative and successful, someone who means business.",
    talent: "Your talent is management: organising people and money at scale and achieving big, lasting results.",
    birthday: "a special gift for business, authority and lasting results",
    phase: "A period of ambition, money and power. Career and finances move forward when you are organised, confident and fair.",
    month: "Push for results and handle money matters.", day: "Decide, manage, invest.",
  },
  9: {
    title: "The Humanitarian",
    core: "You are the old soul with a big heart: compassionate, idealistic and courageous. Mars, the ruler of 9, gives you fighting energy for causes you believe in, and you are happiest when your life serves something larger than yourself.",
    gifts: ["Compassion and generosity", "Courage and energy", "Broad vision and wisdom", "Creative and artistic talent", "The ability to inspire and lead causes"],
    shadow: ["Anger and impulsiveness", "Holding on to the past", "Giving until you are exhausted", "Disappointment when others don't meet your ideals"],
    work: ["Medicine, surgery and healing", "Social work, NGOs and public service", "Defence, police and sport", "Arts, film and music", "Teaching and spiritual work", "Engineering and technical fields"],
    love: "You love deeply and generously, and you need a partner who shares your ideals. Let go of past hurts so love can stay fresh.",
    lesson: "Serve the world without losing yourself, and learn to let go gracefully.",
    soul: "Your heart wants to make a difference: to help, heal and leave the world better than you found it.",
    outer: "People see you as warm, generous and inspiring, with a strong, magnetic presence.",
    talent: "Your talent is vision and compassion in action: inspiring others, championing causes and creating with a big heart.",
    birthday: "a special gift for compassion, courage and seeing the big picture",
    phase: "A period of completion, service and letting go. Finish what is done, forgive, and make room for a new chapter.",
    month: "Finish, clear out and give.", day: "Complete, forgive, give.",
  },
  11: {
    title: "The Illuminator (master number)",
    core: "11 is a master number: the 2's sensitivity raised to a higher voltage. You are intuitive, inspired and often ahead of your time, with a feeling that you are meant to uplift others. The intensity can bring nervous energy and self-doubt until you learn to trust your inner voice.",
    gifts: ["Powerful intuition and inspiration", "Charisma that moves people", "Spiritual sensitivity", "Visionary ideas", "A healing presence"],
    shadow: ["Nervous tension and anxiety", "Self-doubt about your gifts", "Feeling misunderstood", "Swinging between highs and lows"],
    work: ["Spiritual teaching, astrology and healing", "Counselling and psychology", "Arts, music and film", "Inventing and visionary technology", "Public speaking and media", "Diplomacy and advocacy"],
    love: "You need a deep, soulful partner who understands your sensitivity. With the right person you are incredibly devoted.",
    lesson: "Trust your intuition and ground it in practical life.",
    soul: "Your heart wants to inspire, to connect with something higher and to be a light for others.",
    outer: "People see you as magnetic, sensitive and somehow different, an old soul with an unusual presence.",
    talent: "Your talent is inspiration: channelling ideas, insight and vision that move people.",
    birthday: "a special gift for intuition and inspiring others",
    phase: "A master period of inspiration and spiritual growth. Intuition runs high and recognition is possible, but so is nervous strain: stay grounded.",
    month: "Trust your intuition.", day: "Listen within.",
  },
  22: {
    title: "The Master Builder (master number)",
    core: "22 is the most powerful master number: the 4's practicality joined with the 11's vision. You can turn big dreams into real, lasting structures that serve many people. The pressure is real: you may feel you must achieve something significant.",
    gifts: ["Vision with practical execution", "Leading large projects", "Discipline and a huge capacity for work", "Building institutions", "Global, big-picture thinking"],
    shadow: ["Overwhelm from huge expectations", "Control and perfectionism", "Settling for less out of fear", "Burnout"],
    work: ["Large enterprises", "Architecture and engineering", "Government, policy and international work", "Social reform and NGOs", "Finance and infrastructure", "Technology platforms"],
    love: "You need a partner who supports your mission and keeps you human. Make time for love: it grounds you.",
    lesson: "Build big dreams one practical step at a time.",
    soul: "Your heart wants to build something meaningful and lasting that serves many people.",
    outer: "People see you as capable, steady and impressive, someone who can carry big responsibility.",
    talent: "Your talent is master building: organising vision, people and resources into lasting achievements.",
    birthday: "a special gift for building something that lasts",
    phase: "A master period for building something significant. Big projects are possible with discipline; avoid overwhelm.",
    month: "Build something that lasts.", day: "Plan big, act practically.",
  },
  33: {
    title: "The Master Teacher (master number)",
    core: "33 is the master teacher: the 6's love raised to selfless service. You are here to uplift, heal and teach through compassion and example. It is a demanding vibration: the higher path asks you to care for others without becoming a martyr.",
    gifts: ["Compassion and healing", "Inspiring teaching", "Creativity in service of others", "Emotional wisdom", "Selfless devotion"],
    shadow: ["Martyrdom and self-neglect", "Feeling responsible for everyone", "Emotional overwhelm", "Unrealistic ideals"],
    work: ["Teaching and mentoring", "Healing and medicine", "Counselling and spiritual guidance", "Art with a message", "Social service and NGOs", "Caregiving professions"],
    love: "Love is your path and you give enormously. Choose a partner who gives back, and let yourself be cared for too.",
    lesson: "Serve with love, but include yourself in the circle of care.",
    soul: "Your heart wants to heal, teach and lift up the world through love.",
    outer: "People see you as nurturing, wise and deeply kind, a natural mentor.",
    talent: "Your talent is compassionate guidance: teaching and healing in ways that change lives.",
    birthday: "a special gift for teaching and healing",
    phase: "A master period of service and teaching. Responsibilities grow, and so does your power to uplift others.",
    month: "Teach, heal and serve.", day: "Care deeply.",
  },
};
export const numText = (n: number): NumText => NUM[n] ?? NUM[((n - 1) % 9) + 1];

export const YEAR: Record<number, { theme: string; text: string; do: string[]; avoid: string[] }> = {
  1: { theme: "New beginnings", text: "The first year of a new nine-year cycle. What you start now sets the tone for the next nine years.", do: ["Start the project, job or habit you have been postponing", "Take the initiative and back yourself", "Set clear goals for the next nine years"], avoid: ["Waiting for permission", "Dwelling on the last cycle"] },
  2: { theme: "Patience and partnership", text: "Seeds planted last year grow quietly. Relationships, teamwork and patience matter more than pushing.", do: ["Nurture relationships and partnerships", "Pay attention to details", "Be patient with slow progress"], avoid: ["Forcing outcomes", "Overreacting emotionally"] },
  3: { theme: "Expression and joy", text: "A social, creative year. Your talents get noticed and life feels lighter.", do: ["Create, write, speak and share your work", "Socialise and network", "Enjoy life and travel for fun"], avoid: ["Scattering your energy", "Overspending on pleasures"] },
  4: { theme: "Hard work and foundations", text: "A year to build: work, health routines, finances and home all need structure.", do: ["Organise money and paperwork", "Work steadily toward long-term goals", "Build healthy routines"], avoid: ["Shortcuts and risky schemes", "Neglecting rest"] },
  5: { theme: "Change and freedom", text: "The midpoint of the cycle brings change, travel and new opportunities.", do: ["Say yes to new experiences", "Travel, learn and network", "Refresh your image and skills"], avoid: ["Impulsive decisions", "Excess with food, money or pleasure"] },
  6: { theme: "Love, home and responsibility", text: "Family, relationships and home take centre stage, and commitments deepen.", do: ["Invest in home and family", "Strengthen or formalise relationships", "Help others and be of service"], avoid: ["Carrying everyone's burdens", "Perfectionism at home"] },
  7: { theme: "Reflection and inner growth", text: "A quieter year for study, rest, health and spiritual growth. Results come from depth, not hustle.", do: ["Study, research or specialise", "Rest and look after your health", "Meditate and reflect"], avoid: ["Forcing big expansions", "Isolating completely"] },
  8: { theme: "Power, money and results", text: "The harvest of your effort: career, finances and recognition move forward.", do: ["Ask for the promotion, raise or deal", "Make strategic money moves", "Take charge and lead"], avoid: ["Cutting ethical corners", "Overworking"] },
  9: { theme: "Completion and release", text: "The last year of the cycle: finish, clear out and forgive to make room for the next cycle.", do: ["Complete unfinished projects", "Declutter and let go of what is done", "Give back and forgive"], avoid: ["Starting major new ventures", "Clinging to what is ending"] },
};

export const CHALLENGE: Record<number, { title: string; text: string }> = {
  0: { title: "The choice challenge", text: "No single weakness dominates. You meet every challenge a little and must choose your own path of growth, the mark of an old soul who is free to choose." },
  1: { title: "Independence", text: "Learning to stand up for yourself without dominating. Strong-willed people may test your confidence until you trust your own voice." },
  2: { title: "Sensitivity", text: "Oversensitivity and fear of conflict. The lesson is to hold your ground in relationships without losing yourself in other people's needs." },
  3: { title: "Expression", text: "Self-doubt about expressing yourself: either holding back or scattering your energy. The lesson is to speak your truth with confidence." },
  4: { title: "Discipline", text: "Learning order and patience without becoming rigid. Work, health and money ask for structure and steady effort." },
  5: { title: "Freedom", text: "Restlessness and impulsiveness. The lesson is to tell healthy change apart from escape, and to commit without feeling trapped." },
  6: { title: "Responsibility", text: "Caring for others without controlling them or becoming a martyr, and letting people (yourself included) be imperfect." },
  7: { title: "Trust", text: "Isolation, doubt and over-analysis. The lesson is to balance your mind with faith and to let people in." },
  8: { title: "Power", text: "Your relationship with money, power and authority. The lesson is to see them as tools, not as a measure of your worth." },
};

export const LESSON: Record<number, string> = {
  1: "Self-confidence and independence: learning to stand up for yourself and decide without leaning on others.",
  2: "Patience, tact and cooperation: working with others, minding details and being sensitive to feelings.",
  3: "Self-expression and joy: speaking up, sharing your ideas and not taking life too seriously.",
  4: "Discipline and order: building routines, organising your life and finishing what you start.",
  5: "Courage to change: stepping out of your comfort zone and welcoming new experiences.",
  6: "Responsibility in relationships and family: committing to people and caring without fear.",
  7: "Faith and inner work: going beneath the surface, studying deeply and trusting your intuition.",
  8: "Money and authority: handling finances wisely and claiming your own power.",
  9: "Compassion and a broad view: thinking beyond yourself and letting go of what no longer serves you.",
};

export const DEBT: Record<number, { title: string; text: string; way: string }> = {
  13: { title: "13/4: effort over shortcuts", text: "Numerology links 13 to past shortcuts or laziness. In this life, steady effort pays and shortcuts backfire.", way: "Commit to routines and finish what you start; success follows the work." },
  14: { title: "14/5: freedom with self-control", text: "Linked to past misuse of freedom. Sudden changes and temptations can test you; balance comes through moderation.", way: "Avoid excess (food, substances, risky money) and stay adaptable." },
  16: { title: "16/7: humility and rebirth", text: "The 'falling tower' number: structures built on ego can collapse so something truer can be built. Upheavals lead to growth.", way: "Stay humble and honest in love, and keep a spiritual practice." },
  19: { title: "19/1: independence with humility", text: "Associated with past misuse of power. You may be pushed to stand alone, and to learn when to accept help.", way: "Lead fairly and let others help you." },
};

export const PASSION: Record<number, string> = {
  1: "a drive to lead and be independent", 2: "a deep need for partnership and harmony", 3: "a passion for expression, art and communication",
  4: "a love of order, structure and hard work", 5: "a hunger for freedom, travel and new experiences", 6: "a devotion to family, home and caring for others",
  7: "a fascination with knowledge, mysteries and truth", 8: "a powerful drive for success, money and authority", 9: "a calling to serve people and big ideals",
};

export const SUBCONSCIOUS: Record<number, string> = {
  9: "Very self-assured: you have tools for almost any situation and stay calm in a crisis.",
  8: "Confident and capable: you handle emergencies well, though you may try to control them.",
  7: "You analyse a crisis before acting and may step back to think first.",
  6: "Your first response to trouble is to look after the people involved; family comes first.",
  5: "Quick to react in a crisis, sometimes before thinking it through.",
  4: "Sudden events can shake you; routines and planning keep you steady.",
  3: "A crisis can scatter your focus; stop, breathe and list the very next step.",
};
export const subconsciousText = (n: number) => SUBCONSCIOUS[n] ?? "Sudden change can unsettle you; lean on trusted people and simple routines.";

export const BALANCE: Record<number, string> = {
  1: "In tough times you draw on your own strength; remember to let others help.",
  2: "Under pressure, your tact and diplomacy work best; avoid sinking into worry.",
  3: "Charm and humour carry you through; avoid making light of serious problems.",
  4: "A practical plan, faced head-on, works best; avoid becoming rigid.",
  5: "Stay flexible and look for a fresh angle; avoid escaping into distractions.",
  6: "Your caring nature helps; just don't take on everyone's troubles.",
  7: "Your analytical mind finds the answer; don't shut out people who can help.",
  8: "Your strength and resources carry you; avoid trying to control everything.",
  9: "Compassion and perspective help; avoid getting lost in emotion.",
};

export const BRIDGE: Record<number, string> = {
  0: "Already aligned: these two parts of you pull in the same direction.",
  1: "Bridge them with self-confidence: back your own decisions.",
  2: "Bridge them with patience, tact and cooperation.",
  3: "Bridge them with joyful self-expression: say what you think and feel.",
  4: "Bridge them with discipline and practical steps.",
  5: "Bridge them with flexibility and openness to change.",
  6: "Bridge them with responsibility and care for others.",
  7: "Bridge them with reflection, study and quiet time.",
  8: "Bridge them with confidence in your power and smart handling of money.",
};

export const PLANE_TEXT: Record<"physical" | "mental" | "emotional" | "intuitive", { label: string; strong: string; weak: string }> = {
  physical: { label: "Physical", strong: "You trust what you can see and touch: practical, hands-on and good with the material world.", weak: "Everyday practical matters don't excite you; simple routines help." },
  mental: { label: "Mental", strong: "You lead with your mind: logical, quick to analyse, a natural planner and problem-solver.", weak: "You decide more by feeling or instinct than by logic." },
  emotional: { label: "Emotional", strong: "You lead with your heart: imaginative, expressive, sensitive and creative.", weak: "You keep emotions private and approach life coolly." },
  intuitive: { label: "Intuitive", strong: "You have a strong sixth sense: perceptive, spiritual and guided by inner knowing.", weak: "You trust facts over hunches; intuition grows with quiet reflection." },
};

export const CORNER: Record<number, string> = {
  1: "head-on, decisively and on your own terms", 2: "carefully, sensing the mood first", 3: "with enthusiasm, ideas and lots of talk",
  4: "methodically, step by step", 5: "curiously, trying it out quickly", 6: "responsibly, thinking of how it affects others",
  7: "analytically, asking why first", 8: "strategically, with an eye on results", 9: "generously, seeing the big picture",
};
export const CAP: Record<number, string> = {
  1: "by taking charge and making the final call", 2: "cooperatively, though you may hesitate at the very end", 3: "with flair, though your focus can drift",
  4: "thoroughly, with every detail done", 5: "quickly, already eyeing the next thing", 6: "only when everyone is looked after",
  7: "only when it is right", 8: "with results you can measure", 9: "by letting go gracefully",
};
export const VOWEL: Record<number, string> = {
  1: "to take charge", 2: "to feel the situation", 3: "to express it", 4: "to look for order", 5: "curiosity",
  6: "to protect and care", 7: "to analyse", 8: "to weigh the stakes", 9: "compassion",
};

export const HARMONY_TEXT: Record<"mirror" | "natural" | "different", string> = {
  natural: "a natural match: you think and move in a similar rhythm",
  mirror: "a mirror match: you understand each other instantly but share the same blind spots",
  different: "a learning match: different rhythms that complement each other with effort and respect",
};

export const CYCLE_TEXT: Record<"Formative" | "Productive" | "Harvest", string> = {
  Formative: "Youth: the surroundings and influences that shape who you become.",
  Productive: "Adult years: your main work, career and contribution.",
  Harvest: "Later life: what you reap, enjoy and pass on.",
};

/** Cheiro's compound numbers, paraphrased. Compounds not listed share the meaning of the one they point to. */
export const CHEIRO: Record<number, { name: string; tone: "lucky" | "mixed" | "caution"; text: string }> = {
  10: { name: "Wheel of Fortune", tone: "lucky", text: "Honour, faith and self-confidence. Your name becomes known; rise and fall depend on how you use your power. Fortunate for carrying out plans." },
  11: { name: "The Clenched Hand", tone: "caution", text: "A warning of hidden trials and treachery from others. Stay alert and don't trust blindly; handled with care it builds inner strength." },
  12: { name: "The Sacrifice", tone: "caution", text: "Anxiety and being sacrificed for other people's plans. Guard your own interests and don't carry others' burdens alone." },
  13: { name: "Regeneration", tone: "mixed", text: "Not 'unlucky', but a number of upheaval and changed plans. It carries power: used wisely it renews, used carelessly it disrupts." },
  14: { name: "Movement", tone: "mixed", text: "Change, movement and dealings with many people. Good for money and short-term speculation, risky if you lean on others' advice." },
  15: { name: "The Magician", tone: "lucky", text: "Charm, eloquence and magnetism. Fortunate for gaining money, gifts and favours from others." },
  16: { name: "The Shattered Tower", tone: "caution", text: "A warning of sudden falls and upset plans. Plan carefully, stay humble and avoid risky ventures." },
  17: { name: "Star of the Magi", tone: "lucky", text: "Highly spiritual and fortunate: you rise above trials and your name tends to endure." },
  18: { name: "Material Struggle", tone: "caution", text: "Quarrels, rivalry and deception from others. Choose associates carefully and stay out of conflict." },
  19: { name: "Prince of Heaven", tone: "lucky", text: "One of the most fortunate numbers: success, esteem, honour and happiness." },
  20: { name: "The Awakening", tone: "mixed", text: "A call to action for a bigger purpose. Delays may come, but new plans and ambitions awaken." },
  21: { name: "The Crown of the Magi", tone: "lucky", text: "Advancement, honour and victory after a long struggle." },
  22: { name: "The Blinded Fool", tone: "caution", text: "A warning of illusion and poor judgement, living in a fool's paradise. Check facts and the people you trust." },
  23: { name: "Royal Star of the Lion", tone: "lucky", text: "Very fortunate: help from superiors and protection from people in high places." },
  24: { name: "Love and Patronage", tone: "lucky", text: "Help from people of rank, and gains through love and partnership." },
  25: { name: "Strength through Experience", tone: "lucky", text: "Success that comes after trials, and wisdom from watching people and life. Most fortunate later in life." },
  26: { name: "Bad Partnerships", tone: "caution", text: "Warnings of loss through bad advice, speculation or partnerships. Choose associates very carefully." },
  27: { name: "The Sceptre", tone: "lucky", text: "Authority, power and command. Your own ideas and creative work bring rewards." },
  28: { name: "Contradictions", tone: "caution", text: "Great promise, but losses through trusting others, opposition and competition. Protect what you build." },
  29: { name: "Uncertainty", tone: "caution", text: "Uncertainty, deception and trials, especially in relationships. Be watchful about whom you trust." },
  30: { name: "Thoughtful Deduction", tone: "mixed", text: "A reflective, superior mind that puts material things second. Neither lucky nor unlucky: it depends on your outlook." },
  31: { name: "The Recluse", tone: "mixed", text: "Self-contained and independent but often lonely. Less fortunate for worldly success, good for deep work." },
  32: { name: "Magical Power", tone: "lucky", text: "Brings people together. Fortunate when you trust your own judgement over others' stubbornness." },
  37: { name: "Fortune in Love", tone: "lucky", text: "Fortunate friendships, love and partnerships. Very favourable for relationships and joint work." },
  43: { name: "Revolution", tone: "caution", text: "Upheaval, strife and obstacles. Not fortunate; stay flexible and avoid confrontation." },
  51: { name: "The Warrior", tone: "mixed", text: "Sudden advancement and great power, but it can make enemies. Stay careful as you rise." },
};
const SAME: Record<number, number> = { 33: 24, 34: 25, 35: 26, 36: 27, 38: 29, 39: 30, 40: 31, 41: 32, 42: 24, 44: 26, 45: 27, 46: 37, 47: 29, 48: 30, 49: 31, 50: 32, 52: 43 };
export const cheiro = (n: number) => CHEIRO[SAME[n] ?? n];

export const PLANET_INFO: Record<string, { gem: string; strong?: boolean; metal: string; mantra: string; habit: string }> = {
  Sun: { gem: "Ruby (Manik)", metal: "Gold or copper", mantra: "Om Hraam Hreem Hraum Sah Suryaya Namah", habit: "Offer water to the rising Sun and keep your word." },
  Moon: { gem: "Pearl (Moti)", metal: "Silver", mantra: "Om Shraam Shreem Shraum Sah Chandraya Namah", habit: "Spend time near water and keep close to your mother." },
  Jupiter: { gem: "Yellow sapphire (Pukhraj)", metal: "Gold", mantra: "Om Graam Greem Graum Sah Gurave Namah", habit: "Respect teachers and elders; support someone's education." },
  Rahu: { gem: "Hessonite (Gomed)", strong: true, metal: "Ashtadhatu (mixed metals)", mantra: "Om Bhraam Bhreem Bhraum Sah Rahave Namah", habit: "Keep routines and avoid shortcuts and intoxicants." },
  Mercury: { gem: "Emerald (Panna)", metal: "Bronze", mantra: "Om Braam Breem Braum Sah Budhaya Namah", habit: "Feed green leaves to a cow and keep learning." },
  Venus: { gem: "Diamond (Heera) or white sapphire", metal: "Silver or platinum", mantra: "Om Draam Dreem Draum Sah Shukraya Namah", habit: "Keep your space clean and beautiful, and honour the women in your life." },
  Ketu: { gem: "Cat's eye (Lehsunia)", strong: true, metal: "Panchdhatu (five metals)", mantra: "Om Sraam Sreem Sraum Sah Ketave Namah", habit: "Meditate daily and feed stray dogs." },
  Saturn: { gem: "Blue sapphire (Neelam)", strong: true, metal: "Iron or steel", mantra: "Om Praam Preem Praum Sah Shanaye Namah", habit: "Be punctual and serve workers and the elderly." },
  Mars: { gem: "Red coral (Moonga)", metal: "Copper", mantra: "Om Kraam Kreem Kraum Sah Bhaumaya Namah", habit: "Exercise daily; many recite the Hanuman Chalisa on Tuesdays." },
};

export const DIR_NAME: Record<string, string> = { N: "North", NE: "North-East", E: "East", SE: "South-East", S: "South", SW: "South-West", W: "West", NW: "North-West" };
