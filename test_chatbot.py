#!/usr/bin/env python3
"""Tests for the Day 17 Rule-Based Chatbot."""

import subprocess
import sys
import unittest

from chatbot import (
    FALLBACK_RESPONSES,
    INTENTS,
    detect_intent,
    demo_conversation,
    normalize,
    respond,
    score_intent,
)

CHATBOT = "chatbot.py"


class TestNormalize(unittest.TestCase):
    def test_lowercases(self):
        self.assertEqual(normalize("HELLO There"), "hello there")

    def test_strips_punctuation(self):
        self.assertEqual(normalize("Hello, how are you?!"), "hello how are you")

    def test_collapses_whitespace(self):
        self.assertEqual(normalize("  tell   me   a joke  "), "tell me a joke")

    def test_empty_stays_empty(self):
        self.assertEqual(normalize("   !!!   "), "")


class TestDetectIntent(unittest.TestCase):
    def test_greeting(self):
        self.assertEqual(detect_intent("hello")[0], "greeting")
        self.assertEqual(detect_intent("good morning")[0], "greeting")

    def test_goodbye(self):
        self.assertEqual(detect_intent("goodbye, see you")[0], "goodbye")

    def test_how_are_you(self):
        self.assertEqual(detect_intent("how are you today?")[0], "how_are_you")

    def test_name_bot(self):
        self.assertEqual(detect_intent("what is your name?")[0], "name_bot")

    def test_help(self):
        self.assertEqual(detect_intent("help me please")[0], "help")
        self.assertEqual(detect_intent("what can you do")[0], "help")

    def test_time(self):
        self.assertEqual(detect_intent("what time is it?")[0], "time")

    def test_date(self):
        self.assertEqual(detect_intent("what is today's date?")[0], "date")

    def test_joke(self):
        self.assertEqual(detect_intent("tell me a joke")[0], "joke")

    def test_thanks(self):
        self.assertEqual(detect_intent("thank you so much")[0], "thanks")

    def test_creator(self):
        self.assertEqual(detect_intent("who made you?")[0], "creator")

    def test_python(self):
        self.assertEqual(detect_intent("I want to learn python")[0], "python")

    def test_weather(self):
        self.assertEqual(detect_intent("what is the weather like?")[0], "weather")

    def test_unknown_is_fallback(self):
        self.assertEqual(detect_intent("zxqv blorp wibble")[0], "fallback")
        self.assertEqual(detect_intent("zxqv blorp wibble")[1], 0)

    def test_case_and_punctuation_insensitive(self):
        self.assertEqual(detect_intent("TELL ME A JOKE!!!")[0], "joke")

    def test_best_score_wins(self):
        # "time" and "joke" both match, but the joke phrase scores higher.
        name, score = detect_intent("tell me a joke about time")
        self.assertEqual(name, "joke")
        self.assertGreater(score, 0)


class TestScoreIntent(unittest.TestCase):
    def test_keyword_scores_one(self):
        self.assertEqual(score_intent("hello", INTENTS["greeting"]), 3)

    def test_no_match_scores_zero(self):
        self.assertEqual(score_intent("banana", INTENTS["greeting"]), 0)

    def test_regex_scores_more_than_keyword(self):
        self.assertGreater(score_intent("hello", INTENTS["greeting"]),
                           score_intent("hello", INTENTS["thanks"]))


class TestRespond(unittest.TestCase):
    def test_reply_comes_from_intent_list(self):
        intent, reply = respond("tell me a joke")
        self.assertEqual(intent, "joke")
        self.assertIn(reply, INTENTS["joke"]["responses"])

    def test_same_input_same_reply(self):
        self.assertEqual(respond("tell me a joke"), respond("tell me a joke"))

    def test_fallback_for_gibberish(self):
        intent, reply = respond("zxqv blorp wibble")
        self.assertEqual(intent, "fallback")
        self.assertIn(reply, FALLBACK_RESPONSES)

    def test_empty_input_is_fallback(self):
        intent, _ = respond("   ")
        self.assertEqual(intent, "fallback")

    def test_time_reply_contains_time(self):
        intent, reply = respond("what time is it")
        self.assertEqual(intent, "time")
        self.assertIn(":", reply)  # e.g. "The time is 07:55 AM."

    def test_date_reply_contains_year(self):
        intent, reply = respond("what is today's date")
        self.assertEqual(intent, "date")
        self.assertIn("2026", reply)


class TestNameMemory(unittest.TestCase):
    def test_set_name(self):
        state = {}
        intent, reply = respond("my name is Imran", state)
        self.assertEqual(intent, "name_user_set")
        self.assertEqual(state["name"], "Imran")
        self.assertIn("Imran", reply)

    def test_call_me_sets_name(self):
        state = {}
        respond("call me Ali", state)
        self.assertEqual(state["name"], "Ali")

    def test_recall_name(self):
        state = {"name": "Imran"}
        intent, reply = respond("what is my name?", state)
        self.assertEqual(intent, "name_user_ask")
        self.assertIn("Imran", reply)

    def test_ask_before_telling(self):
        intent, reply = respond("do you remember my name?", {})
        self.assertEqual(intent, "name_user_ask")
        self.assertIn("haven't told me", reply)

    def test_name_survives_across_messages(self):
        state = {}
        respond("my name is Sara", state)
        intent, reply = respond("what is my name", state)
        self.assertIn("Sara", reply)


class TestDemo(unittest.TestCase):
    def test_demo_has_nine_turns(self):
        self.assertEqual(len(demo_conversation()), 9)

    def test_demo_ends_with_goodbye(self):
        self.assertEqual(demo_conversation()[-1][1], "goodbye")

    def test_demo_remembers_name(self):
        turns = demo_conversation()
        name_turn = [t for t in turns if t[0] == "what is my name"][0]
        self.assertIn("Imran", name_turn[2])


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, CHATBOT, *args],
                              capture_output=True, text=True, timeout=30)

    def test_ask_joke(self):
        result = self.run_cli("--ask", "tell me a joke")
        self.assertEqual(result.returncode, 0)
        self.assertIn(result.stdout.strip(), INTENTS["joke"]["responses"])

    def test_ask_unknown(self):
        result = self.run_cli("--ask", "zxqv blorp")
        self.assertEqual(result.returncode, 0)
        self.assertIn(result.stdout.strip(), FALLBACK_RESPONSES)

    def test_demo_exits_zero(self):
        result = self.run_cli("--demo")
        self.assertEqual(result.returncode, 0)
        self.assertIn("You: hello", result.stdout)
        self.assertIn("Chatty:", result.stdout)

    def test_help_exits_zero(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--ask", result.stdout)


if __name__ == "__main__":
    unittest.main()
