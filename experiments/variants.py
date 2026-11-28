"""Task variants for RoboEval.

Every variant only changes the *natural-language task description* given to the model
(the docstring-style comment before `def task_program():`). The simulator states and the
temporal-logic tests are untouched, so success rates are directly comparable to baseline.

Expected to make models fail MORE:
  * typos       - realistic keyboard noise in ~25% of the (non-name) words
  * distractor  - irrelevant chit-chat before/after the request, incl. locations that
                  exist in the world but are NOT part of the task

Expected to make models fail LESS:
  * hints       - one fixed, task-independent paragraph of "robot programming rules"
                  appended to every task (derived from the baseline failure analysis)
  * steps       - the original request followed by an explicit numbered plan that
                  disambiguates it (what a careful human would write)
"""
import random
import re


def identity(prompt, task, idx):
    return prompt


# --------------------------------------------------------------------------- typos
KEYBOARD_NEIGHBORS = {
    "a": "qwsz", "b": "vghn", "c": "xdfv", "d": "serfcx", "e": "wsdr", "f": "drtgvc",
    "g": "ftyhbv", "h": "gyujnb", "i": "ujko", "j": "huikmn", "k": "jiolm", "l": "kop",
    "m": "njk", "n": "bhjm", "o": "iklp", "p": "ol", "q": "wa", "r": "edft", "s": "awedxz",
    "t": "rfgy", "u": "yhji", "v": "cfgb", "w": "qase", "x": "zsdc", "y": "tghu", "z": "asx",
}


def _typo(word, rng):
    """Apply one random edit to a word (swap / drop / double / neighbor-key substitution)."""
    i = rng.randrange(1, len(word) - 1)  # keep first and last letter (still human-readable)
    op = rng.choice(["swap", "drop", "double", "sub"])
    if op == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    if op == "drop":
        return word[:i] + word[i + 1:]
    if op == "double":
        return word[:i] + word[i] + word[i:]
    c = word[i].lower()
    return word[:i] + rng.choice(KEYBOARD_NEIGHBORS.get(c, c)) + word[i + 1:]


def typos(prompt, task, idx, rate=0.25):
    rng = random.Random(f"typos-{task}-{idx}")
    out = []
    for tok in re.split(r"(\W+)", prompt):
        # Proper names (capitalised words, e.g. "Zarko", "Sally") and numbers are kept intact:
        # a typo there changes the *meaning* (which room exists), not just the surface form.
        if (len(tok) >= 4 and tok.isalpha() and not tok[0].isupper() and rng.random() < rate):
            tok = _typo(tok, rng)
        out.append(tok)
    noisy = "".join(out)
    return noisy[0].lower() + noisy[1:]  # casual typing: no leading capital


# ---------------------------------------------------------------------- distractor
# Each task gets chatter that mentions places that DO exist in that task's world but are
# irrelevant (the tests forbid visiting them), plus generic small talk.
TASK_IRRELEVANT_PLACE = {
    "CountSavory": "the lobby", "ElevatorTour": "the lobby", "FindBackpack": "Tom's office",
    "GetDrink": "the office", "GrilledCheese": "the lobby", "HalloweenList": "the kitchen",
    "HalloweenShopping": "the robotics lab", "LunchBreak": "Charlie's office",
    "LunchTime": "Andrew's office", "MailDelivery": "the conference room",
    "MovieMessenger": "the cafeteria downstairs", "SayGoodDay": "the conference room",
    "SetTemperature": "Joydeep's office", "StaplerDelivery": "the lobby",
    "StaplerSupply": "the meeting room", "WeatherPoll": "the main conference room",
}
DISTRACTOR_TEMPLATES = [
    ("Hey robot, hope your battery is charged today. ",
     " Also, {place} was repainted last week and it looks great, but you don't need to go there."),
    ("Good morning! I just got back from {place} and it was really crowded. Anyway, here is your task: ",
     " Thanks, and sorry for the long message."),
    ("Quick one before my meeting (the projector in {place} is broken again, ugh). ",
     " No need to worry about the projector."),
    ("Okay so, the coffee in {place} is terrible today, but that's not your problem. ",
     " By the way, it's someone's birthday on Friday."),
    ("Hi! Fun fact: {place} used to be a storage closet. Anyway. ",
     " That's all, have a nice day!"),
]


