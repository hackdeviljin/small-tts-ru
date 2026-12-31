# small-tts-ru · 25K

**24,732 bytes** of UTF-8 Python, including the Russian voice, pronunciation rules, dictionary, waveform synthesis and WAV writer. Zero imports and no network access. Inspired by [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts).

[Listen to sample.wav](sample.wav)

> Привет! Я говорю по-русски. Мой голос занимает двадцать пять килобайт. Спасибо за идею!

“Hi! I speak Russian. My voice takes twenty-five kilobytes. Thanks for the idea!”

## Try it

Copy just tts_ru.py into an empty folder. Run `python -I -S tts_ru.py`, enter Russian text, and press Enter. UTF-8 text can also be piped to stdin. It writes voice.wav, then voice1.wav and so on without overwriting existing files.

```python
import tts_ru
audio = tts_ru.speak("На холме стоит за́мок. На двери замо́к.", speed=1.0, pitch=1.0)
print(tts_ru.save(audio))
```

The audio is signed 16-bit little-endian mono PCM at 16 kHz. Use ё and mark stress with U+0301 immediately after a vowel when needed. The dictionary contains 169 exceptions. Unknown words follow spelling rules and usually get penultimate stress. Digits are read individually. The voice sounds synthetic and can mispronounce words. Use short paragraphs. Tested on CPython 3.13.5 for Windows. Run `python -S test_tiny.py` for the optional tests.

## How small?

| Python file | Bytes |
|---|---:|
| [English original](https://github.com/rockyfellr/small-tts/blob/main/tts.py) | 26,671 |
| Russian 32K | 31,661 |
| Russian 25K | 24,732 |

The English file used for comparison had Git blob ID 9681f6e8ed12645faa1348cb9e312e1a361ff8f2. Sizes refer to uncompressed source on disk with LF line endings. This comparison measures file size only. The Python interpreter, tests, documentation and WAV example are separate.

## Inside

Two networks use five-phone context and separate learned phonetic embeddings. The timing network has widths 85 → 32 → 3. The acoustic network has widths 90 → 80 → 80 → 56 → 45. Together they contain 24,352 trainable parameters including biases and embeddings. Dense weights use 15 quantization levels with per-row scaling. A static rANS coder and Base85 store the numbers in the source. A 256-point FFT and mixed periodic/noise excitation generate 5 ms audio frames.

Training used PyTorch on an NVIDIA GeForce RTX 4070 Ti SUPER, 6,000 synthesized sentences and teacher predictions from the Russian 100K model. Another 100 sentences were used for validation and 100 for comparing packed builds. Average absolute log spectral error across 40 bands at reference durations was 4.30 dB versus 4.18 dB for 32K. This metric does not test word stress or listener preference.

## Credits

The FFT, excitation and WAV routines are adapted from [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts), based on Vox Lilt. Original notices are included in HTS-COPYING.txt. Russian weights were trained separately. Teachers used [Piper Denis](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/denis/medium), [OHF-Voice recordings](https://github.com/OHF-Voice/voice-datasets) and eSpeak NG phonetics. Training sentences came from [Tatoeba](https://tatoeba.org/) via [ManyThings](https://www.manythings.org/anki/) under [CC BY 2.0 France](https://creativecommons.org/licenses/by/2.0/fr/). No training recordings are bundled.
