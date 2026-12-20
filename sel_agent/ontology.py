"""The fixed vocabulary of the project: competencies, teaching strategies, ages.

The 15 competency NAMES follow the open-access EmoSocio model used by the paper
(doi.org/10.1109/ACCESS.2026.3671870). The definitions are our own short wording.
`cues` are words a teacher might use; they let us spot a competency without an LLM.
"""

# id: (display name, level, definition, cue words)
COMPETENCIES = {
    "self-awareness": ("Self-awareness", "individual", "Noticing what you feel, naming it, and seeing how it affects what you do.",
        ["self awareness", "name their feelings", "naming feelings", "identify emotions", "recognise emotions", "recognize emotions", "know how they feel", "understand their own"]),
    "emotional-regulation": ("Emotional regulation", "individual", "Calming or redirecting strong feelings so you can still act well under stress.",
        ["emotional regulation", "self regulation", "calm down", "calming", "anger", "angry", "tantrum", "meltdown", "outburst", "exam stress", "stress", "anxious", "nervous", "self control", "lose their temper"]),
    "self-motivation": ("Self-motivation", "individual", "Keeping going toward a goal even when it is hard or boring.",
        ["self motivation", "motivation", "motivated", "unmotivated", "give up", "giving up", "persever", "persistence", "goal setting", "set goals", "effort"]),
    "optimism": ("Optimism", "individual", "Expecting that things can go well and that effort can change the outcome.",
        ["optimism", "optimistic", "hopeful", "hope", "positive thinking", "negative thinking", "pessimis", "gratitude"]),
    "self-esteem": ("Self-esteem", "individual", "Seeing your own worth, strengths and progress fairly.",
        ["self esteem", "self worth", "confidence", "confident", "self image", "feel worthless", "strengths", "believe in themselves"]),
    "empathy": ("Empathy", "interpersonal", "Sensing what another person feels and taking their view seriously.",
        ["empathy", "empathetic", "empathic", "other people's feelings", "others' feelings", "each other's feelings", "perspective taking", "kindness", "kind to", "compassion", "caring"]),
    "teamwork": ("Teamwork", "interpersonal", "Sharing work, credit and responsibility to reach a common goal.",
        ["teamwork", "team work", "cooperate", "cooperation", "collaborate", "work together", "group work", "working in groups", "sharing responsibility"]),
    "flexibility": ("Flexibility", "interpersonal", "Adjusting your behaviour when people, plans or situations change.",
        ["flexibility", "flexible", "adapt", "adaptability", "cope with change", "plans change", "rigid"]),
    "emotional-expression": ("Emotional expression", "interpersonal", "Telling others what you feel clearly and safely.",
        ["emotional expression", "express their feelings", "express feelings", "expressing emotions", "express emotions", "express their emotions", "talk about feelings", "talk about their feelings", "bottle up", "open up"]),
    "assertiveness": ("Assertiveness", "interpersonal", "Stating needs, limits and opinions directly while respecting others.",
        ["assertive", "assertiveness", "say no", "saying no", "stand up for", "speak up", "peer pressure", "boundaries", "personal limits"]),
    "influence": ("Influence", "interpersonal", "Affecting how others feel or act in a positive and honest way.",
        ["influence", "leadership", "leaders", "persuade", "persuasion", "role model", "upstander"]),
    "relationships": ("Relationships", "interpersonal", "Starting, keeping and repairing friendships and other bonds.",
        ["relationships", "friendship", "friendships", "friends", "make friends", "lonely", "loneliness", "left out", "excluded", "isolated"]),
    "group-emotional-awareness": ("Group emotional awareness", "group", "The class noticing the mood of the whole group.",
        ["group emotional awareness", "mood of the class", "class mood", "mood of the group", "read the room"]),
    "group-emotional-regulation": ("Group emotional regulation", "group", "The class handling conflict and recovering from bad moments together.",
        ["group emotional regulation", "conflict", "conflicts", "fights", "fighting", "arguments", "arguing", "quarrel", "resolve disputes"]),
    "group-emotional-climate": ("Group emotional climate", "group", "A shared sense of safety, belonging and support in the class.",
        ["group emotional climate", "emotional climate", "classroom climate", "class climate", "belonging", "safe classroom", "trust", "inclusive", "welcoming", "bullying"]),
}

STRATEGIES = {
    "peer-learning": ("Peer learning", "Learners teach or coach each other.", ["peer learning", "peer to peer", "peer tutoring", "buddy"]),
    "gamification": ("Gamification", "Game rules, points or challenges carry the learning.", ["gamification", "gamified", "game", "games"]),
    "arts-based": ("Arts-based learning", "Drawing, music, drama or movement carry the learning.", ["arts based", "art based", "drawing", "draw", "painting", "music", "arts", "art", "drama", "theatre", "theater"]),
    "role-play": ("Role-play", "Learners act out a situation and then discuss it.", ["role play", "role playing", "roleplay", "act out", "acting"]),
    "project-based": ("Project-based learning", "A longer piece of real work drives the learning.", ["project based", "project"]),
    "collaborative": ("Collaborative learning", "Small groups depend on each other to finish.", ["collaborative learning", "cooperative learning", "collaborative"]),
    "case-study": ("Case-study learning", "Learners analyse a short realistic story.", ["case study", "case studies", "case based"]),
    "problem-based": ("Problem-based learning", "Learners work out a solution to an open problem.", ["problem based", "problem solving"]),
    "cross-curricular": ("Cross-curricular learning", "SEL is taught inside another school subject.", ["cross curricular", "cross curriculum", "maths lesson", "math lesson", "science lesson", "language lesson", "history lesson"]),
    "experiential": ("Experiential learning", "Do something, then reflect on it.", ["experiential", "learning by doing", "hands on"]),
    "out-of-school": ("Out-of-school time", "Organised activity outside lesson hours.", ["out of school", "after school", "ost"]),
}

AGE_GROUPS = {"6-8": (6, 8), "9-12": (9, 12), "13-18": (13, 18)}

# "a builds on b" links: learn the first before the second.
SUPPORTS = [
    ("self-awareness", "emotional-regulation"), ("self-awareness", "emotional-expression"),
    ("self-awareness", "empathy"), ("self-awareness", "self-esteem"),
    ("emotional-expression", "assertiveness"), ("empathy", "relationships"),
    ("empathy", "teamwork"), ("emotional-regulation", "group-emotional-regulation"),
    ("teamwork", "group-emotional-climate"), ("relationships", "group-emotional-climate"),
    ("empathy", "group-emotional-awareness"), ("group-emotional-awareness", "group-emotional-regulation"),
    ("optimism", "self-motivation"), ("self-esteem", "assertiveness"),
    ("assertiveness", "influence"), ("flexibility", "teamwork"),
]
