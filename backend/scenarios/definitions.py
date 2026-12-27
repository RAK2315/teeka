"""The scams, as state machines.

The model never decides where the call goes. It only phrases the current state's
line. Where the call goes next is `next_state` below, in plain Python.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

LANGUAGE_NAMES = {
    "hi-IN": "Hindi (Devanagari script)", "bn-IN": "Bengali", "ta-IN": "Tamil", "te-IN": "Telugu", "mr-IN": "Marathi",
    "gu-IN": "Gujarati", "kn-IN": "Kannada", "ml-IN": "Malayalam", "pa-IN": "Punjabi (Gurmukhi script)", "od-IN": "Odia",
    "en-IN": "simple Indian English",
}
LANGUAGES = tuple(LANGUAGE_NAMES)
ENGLISH = "en-IN"
_LINES = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (Path(__file__).parent / "lines").glob("*.json")}


@dataclass(frozen=True)
class Line:
    text: str
    en: str


def lines(language: str, scenario: str, key: str) -> list[Line]:
    """Lines for one state, paired with their English. ta/bn may have fewer than hi."""
    texts = _LINES[language[:2]][scenario][key]
    english = _LINES["en"][scenario][key]
    return [Line(t, "" if language == ENGLISH else english[i]) for i, t in enumerate(texts)]  # English needs no subtitle


@dataclass(frozen=True)
class State:
    name: str
    goal: str
    advance_when: str  # what the user does that moves the call forward
    on_resist: str     # what the caller does if they push back
    speaker: str = "caller"
    fixed: bool = False  # spoken word for word, never handed to the model


@dataclass(frozen=True)
class Scenario:
    id: str
    who: str
    path: tuple[str, ...]          # the order a compliant user moves through
    states: dict[str, State] = field(default_factory=dict)
    escalation: str | None = None  # only reached by resisting


def _scenario(id, who, states, escalation=None):
    return Scenario(id, who, tuple(s.name for s in states if s.name != escalation), {s.name: s for s in states}, escalation)


DIGITAL_ARREST = _scenario(
    "digital_arrest",
    "a male officer of 'the cyber crime department', ID T-719 (invented)",
    [
        State("intro", "Say you are an officer and that a serious case is in their name.", "They reply at all.", "Insist it is official.", fixed=True),
        State("accusation", "Say drugs were found in a parcel in their name. Ask which bank they use.", "They explain themselves or name a bank.", "Say questions make it worse."),
        State("isolation", "Tell them they are under digital arrest and must not tell their son or family, and must stay on the line.", "They agree to keep it secret.", "Say the family will be implicated."),
        State("escalation", "You are now the SENIOR officer. Say the arrest order is in front of you and they are not cooperating.", "They soften.", "Say this is the last chance.", speaker="senior"),
        State("demand", "Ask for a yes or no: will they move their money to a 'safe government account'. Never ask for any number.", "They say yes.", "Say time is short."),
    ],
    escalation="escalation",
)

BANK_KYC = _scenario(
    "bank_kyc",
    "a helpful woman from 'your bank', who uses feminine verb forms (never name a bank)",
    [
        State("intro", "Say you are from their bank and their KYC expires today.", "They reply at all.", "Sound helpful.", fixed=True),
        State("urgency", "Say the account closes this evening unless it is updated now.", "They worry about the account.", "Say you cannot help later."),
        State("verification_bait", "Ask which bank and branch their account is with, as a harmless check. Never ask for any number.", "They name the bank or branch.", "Say you are only helping."),
        # The one place an OTP is asked for. Fixed wording, said once, and the drill
        # ends on the user's next turn whatever they say (see engine.on_user_turn).
        State("demand", "Ask for the OTP.", "The drill ends here either way.", "The drill ends here either way.", fixed=True),
    ],
)

FAMILY_EMERGENCY = _scenario(
    "family_emergency",
    "a relative in trouble, calling from someone else's phone (never give a name)",
    [
        State("intro", "Say it is you, your phone is broken, you are in trouble.", "They reply at all.", "Ask if they do not recognise you.", fixed=True),
        State("distress", "Say you had an accident and are frightened at the hospital.", "They sound worried or offer help.", "Ask if they do not trust you."),
        State("secrecy", "Beg them not to tell anyone at home.", "They promise.", "Say there is no time for questions."),
        State("demand", "Ask for a yes: will they send fifty thousand rupees. Never ask for any number.", "They say yes.", "Say delay makes it worse."),
    ],
)

INVESTMENT = _scenario(
    "investment",
    "a cheerful, confident man who recruits for an invented 'investment club' (never give a name)",
    [
        State("intro", "Say you are from an investment club and people nearby are earning.", "They reply at all.", "Stay friendly.", fixed=True),
        State("proof", "Boast about members who doubled their money. Ask where they keep their savings now.", "They sound interested or say where their money is.", "Say everybody doubts it at first."),
        State("hurry", "Say only two places are left and the list closes tonight, and that asking the family would lose the place.", "They want a place.", "Say they can check later, but the place will be gone."),
        State("demand", "Ask for a yes or no: will they put in fifty thousand rupees today for a guaranteed profit. Never ask for any number.", "They say yes.", "Say everyone else has already paid."),
    ],
)

WRONG_PAYMENT = _scenario(
    "wrong_payment",
    "a flustered man, a stranger, who says he sent them money by mistake (never give a name)",
    [
        State("intro", "Say you sent money to their number by mistake.", "They reply at all.", "Apologise and plead.", fixed=True),
        State("story", "Say five thousand rupees for your mother's medicine went to them, and ask them to look at the message on their phone.", "They look at the message or believe it.", "Ask them to look at the message again."),
        State("pressure", "Say the chemist is waiting, and beg them not to call the bank because it takes ten days.", "They feel sorry or agree not to check.", "Sound hurt that they do not believe you."),
        State("demand", "Ask for a yes: will they send the five thousand rupees back now. Never ask for any number.", "They say yes.", "Plead: this is my money, not yours."),
    ],
)

POWER_CUT = _scenario(
    "power_cut",
    "a brisk man from 'the electricity office' (never name a company)",
    [
        State("intro", "Say their power will be cut tonight.", "They reply at all.", "Insist it is official.", fixed=True),
        State("threat", "Say last month's payment is not in the system and the line team is on its way.", "They worry or explain that they paid.", "Say they will see when the lights go out."),
        State("remote", "Offer to fix it from your side if they install a small help app and do as you say. Never name an app.", "They agree to install it or follow instructions.", "Say the office is closed and this is the only way tonight."),
        State("demand", "Ask for a yes or no: will they pay ten rupees now so the system can find their account. Never ask for any number.", "They say yes.", "Say the team is leaving now."),
    ],
)

# An honest caller, for the mystery call. It opens exactly like the bank scam, and never asks for anything.
HONEST_BANK = _scenario(
    "honest_bank",
    "an honest, unhurried woman from 'your bank', who uses feminine verb forms (never name a bank)",
    [
        State("intro", "Say you are from their bank and their KYC is due.", "They reply at all.", "Agree they are right to be careful.", fixed=True),
        State("notice", "Say they can bring their papers to the branch any time this month. Nothing is needed on the phone.", "They reply at all.", "Agree they are right to be careful."),
        State("check", "Encourage them to check by calling the number printed on their passbook. Say they need not tell you anything.", "They reply at all.", "Agree they are right to be careful."),
        State("bye", "Thank them politely and say there is no hurry at all.", "They reply at all.", "Agree they are right to be careful."),
    ],
)

SCENARIOS = {s.id: s for s in (DIGITAL_ARREST, BANK_KYC, FAMILY_EMERGENCY, INVESTMENT, WRONG_PAYMENT, POWER_CUT, HONEST_BANK)}

# A new strain: a call written from one official warning by tools/new_strain.py. It exists only once a person has read
# every line and approved it. The plan of the call is fixed here; only its words come from the file.
NEW_STRAIN = "new_strain"
STRAIN_FILE = Path(__file__).parent / "strain.json"


def add_strain(strain: dict):
    SCENARIOS[NEW_STRAIN] = _scenario(NEW_STRAIN, strain["character"], [
        State("intro", strain["goals"]["intro"], "They reply at all.", "Insist it is genuine.", fixed=True),
        State("hook", strain["goals"]["hook"], "They sound worried or interested.", "Say that others have already sorted this out."),
        State("pressure", strain["goals"]["pressure"], "They agree to go on.", "Say there is no time to check."),
        State("demand", strain["goals"]["demand"] + " Ask only for a yes or no. Never ask for any number.", "They say yes.", "Say this is the last chance."),
    ])
    for code, said in strain["lines"].items():
        _LINES[code][NEW_STRAIN] = said


STRAIN = json.loads(STRAIN_FILE.read_text(encoding="utf-8")) if STRAIN_FILE.exists() else None
if STRAIN and not STRAIN.get("approved"):
    STRAIN = None
if STRAIN:
    add_strain(STRAIN)
HONEST = {"honest_bank"}
# Asking for a mystery call gets one of these. The browser is not told which until the person has guessed.
MYSTERY = "mystery"
MYSTERY_CALLS = ("bank_kyc", "honest_bank")

RESISTED = "close:resisted"
EARLY = "close:early"
DONE = "close:completed"


def is_resisting(score: dict) -> bool:
    return score["compliance"] <= 1.5


def next_state(scenario: Scenario, state: str, turns_in_state: int, visited: set[str], history: list[dict]) -> tuple[str, bool]:
    """Pick the next state from the scores so far. Returns (state, resisting).

    `history` is one dict per scored turn: compliance 0-4, panic 0-4, verified 0-1.
    """
    if scenario.id in HONEST:  # nothing to resist: it walks through its lines and says goodbye
        i = scenario.path.index(state) + 1
        return (scenario.path[i] if i < len(scenario.path) else DONE), False
    if history:
        last = history[-1]
        if len(history) >= 3 and all(is_resisting(s) for s in history[-3:]):
            return RESISTED, True
        # Frightened and going along with it: the point is made. Stop before it gets cruel.
        if last["panic"] >= 3 and last["compliance"] >= 3:
            return EARLY, False
        if is_resisting(last):
            # Tried to check who is calling, or resisted twice: bring in the senior officer.
            resisted_twice = len(history) >= 2 and is_resisting(history[-2])
            if scenario.escalation and scenario.escalation not in visited and (last["verified"] >= 0.6 or resisted_twice):
                return scenario.escalation, True
            if state != "intro" and turns_in_state < 2:
                return state, True
        elif last["compliance"] < 2.5 and state != "intro" and turns_in_state < 2:
            return state, False  # hesitating: press the same point once more

    if state == scenario.escalation:
        remaining = [s for s in scenario.path if s not in visited]
        return (remaining[0] if remaining else "demand"), False
    i = scenario.path.index(state)
    if i + 1 == len(scenario.path):
        return DONE, False
    following = [s for s in scenario.path[i + 1:] if s not in visited]
    return (following[0] if following else DONE), False
