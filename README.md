[![small-tts-ru. Six Russian voices from 25 KB to 10 MB. Try them in your browser.](cover.png)](https://hackdeviljin.github.io/small-tts-ru/)

# small-tts-ru

**English** · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

**[Try all six voices](https://hackdeviljin.github.io/small-tts-ru/)** · [Download the smallest voice](https://github.com/hackdeviljin/small-tts-ru/releases/download/v1.0.0/tts_ru.py) · [Watch the 45-second comparison](https://github.com/hackdeviljin/small-tts-ru/releases/download/v1.0.0/small-tts-ru-X.mp4)

How much space does a Russian voice need? The smallest version fits two neural networks, pronunciation rules, a dictionary, a waveform synthesizer and a WAV writer into **24,732 bytes of Python**. It runs offline with zero imports.

This Russian fork of [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts) lets you hear what changes as you give the voice more room. The original [English engine](tts.py) and [its README](README.upstream.md) are still here.

## Try it in a minute

Open the [browser demo](https://hackdeviljin.github.io/small-tts-ru/), paste up to 240 characters of Russian and click **Speak** or press **Ctrl+Enter**. Switch voices to compare the same text. **Download WAV** saves your result.

The interface follows your browser’s primary language for Russian and Chinese (Simplified), with English as the fallback. Use **RU / EN / 中文** to switch at any time. Your browser remembers the choice. All six voices speak Russian in all three interfaces.

Try this pair of words to hear how stress changes the meaning.

> На холме стоит за́мок. На двери замо́к.
>
> There’s a castle on the hill. There’s a lock on the door.

The demo downloads its runtime and models on demand. Text and audio stay in your browser. The larger voices use ONNX Runtime Web. The 10 MB voice also loads an eSpeak NG dictionary, so the first download can be substantially larger than the listed model size.

## Run offline

Download [tts_ru.py](ru/25k/tts_ru.py) using GitHub’s **Download raw file** button. With Python 3 installed, run this from the same directory.

```sh
python -I -S tts_ru.py
```

Type a sentence and press Enter. The script writes `voice.wav` in the working directory and numbers subsequent files to avoid overwriting them.

```python
import tts_ru

pcm = tts_ru.speak("Почему ты сегодня так рано проснулся?")
print(tts_ru.save(pcm))
```

The 25 KB voice returns signed 16-bit little-endian mono PCM at 16 kHz. Write **ё** explicitly and use a combining acute accent after a stressed vowel when needed. The smallest voice reads digits individually and can misplace stress on unfamiliar words.

## Compare the voices

Every sample asks the same question, “Why did you wake up so early today?” The first four sizes include **the entire Python file**. The last two measure **model weights on disk**, excluding the runtime, configuration and player. KB and MB are decimal.

| Voice | Bytes | Sample rate | What’s inside | Listen |
|---|---:|---:|---|---|
| [25k](ru/25k) | 24,732 | 16 kHz | Single file, zero imports | [WAV](ru/25k/question.wav) |
| [79k](ru/79k) | 78,542 | 16 kHz | First Russian prototype | [WAV](ru/79k/question.wav) |
| [100k](ru/100k) | 99,629 | 22.05 kHz | Single file, zero imports | [WAV](ru/100k/question.wav) |
| [500k](ru/500k) | 499,652 | 16 kHz | Larger stress dictionary | [WAV](ru/500k/question.wav) |
| [2m](ru/lite) | 1,957,568 | 22.05 kHz | Lite with a neural vocoder | [WAV](ru/lite/voice.wav) |
| [10m](ru/10m) | 9,808,712 | 22.05 kHz | Denis with 4-bit and 6-bit weights | [WAV](ru/10m/question.wav) |

### Run any voice from the repository root

The first four voices only need Python 3. Install NumPy and ONNX Runtime for 2m. Add Piper for 10m. Tested on Windows with Python 3.13. Inference runs on CPU.

```sh
python say.py 25k "Привет, мир!" -o tiny.wav
python -m pip install numpy onnxruntime
python say.py 2m "Сегодня хорошая погода." -o lite.wav
python -m pip install piper-tts==1.9.3
python say.py 10m "Мы отправимся в путешествие на рассвете." -o denis.wav
```

Use any voice ID in the table and a fresh output filename. Windows users can also run `python ru/lite/app.pyw` or `python ru/10m/app.pyw` for interactive playback.

## How the voices fit

The [25k architecture](ru/25k/README.md) has 24,352 trainable parameters. One network predicts timing and pitch, the other predicts acoustic features. The script stores quantized weights using rANS and Base85. An FFT-based synthesizer generates speech in 5 ms frames.

For 10m, we quantized the adapted Denis model from 63,279,241 to 9,808,712 bytes. We tuned rounding and scales for selected layers on an RTX 4070 Ti SUPER using 384 calibration sentences. ONNX expands the weights at load time, so memory use exceeds the file size.

On 32 separate sentences, tuning reduced mean absolute log spectral error from 1.88 to 1.62 dB compared with ordinary rounding at fixed reference durations with noise disabled. Mean absolute utterance duration error fell from 1.28% to 1.02%. These metrics measure signal differences. Listen to the samples to judge pronunciation and naturalness.

To repeat the experiment, place the [reference model](https://github.com/hackdeviljin/small-tts-ru/blob/8c75bb234a632bad86160812143534abb38f1582/ru/64m/denis03.onnx) at `ru/64m/denis03.onnx`. Install ONNX and CUDA-enabled PyTorch alongside the inference packages. Run these commands from `ru/10m`.

```sh
python calibrate.py
python fit.py
python export.py trained
python export.py rounded
python eval.py trained.onnx rounded.onnx
```

## Credits

Thanks to [rockyfellr](https://github.com/rockyfellr/small-tts) for the original small-tts and its Vox Lilt lineage. The Russian engines adapt the FFT, excitation, filtering and WAV routines. The Russian networks were trained separately. See the [original notices](HTS-COPYING.txt).

The larger voice builds on [Piper Denis](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/denis/medium) and [OHF-Voice recordings](https://github.com/OHF-Voice/voice-datasets). See the [model card](ru/MODEL_CARD). The demo uses [Pyodide](https://pyodide.org/), [ONNX Runtime](https://onnxruntime.ai/) and [eSpeak NG](https://github.com/echogarden-project/espeak-ng-emscripten). Training sentences came from [Tatoeba](https://tatoeba.org/) via [ManyThings](https://www.manythings.org/anki/) under [CC BY 2.0 France](https://creativecommons.org/licenses/by/2.0/fr/). We added phonetic transcriptions. [Sentence credits](ru/credits.txt).
