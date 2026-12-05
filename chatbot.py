#!/usr/bin/env python3
"""Rule-Based Chatbot — Day 17.

A small chatbot that understands what you mean by matching your words
against a set of intents (greeting, time, jokes, ...). No machine-learning
library, no API key, no download: pure Python standard library.

Run it and talk to it:

    python chatbot.py

Or ask one question and exit:

    python chatbot.py --ask "tell me a joke"

See a scripted demo conversation:

    python chatbot.py --demo
"""

import argparse
import datetime
import random
import re
import sys

# ---------------------------------------------------------------------------
# Intents: each one has keywords, optional regex patterns, and replies.
# A reply may use {name} — replaced with the user's name when known.
# ---------------------------------------------------------------------------

INTENTS = {
    "greeting": {
        "keywords": ["hello", "hi", "hey", "salam", "aoa", "assalam",
                     "good morning", "good afternoon", "good evening"],
        "patterns": [r"\bhi\b", r"\bhey\b", r"\bhello\b"],
        "responses": [
            "Hello! How can I help you today?",
            "Hi there! What would you like to talk about?",
            "Hey! Ask me the time, a joke, or type 'help' to see what I can do.",
        ],
    },
    "goodbye": {
        "keywords": ["bye", "goodbye", "see you", "good night", "exit",
                     "quit", "later"],
        "patterns": [r"\bbye\b", r"goodbye", r"see you"],
        "responses": [
            "Goodbye! Have a great day!",
            "See you later! Come back anytime.",
            "Bye! It was nice chatting with you.",
        ],
    },
    "how_are_you": {
        "keywords": ["how are you", "how is it going", "how do you feel",
                     "how are u", "hows it going"],
        "patterns": [r"how are you", r"how'?s it going"],
        "responses": [
            "I'm doing great, thanks for asking! How about you?",
            "Running smoothly — all my circuits are happy. How are you?",
            "I'm fine! Ready to help. What do you need?",
        ],
    },
    "name_bot": {
        "keywords": ["your name", "who are you", "what are you called",
                     "your good name"],
        "patterns": [r"your name", r"who are you"],
        "responses": [
            "I'm Chatty, a small rule-based chatbot. I match your words "
            "to intents — no AI model, just Python!",
            "My name is Chatty. I'm a Day 17 mini project: a chatbot "
            "built with plain ifs, keywords and regex.",
        ],
    },
    "help": {
        "keywords": ["help", "what can you do", "abilities", "commands",
                     "options", "what do you do"],
        "patterns": [r"\bhelp\b", r"what can you do"],
        "responses": [
            "I can greet you, tell the time and date, tell a joke, "
            "remember your name, and chat a little. Try: 'tell me a joke', "
            "'what time is it', or 'my name is Imran'. Type 'bye' to quit.",
        ],
    },
    "time": {
        "keywords": ["time", "clock", "what time"],
        "patterns": [r"what time", r"current time", r"time is it"],
        "responses": ["The time is {time}."],
    },
    "date": {
        "keywords": ["date", "today", "what day", "day is it"],
        "patterns": [r"what date", r"what day is it", r"today'?s date"],
        "responses": ["Today is {date}."],
    },
    "joke": {
        "keywords": ["joke", "make me laugh", "funny", "humour", "humor"],
        "patterns": [r"tell me a joke", r"\bjoke\b"],
        "responses": [
            "Why do programmers prefer dark mode? Because light attracts bugs!",
            "I told my computer I needed a break, and now it won't stop "
            "sending me KitKat ads.",
            "Why did the developer go broke? Because he used up all his cache!",
            "There are only 10 kinds of people: those who understand binary "
            "and those who don't.",
        ],
    },
    "thanks": {
        "keywords": ["thanks", "thank you", "shukriya", "thx"],
        "patterns": [r"thank you", r"\bthanks\b"],
        "responses": [
            "You're welcome!",
            "Anytime! Happy to help.",
            "My pleasure!",
        ],
    },
    "creator": {
        "keywords": ["who made you", "who created you", "who built you",
                     "your creator", "who programmed you"],
        "patterns": [r"who (made|created|built|programmed) you"],
        "responses": [
            "I was built by Imran as a Day 17 mini project — a rule-based "
            "chatbot in pure Python, no ML library involved.",
        ],
    },
    "python": {
        "keywords": ["python", "programming", "coding", "learn to code",
                     "learn python"],
        "patterns": [r"\bpython\b", r"learn (to )?code"],
        "responses": [
            "Python is a great first language: readable, and it has a huge "
            "standard library. This chatbot is written in pure Python — "
            "have a look at chatbot.py!",
            "Want to learn Python? Start small: variables, loops, then "
            "functions — exactly how the mini projects in this series work.",
        ],
    },
    "weather": {
        "keywords": ["weather", "rain", "temperature", "forecast"],
        "patterns": [r"\bweather\b", r"will it rain"],
        "responses": [
            "I can't check live weather — I have no internet access. "
            "Try a weather app or website for your city.",
        ],
    },
}

