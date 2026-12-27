"""python -m tiny_voca_kk "Сәлеметсіз бе!" --voice raya --output hello.wav"""

import argparse
import sys
from pathlib import Path

from . import VOICES, KazakhVoice

parser = argparse.ArgumentParser(prog="python -m tiny_voca_kk", description="Speak Kazakh text into a WAV file.")
parser.add_argument("text", nargs="?", help="the text; without it the text is read from standard input")
parser.add_argument("--voice", choices=VOICES, default="raya", help="raya (woman) or iseke (man)")
parser.add_argument("--model", choices=("hd", "standard"), default="hd")
parser.add_argument("--models", type=Path, default=Path(__file__).resolve().parent.parent / "models", help="the folder with the models")
parser.add_argument("--speed", type=float, default=1.0, help="0.25 to 4")
parser.add_argument("--pitch", type=float, default=0.0, help="semitones up or down")
parser.add_argument("--liveliness", type=float, default=1.0, help="0 (flat) to 3")
parser.add_argument("--output", type=Path, default=Path("kazakh.wav"))
args = parser.parse_args()
text = args.text if args.text is not None else sys.stdin.read()
try:
    seconds = KazakhVoice(args.models / args.model).save(
        text, args.output, voice=args.voice, speed=args.speed, pitch=args.pitch, liveliness=args.liveliness)
except ValueError as error:
    sys.exit(str(error))
print(f"{args.output}: {seconds:.1f} seconds")
