# Rule-Based Chatbot — Day 17

**Chatty** — a small chatbot that understands what you mean by matching
your words against a set of intents (greeting, time, jokes, ...).

No machine-learning library, no API key, no download: pure Python
standard library. It shows the core idea behind every chatbot —
**intent matching** — with keywords and regex, plus a little memory
(it remembers your name).

## How to run

```bash
# Talk to it (type 'bye' to quit)
python chatbot.py

# Ask one question and exit
python chatbot.py --ask "tell me a joke"

# See a scripted demo conversation
python chatbot.py --demo
```

Example:

```
You: my name is Imran
Chatty: Nice to meet you, Imran! I'll remember that.

You: tell me a joke
Chatty: Why do programmers prefer dark mode? Because light attracts bugs!

You: what time is it
Chatty: The time is 07:55 AM.
```

## How it works

1. **Normalize** — lowercase, strip punctuation, collapse spaces.
2. **Score every intent** — keyword hit = 1 point, regex hit = 2 points.
   The best-scoring intent wins; nothing matching means the fallback reply.
3. **Pick a reply** — deterministically, so the same input always gets
   the same reply (seeded from the input text).
4. **Remember** — "my name is ..." / "call me ..." is stored in a small
   state dict, so "what is my name?" works later in the same chat.

Intents covered: greeting, goodbye, how are you, bot's name, help, time,
date, joke, thanks, creator, Python, weather (honest: no live weather,
no internet), plus name memory and a fallback.

## Run the tests

```bash
python -m unittest test_chatbot.py -v
```

Tests cover normalization, intent detection for every intent, scoring
and tie-breaks, name memory across messages, the fallback, the demo
conversation and the CLI (`--ask`, `--demo`, `--help`).
