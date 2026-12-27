"""python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tiny_voca_kk import VOICES, KazakhVoice, NothingToPronounce, phonemize, transcribe  # noqa: E402
from tiny_voca_kk.text import number_words, normalize  # noqa: E402
from tiny_voca_kk.tokens import split_sentences  # noqa: E402

TEXT = "Сәлеметсіз бе! Бұл қазақ тіліндегі сөйлеу синтезаторы."


class Text(unittest.TestCase):
    def test_vowel_harmony(self):
        self.assertEqual(transcribe("күн"), "kʲˈunʲ")
        self.assertEqual(transcribe("бұл"), "bˈul")
        self.assertEqual(transcribe("әке, қазақ"), "ɐkʲˈe , kazˈak")

    def test_numbers(self):
        self.assertEqual(number_words(2026), "екі мың жиырма алты")
        self.assertEqual(number_words(0), "нөл")
        self.assertEqual(normalize("120 000 теңге, 15%"), "бір жүз жиырма мың теңге, он бес пайыз")
        self.assertEqual(normalize("007"), "нөл нөл жеті")

    def test_sentences_start_with_any_kazakh_capital(self):
        for capital in "ӘҒҚҢӨҰҮҺІАБ":
            self.assertEqual(len(split_sentences(f"Бірінші сөйлем. {capital}лем келді.")), 2, capital)

    def test_nothing_to_say(self):
        with self.assertRaises(NothingToPronounce):
            phonemize("...")


class Speech(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {name: KazakhVoice(ROOT / "models" / name) for name in ("standard", "hd")}

    def test_both_models_and_voices_speak(self):
        for name, model in self.models.items():
            for voice in VOICES:
                with self.subTest(model=name, voice=voice):
                    audio = model.speak(TEXT, voice=voice)
                    self.assertTrue(np.isfinite(audio).all())
                    self.assertTrue(2 < len(audio) / model.sample_rate < 8)
                    self.assertTrue(0.02 < float(np.sqrt((audio**2).mean())) < 0.4)
                    self.assertLessEqual(float(np.abs(audio).max()), 0.951)

    def test_speed(self):
        model = self.models["standard"]
        self.assertGreater(len(model.speak(TEXT)), 1.6 * len(model.speak(TEXT, speed=2.0)))

    def test_letters_and_long_text(self):
        for model in self.models.values():
            for letter in "қәң":
                self.assertGreater(len(model.speak(letter)), 0.15 * model.sample_rate)
            self.assertGreater(len(model.speak("бір екі үш төрт бес " * 60)), 60 * model.sample_rate)

    def test_wrong_settings(self):
        model = self.models["standard"]
        for wrong in ({"voice": "nobody"}, {"speed": 9}, {"liveliness": -1}):
            with self.assertRaises(ValueError):
                model.speak(TEXT, **wrong)


if __name__ == "__main__":
    unittest.main()
