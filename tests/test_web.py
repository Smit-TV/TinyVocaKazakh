"""The browser page must read text exactly as the Python package does. Needs Node.js; skipped without it."""

import json
import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tiny_voca_kk import NothingToPronounce, phonemize  # noqa: E402
from tiny_voca_kk.text import LETTER_NAMES, finish  # noqa: E402
from tiny_voca_kk.tokens import split_clause, split_sentences  # noqa: E402

SCRIPT = """
require(process.argv[1]);
const K = KazakhText;
const one = (s) => { const p = K.phonemize(K.finish(s)); return p && [p.ids, p.stress]; };
const texts = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(texts.map((t) => K.splitSentences(K.letterName(t)).map((s) => [s, one(s), K.splitClause(s)]))));
"""
TEXTS = [
    "Сәлеметсіз бе! Бұл қазақ тіліндегі сөйлеу синтезаторы.", "2026 жылы бағалар 15% өсті, ал жалақы 120 000 теңгеге жетті.",
    "007, 12:30, 3,5; +77012345678 және 1000000000000000 — 999 999 999 999 999.", "«Қайда?» — деді ол... Кейін үнсіз қалды!",
    "А. Құнанбаев 1845 ж. туған. Ол т.б. көп жазды. И т. д. Соңы.", "ата-ана (әке, шеше) Windows 11 iPhone_x", "...", "", "қ", "Ң.", "ь)",
    "Президент кино ми би бип ею мәдениет сию қию ұя объект съезд", 'Не?! "Иә" ... иә…? 😀 ²', "%5 5 % --- а--б",
]


def expected(text):
    out = []
    for sentence in split_sentences(LETTER_NAMES.get(text.strip().rstrip(".)").lower(), text)):
        try:
            phones = phonemize(finish(sentence))
            coded = [list(phones.ids), list(phones.stress)]
        except NothingToPronounce:
            coded = None
        out.append([sentence, coded, split_clause(sentence)])
    return out


def same_as_python(texts):
    run = subprocess.run(["node", "-e", SCRIPT, str(ROOT / "web/public/text.js")], input=json.dumps(texts),
                         capture_output=True, text=True, check=True)
    return [(text, want, got) for text, got in zip(texts, json.loads(run.stdout), strict=True) if (want := expected(text)) != got]


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
class Web(unittest.TestCase):
    def test_chosen_texts(self):
        self.assertEqual(same_as_python(TEXTS), [])

    def test_random_texts(self):
        pick = random.Random(1)
        letters = "аәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя" * 2 + "АӘҒҚТДСГabcxyzW0123456789" + " " * 25 + ".,!?…:;—-–\"'()«»“”%+_\u00a0" * 2
        texts = ["".join(pick.choices(letters, k=pick.randint(1, 120))) for _ in range(5000)]
        self.assertEqual(same_as_python(texts)[:3], [])


if __name__ == "__main__":
    unittest.main()
