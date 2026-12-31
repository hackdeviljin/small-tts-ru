# small-tts-ru · 32K

Russian speech in **31,661 bytes** of Python, including two neural networks, a pronunciation dictionary and the waveform synthesizer. No imports. No external model. Inspired by [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts).

[Listen to sample.wav](sample.wav)

> Привет! Я говорю по-русски. Мой голос занимает тридцать два килобайта. Спасибо за идею!

“Hi! I speak Russian. My voice takes thirty-two kilobytes. Thanks for the idea!”

## Run it

Copy just tts_ru.py into an empty folder. Run `python -I -S tts_ru.py`, enter Russian text and press Enter. UTF-8 input can also be piped in. The script writes voice.wav in the current folder and skips existing file names.

```python
import tts_ru
pcm = tts_ru.speak("На холме стоит за́мок. На двери замо́к.", speed=1.0, pitch=1.0)
print(tts_ru.save(pcm))
```

The output is 16 kHz, 16-bit signed little-endian mono PCM. Use ё and mark stress with a combining acute accent U+0301 immediately after a vowel when needed. Digits are read individually. The dictionary has 167 exceptions. Unknown words follow spelling rules and usually get penultimate stress. Consonants and intonation can sound synthetic. Tested on Windows with CPython 3.13.5. Run `python -S test_tiny.py` for the optional tests.

## How it fits

Two networks use five-phone context and separate learned 10-dimensional phonetic embeddings. The timing network has widths 85 → 40 → 3. The acoustic network has widths 90 → 96 → 96 → 72 → 45. Together they have 32,520 parameters including biases and embeddings. Dense weights use 15 quantization levels with per-row scaling. Embeddings use 8 bits. A static rANS coder and Base85 store the numbers in the source. A 256-point FFT, 40 spectral bands and mixed periodic/noise excitation generate the signal in 5 ms steps. The file size includes the code and data with UTF-8 LF encoding. Audio, tests, Python itself and working memory are separate.

Training used PyTorch on an NVIDIA GeForce RTX 4070 Ti SUPER, 6,000 synthesized sentences and teacher predictions from the 100K model. The acoustic targets were derived from the higher-rate teacher by selecting bands below 8 kHz. Quantization was introduced progressively. A further 100 sentences were used for validation and 100 for comparing builds. In that comparison, mean absolute log spectral error across the 40 retained bands at reference durations was 4.18 dB vs 3.54 dB for 100K. This measures predicted features, not listener preference.

## Credits

The FFT, excitation and WAV routines are adapted from [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts), based on Vox Lilt. Original notices are included in HTS-COPYING.txt. Russian weights were trained separately. Teachers used [Piper Denis](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/denis/medium), [OHF-Voice recordings](https://github.com/OHF-Voice/voice-datasets) and eSpeak NG phonetics. Training sentences came from [Tatoeba](https://tatoeba.org/) via [ManyThings](https://www.manythings.org/anki/) under [CC BY 2.0 France](https://creativecommons.org/licenses/by/2.0/fr/). No training recordings are bundled.