def distractor(prompt, task, idx):
    pre, post = DISTRACTOR_TEMPLATES[idx % len(DISTRACTOR_TEMPLATES)]
    place = TASK_IRRELEVANT_PLACE.get(task, "the lobby")
    return pre.format(place=place) + prompt + post.format(place=place)


# --------------------------------------------------------------------------- hints
# One fixed paragraph, identical for every task. Each rule targets a failure mode observed
# in the baseline runs (see docs/REPORT.md, "Failure taxonomy").
HINTS = (
    " (Robot programming rules: "
    "1) \"Come back\", \"tell me\" or \"report\" means: save start_loc = get_current_location() at the very beginning, "
    "and at the end go_to(start_loc) and say() the result. Never go_to a made-up place like \"my office\". "
    "2) Only go_to rooms named in the task or returned by get_all_rooms(); to visit every room of some kind, loop over "
    "get_all_rooms() and keep rooms whose name contains that kind (e.g. \"office\"). "
    "3) Only use the listed functions plus plain Python (no new functions such as set_temperature); "
    "to tell someone something, use say(). "
    "4) Something to be told to a person must be said in that person's room, right after they answer. "
    "5) If the task says \"if someone is there\", check is_in_room(\"person\") before ask(). "
    "6) Keep each step in the order the task gives it; hold an object until the task says to place it, "
    "and do not place it inside a loop.)"
)


def hints(prompt, task, idx):
    return prompt + HINTS


