# small-tts-ru · 99,629 bytes

Russian text to speech in one UTF-8 Python file, including the voice. No imports, no network, no external model. Inspired by [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts).

[Listen to sample.wav](sample.wav)

> Привет! Я говорю по-русски. Мой голос занимает меньше ста килобайт. Спасибо за идею!

“Hi! I speak Russian. My voice takes less than a hundred kilobytes. Thanks for the idea!”

## Try it

Run `python tts_ru.py`, enter a Russian sentence and press Enter. Alternatively, pipe UTF-8 text to stdin. The script writes voice.wav in the working directory and picks a new name if the file exists.

```sh
echo 'Привет! Я говорю по-русски.' | python3 -I -S tts_ru.py
```

```python
import tts_ru
audio = tts_ru.speak("На холме стоит за́мок. На двери замо́к.", speed=1.0, pitch=1.0)
print(tts_ru.save(audio))
```

The audio is signed 16-bit little-endian mono PCM at 22,050 Hz. Tested on CPython 3.13.5 for Windows. Run `python -S test_tiny.py` for the optional tests.

## Inside the file

* Two networks, 91,064 trainable parameters including biases. Timing and pitch use 195 → 72 → 3. Acoustics use 200 → 160 → 144 → 96 → 77.
* The acoustic output consists of 72 log spectral bands, four periodicity estimates and a voicing estimate. A 512-point FFT and a minimum-phase filter shape pulses and noise at a hop of 128 samples.
* Symmetric per-row quantization with 53 possible weight values, rANS entropy coding and printable Base85. The packed string contains only numerical data.
* 1,051 pronunciation entries plus spelling rules. For unknown words, write ё explicitly and place a combining acute accent U+0301 after a stressed vowel. Digits are spoken individually. Latin text is skipped. Use short paragraphs.

The voice is synthetic. Word stress, endings and prosody can be wrong. The size refers to tts_ru.py on disk with LF line endings. Python, training data, audio samples and runtime memory are excluded.

## Credits and training

The FFT, excitation and WAV routines are adapted from [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts) and its Vox Lilt lineage. The original notices are included in HTS-COPYING.txt. The Russian networks were trained separately on an RTX 4070 Ti SUPER using 6,000 synthesized sentences, plus 100 for validation and 100 for testing. The teacher was a locally adapted [Piper Denis medium](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/denis/medium) voice using [OHF-Voice recordings](https://github.com/OHF-Voice/voice-datasets). Russian pronunciations were prepared with eSpeak NG via Piper and hand corrections. Sentences came from [Tatoeba](https://tatoeba.org/) via [ManyThings](https://www.manythings.org/anki/), [CC BY 2.0 France](https://creativecommons.org/licenses/by/2.0/fr/). The training corpus is available separately.
