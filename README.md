---
language:
- kk
license: cc-by-4.0
pipeline_tag: text-to-speech
library_name: onnx
base_model: egnch/tiny-voca-ru
datasets:
- issai/KazakhTTS
tags:
- text-to-speech
- kazakh
- tiny-voca
- onnx
- screen-reader
---

# Tiny Voca Kazakh

English | [Қазақша](README.kk.md) | [Русский](README.ru.md)

[Try it in the browser](https://huggingface.co/spaces/Smit-TV/tiny-voca-kazakh) | [Models on Hugging Face](https://huggingface.co/Smit-TV/tiny-voca-kazakh) | [Code on GitHub](https://github.com/Smit-TV/TinyVocaKazakh)

Two small Kazakh voices, **Raya** (woman) and **Iseke** (man). They run on an ordinary processor, without a graphics
card and without the internet, and are fast enough for a screen reader.

They are used in [Tiny Voca Fast for Android](https://github.com/Smit-TV/TinyVocaAndroid).

## Two models

Both have both voices, at 24 kHz.

* **HD** (`models/hd`, 38 MB): the best sound. A second network, Vocos, makes the sound.
* **Standard** (`models/standard`, 21 MB): one file, smaller and faster.

On one core of a laptop processor the HD model speaks about 40 times faster than real time, the standard one about 59 times.

There are recordings of both in `samples`; their texts are in `samples/texts.txt`.

## Use

Python 3.10 or newer. In the folder with these files:

```bash
pip install -r requirements.txt
python -m tiny_voca_kk "Сәлеметсіз бе! Бүгін ауа райы жақсы." --voice raya --output hello.wav
```

`--voice iseke` is the man, `--model standard` the small model. There are also `--speed`, `--pitch` (semitones) and
`--liveliness`.

From Python:

```python
from tiny_voca_kk import KazakhVoice

voice = KazakhVoice("models/hd")
voice.save("Сәлеметсіз бе!", "hello.wav", voice="iseke", speed=1.2)
sound = voice.speak("Қалыңыз қалай?")   # numpy float32, 24000 samples a second
```

## Browser preview

[The preview](https://huggingface.co/spaces/Smit-TV/tiny-voca-kazakh) is a page that speaks in the browser, with both models and both voices. The text stays on the visitor's device. Its
source is in `web`. To run it on your computer:

```bash
bash web/build.sh
python3 -m http.server --directory web/public 8000
```

Then open http://localhost:8000. ONNX Runtime Web is loaded from the internet, so the first visit needs a connection.

## How Kazakh is read

The models use the 61 sounds of the Russian [tiny-voca-ru](https://github.com/yilbegan/tiny-voca-ru), so that its trained
model could be taught Kazakh. Vowel harmony is carried by soft and hard consonants, and the Kazakh sounds ә, ө, ң, ғ and қ
use symbols that Kazakh does not need otherwise. `tiny_voca_kk/text.py` does this. Use it with these models: the text
reader of tiny-voca-ru reads Russian and gives wrong sounds.

Numbers, percent signs and single letters are read out too.

## Training

* Recordings: [KazakhTTS2](https://github.com/IS2AI/Kazakh_TTS) by ISSAI, Nazarbayev University. Speaker F1 (Raya here)
  4,225 recordings, 7.8 hours; speaker M1 (Iseke here) 4,160 recordings, 7.5 hours.
* Start: the released [tiny-voca-ru](https://huggingface.co/egnch/tiny-voca-ru).
* 32,500 steps on one NVIDIA T4, with the adversarial (GAN) stage.
* HD: the speaking part of the same model, with the public
  [vocos-mel-24khz](https://huggingface.co/charactr/vocos-mel-24khz) making the sound. Vocos itself was not trained on Kazakh.

`models/checkpoint` has the full-precision model, for training further with tiny-voca-ru's `--init-from`.

## Limits

* Words from Russian and English are read by Kazakh rules, so some sound wrong.
* Abbreviations, dates and case endings after numbers are not written out properly.
* Ү and ұ share one vowel sound and differ only by the consonants around them.
* Only read speech was used for training, so the voices do not do feelings.
* No formal listening test was made.

## Please use the voices well

ISSAI asks that its Kazakh speech models be used only for a good cause and in a wise manner, and we ask the same for these
voices: no speech that is obscene or offensive, or that discriminates by religion, sex, race, language or place of origin.

Do not use the voices to make people believe that the speakers said something they did not say.

## Licenses

* **Models and samples: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)** (`LICENSE-MODELS`). You may use and change
  them, also commercially, if you name the sources.
* **Code: Apache License 2.0** (`LICENSE-CODE`).

Name the sources like this:

> Tiny Voca Kazakh by Smit-TV, trained on KazakhTTS2 by ISSAI, Nazarbayev University (CC BY 4.0), from tiny-voca-ru by
> yilbegan (Apache 2.0) and tiny-voca by Muhammed Nazeem (Apache 2.0). The HD model contains Vocos (MIT).

`NOTICE` has the details. This is an independent project, not made or approved by ISSAI.

```bibtex
@inproceedings{mussakhojayeva-etal-2022-kazakhtts2,
  title     = "{K}azakh{TTS}2: Extending the Open-Source {K}azakh {TTS} Corpus With More Data, Speakers, and Topics",
  author    = "Mussakhojayeva, Saida and Khassanov, Yerbolat and Varol, Huseyin Atakan",
  booktitle = "Proceedings of the Thirteenth Language Resources and Evaluation Conference",
  year      = "2022",
  pages     = "5404--5411",
  url       = "https://aclanthology.org/2022.lrec-1.578/"
}
```