# --------------------------------------------------------------------------- steps
# Written once per task from the task description (NOT from the tests' hidden details);
# appended after each of the 5 paraphrases.
STEPS = {
    "CountSavory": [
        "Remember your current location as the start location.",
        "Visit every room whose name contains \"office\".",
        "In each office, check if a person is there. If so, ask them to choose one of: cupcake, ham sandwich, donut, beef jerky.",
        "Count how many people chose a savory option (ham sandwich or beef jerky).",
        "Go back to the start location and say the count.",
    ],
    "ElevatorTour": [
        "Go to the elevator.",
        "Wait there: repeatedly check if a person is in the room.",
        "When a person is there, ask them if they are here for the tour (Yes/No).",
        "If they say No, stay at the elevator and keep waiting for the next person.",
        "If they say Yes, say welcome to the university, say please follow me, then go to the main conference room.",
        "At the conference room, say that you have arrived at the conference room and say enjoy your visit here. Then stop.",
    ],
    "FindBackpack": [
        "Remember your current location as the start location.",
        "Visit every room whose name contains \"conference room\", one at a time.",
        "In each one, check if the backpack is there. If it is, pick it up and stop searching.",
        "If you picked up the backpack, go back to the start location and place it there.",
    ],
    "GetDrink": [
        "Go to the lobby.",
        "Ask the visitor which drink they would like, with options: bottle of water, iced tea, lemonade.",
        "Go to the kitchen and pick up the drink they chose.",
        "Go back to the lobby and place the drink there.",
    ],
    "GrilledCheese": [
        "Make a list of grilled cheese ingredients: bread, cheese, butter.",
        "Remember your current location as the start location.",
        "Go to Zarko's office. For each ingredient, ask Zarko if he has it (Yes/No) and remember the ones he does not have.",
        "Go back to the start location and say which ingredients he does not have.",
    ],
    "HalloweenList": [
        "Remember your current location as the start location.",
        "Visit every room whose name contains \"office\".",
        "In each office, check if a person is there. If so, ask them to choose one of: chocolate, caramel, gummy, and count each choice.",
        "Go back to the start location and say how many chocolates, caramels and gummies we need to buy.",
    ],
    "HalloweenShopping": [
        "Remember your current location as the start location.",
        "Visit every room whose name contains \"office\".",
        "In each office, check if a person is there. If so, ask three separate questions: how many chocolates, how many caramels, and how many gummies they would like, each with options \"0\", \"1\", \"2\", \"3\", \"4\".",
        "Add up the totals for each treat across all people.",
        "Go back to the start location and say the total number of chocolates, caramels and gummies to buy.",
    ],
    "LunchBreak": [
        "Remember your current location as the start location.",
        "Go to Alice's office and ask Alice if she is up for lunch (Yes/No). If yes, say that we will meet in the lobby in 5 minutes.",
        "Go to Bob's office and ask Bob if he is up for lunch (Yes/No). If yes, say that we will meet in the lobby in 5 minutes.",
        "Go back to the start location and say who is joining for lunch (by name), or that nobody is joining.",
    ],
    "LunchTime": [
        "Remember your current location as the start location.",
        "Go to Jill's office and ask her if she would like to go for lunch tomorrow (Yes/No).",
        "Only if she says Yes, ask her at what time, with options like \"11:30 AM\", \"12:00 PM\", \"12:30 PM\", \"1:00 PM\".",
        "Go back to the start location and say what she said.",
    ],
    "MailDelivery": [
        "Go to the mail room and pick up the mail bin.",
        "Visit every room whose name contains \"office\". In each, ask if they have any mail to deliver (Yes/No). If yes, ask them to put it in the mail bin and remember that office.",
        "After visiting all offices, go back to the mail room.",
        "Place the mail bin in the mail room and say which offices the mail is from.",
    ],
    "MovieMessenger": [
        "Go to Sally's office and ask Sally if she wants to go to the cinema with Mark (Yes/No).",
        "Go to Mark's office and tell Mark Sally's answer.",
        "If Sally said Yes, ask Mark whether he wants to leave at 4PM, 5PM, or 6PM.",
        "If Sally said Yes, go back to Sally's office and tell her the time Mark is leaving.",
    ],
    "SayGoodDay": [
        "Visit every room whose name contains \"lab\".",
        "In each lab, check if a person is there. If so, say Good Day!",
    ],
    "SetTemperature": [
        "Remember your current location as the start location.",
        "Go to Arjun's office and ask Arjun if he would like it to be warmer or colder (options: Warmer, Colder).",
        "Go back to the start location.",
        "The thermostat is at 72 degrees: if he said warmer, say to set it to a higher temperature such as 74 degrees; if colder, say to set it to a lower temperature such as 70 degrees.",
    ],
    "StaplerDelivery": [
        "Find the supply room and all rooms whose name contains \"printer room\".",
        "Go to each printer room and check if there is a stapler.",
        "For each printer room without a stapler: go to the supply room, pick up a stapler, go back to that printer room and place the stapler.",
    ],
    "StaplerSupply": [
        "Remember your current location as the start location.",
        "Visit every room whose name contains \"printer room\" and check if there is a stapler; remember the ones without one.",
        "Go back to the start location and say which printer rooms do not have a stapler (or that they all have one).",
    ],
    "WeatherPoll": [
        "Remember your current location as the start location.",
        "Go to the main entrance.",
        "Repeat until you have 10 responses: check if a person is there; if so, ask them if they feel it is hot out (Yes/No) and record the answer.",
        "Go back to the start location and say what percent of the 10 people said it is hot out (e.g. \"70%\").",
    ],
}


def steps(prompt, task, idx):
    plan = " ".join(f"({i + 1}) {s}" for i, s in enumerate(STEPS[task]))
    return prompt + " Steps: " + plan


VARIANTS = {
    "baseline": {"transform": identity, "direction": "-",
                 "description": "Original RoboEval task descriptions."},
    "typos": {"transform": typos, "direction": "harder",
              "description": "~25% of non-name words get one keyboard typo; first letter lower-cased."},
    "distractor": {"transform": distractor, "direction": "harder",
                   "description": "Irrelevant chit-chat around the request, mentioning a real but irrelevant room."},
    "hints": {"transform": hints, "direction": "easier",
              "description": "One fixed paragraph of generic robot-programming rules appended to every task."},
    "steps": {"transform": steps, "direction": "easier",
              "description": "Explicit numbered plan appended after the request."},
}
