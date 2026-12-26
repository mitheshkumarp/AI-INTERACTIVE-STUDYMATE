import random

PUZZLES = [
    {"q": "I have keys but no locks, and space but no room. You can enter, but you can never go outside. What am I?",
     "a": "A keyboard."},
    {"q": "What can you catch on a computer, but never throw?",
     "a": "A virus."},
    {"q": "What comes next: 1, 2, 4, 8, 16, ...?",
     "a": "32. Each number doubles, like the powers of two in binary."},
    {"q": "What is the binary number 1010 in decimal?",
     "a": "10 (8 + 0 + 2 + 0)."},
    {"q": "One server handles 1 request every 2 seconds. How many requests can 3 identical servers handle in 10 seconds?",
     "a": "15. Each server does 5 requests, so 3 x 5 = 15."},
    {"q": "Which FSMO role makes sure every object in the domain gets a unique SID?",
     "a": "The RID Master."},
    {"q": "In Group Policy processing order (LSDOU), which level is applied last?",
     "a": "OU. Later levels override earlier ones."},
    {"q": "What word becomes shorter when you add two letters to it?",
     "a": "Short. Add 'er' and you get 'shorter'."},
    {"q": "Sending email uses SMTP. Which two protocols can be used to receive it?",
     "a": "POP3 and IMAP."},
    {"q": "I'm full of holes, but I still hold water. What am I?",
     "a": "A sponge."},
    {"q": "A pipeline step fails. What should happen to the later steps?",
     "a": "The pipeline stops and feedback goes back to the developer."},
    {"q": "A hard quota and a soft quota both warn you. Which one also blocks you?",
     "a": "The hard quota."},
]


def pick_puzzles(seed, count=3):
    # Same seed gives the same puzzles, so the card stays stable between reruns
    rng = random.Random(seed)
    return rng.sample(PUZZLES, count)