FALLBACK_RESPONSES = [
    "Sorry, I didn't understand that. Type 'help' to see what I can do.",
    "Hmm, I'm not sure what you mean. Try asking for a joke, the time, "
    "or type 'help'.",
    "I don't know how to answer that yet. I'm only a rule-based bot — "
    "try 'help' for ideas.",
]

NAME_SET_PATTERNS = [
    re.compile(r"my name is ([A-Za-z]+)", re.IGNORECASE),
    re.compile(r"call me ([A-Za-z]+)", re.IGNORECASE),
    re.compile(r"\bi am ([A-Za-z]+)\b", re.IGNORECASE),
    re.compile(r"\bi'm ([A-Za-z]+)\b", re.IGNORECASE),
]
NAME_ASK_PATTERNS = [
    re.compile(r"what('| i)s my name", re.IGNORECASE),
    re.compile(r"do you remember my name", re.IGNORECASE),
    re.compile(r"remember my name", re.IGNORECASE),
]


def normalize(text):
    """Lowercase, drop punctuation, collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def score_intent(text, intent):
    """Score how well *text* matches one intent.

    Keyword hit = 1 point, regex hit = 2 points. Longer keyword phrases
    count the same as short ones — the best-scoring intent wins.
    """
    normalized = normalize(text)
    score = 0
    for keyword in intent.get("keywords", []):
        if keyword in normalized:
            score += 1
    for pattern in intent.get("patterns", []):
        if re.search(pattern, normalized):
            score += 2
    return score


def detect_intent(text):
    """Return (intent_name, score) for the best-matching intent.

    Returns ("fallback", 0) when nothing matches.
    """
    best_name, best_score = "fallback", 0
    for name, intent in INTENTS.items():
        score = score_intent(text, intent)
        if score > best_score:
            best_name, best_score = name, score
    return best_name, best_score


def pick_response(intent_name, text, name=None):
    """Pick a deterministic reply for an intent (same input, same reply)."""
    responses = INTENTS[intent_name]["responses"]
    index = random.Random(normalize(text)).randrange(len(responses))
    reply = responses[index]
    now = datetime.datetime.now()
    reply = reply.replace("{time}", now.strftime("%I:%M %p"))
    reply = reply.replace("{date}", now.strftime("%A, %d %B %Y"))
    reply = reply.replace("{name}", name or "friend")
    return reply


def respond(text, state=None):
    """Answer one user message.

    *state* is a dict the caller keeps between messages; it holds the
    user's name once told. Returns (intent_name, reply).
    """
    if state is None:
        state = {}
    stripped = text.strip()
    if not stripped:
        return "fallback", FALLBACK_RESPONSES[0]

    for pattern in NAME_SET_PATTERNS:
        match = pattern.search(stripped)
        if match:
            name = match.group(1).capitalize()
            state["name"] = name
            return "name_user_set", f"Nice to meet you, {name}! I'll remember that."

    for pattern in NAME_ASK_PATTERNS:
        if pattern.search(stripped):
            if state.get("name"):
                return "name_user_ask", f"Your name is {state['name']}!"
            return "name_user_ask", (
                "You haven't told me your name yet. "
                "Say 'my name is ...' and I'll remember it."
            )

    intent, score = detect_intent(stripped)
    if intent == "fallback":
        index = random.Random(normalize(stripped)).randrange(len(FALLBACK_RESPONSES))
        return "fallback", FALLBACK_RESPONSES[index]
    return intent, pick_response(intent, stripped, state.get("name"))


def demo_conversation():
    """A scripted conversation, useful to see the bot in action."""
    lines = [
        "hello",
        "what can you do",
        "my name is Imran",
        "what is my name",
        "tell me a joke",
        "what time is it",
        "who made you",
        "thank you",
        "bye",
    ]
    state = {}
    transcript = []
    for line in lines:
        intent, reply = respond(line, state)
        transcript.append((line, intent, reply))
    return transcript


def chat():
    """Interactive chat loop (REPL)."""
    print("Chatty — a rule-based chatbot. Type 'help' for ideas, 'bye' to quit.")
    state = {}
    while True:
        try:
            user = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nChatty: Goodbye! Have a great day!")
            break
        intent, reply = respond(user, state)
        print(f"Chatty: {reply}")
        if intent == "goodbye":
            break


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Chatty — a rule-based chatbot (stdlib only)."
    )
    parser.add_argument("--ask", metavar="MESSAGE",
                        help="ask one question and exit")
    parser.add_argument("--demo", action="store_true",
                        help="print a scripted demo conversation")
    args = parser.parse_args(argv)

    if args.ask is not None:
        _, reply = respond(args.ask, {})
        print(reply)
        return 0

    if args.demo:
        for user, intent, reply in demo_conversation():
            print(f"You: {user}")
            print(f"Chatty: {reply}")
        return 0

    chat()
    return 0


if __name__ == "__main__":
    sys.exit(main())
