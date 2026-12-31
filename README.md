# small-tts-ru

**[▶ Live demo · Ввести свой текст и послушать голоса](https://hackdeviljin.github.io/small-tts-ru/)**

**Offline Russian speech in 24,732 bytes of Python.** The 25k file includes the voice, pronunciation rules and WAV writer. Zero imports. [Hear the smallest voice](ru/25k/question.wav) · [Hear the 10 MB voice](ru/10m/question.wav) · [Original English project](https://github.com/rockyfellr/small-tts)

Русский форк [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts). Для первого запуска достаточно скачать [tts_ru.py](https://raw.githubusercontent.com/hackdeviljin/small-tts-ru/main/ru/25k/tts_ru.py) и выполнить `python -I -S tts_ru.py`. Введите текст и нажмите Enter. Рядом появится `voice.wav`, если запускать из папки со скриптом.

## Сравнение голосов

Все шесть моделей озвучивают произвольный русский текст в браузере. Введите до 240 символов и нажмите «Озвучить» или Ctrl+Enter. Текст обрабатывается локально. При первом запуске браузер загружает зависимости с CDN в зависимости от выбранного голоса. Для 2 МБ используются Pyodide, NumPy и ONNX Runtime Web, для 10 МБ — ONNX Runtime Web и [eSpeak NG](https://github.com/echogarden-project/espeak-ng-emscripten).

Во всех примерах звучит «Почему ты сегодня так рано проснулся?». Для первых четырёх версий указан размер всего скрипта с голосом, для остальных только размер весов на диске. Названия округлены вверх до удобной границы. КБ и МБ считаются в десятичной системе.

| Версия | Байт | Частота | Что скачать | Пример |
|---|---:|---:|---|---|
| 25k | 24 732 | 16 кГц | [Python без импортов](ru/25k/tts_ru.py) | [WAV](ru/25k/question.wav) |
| 79k | 78 542 | 16 кГц | [Первый русский прототип](ru/79k/tts_ru.py) | [WAV](ru/79k/question.wav) |
| 100k | 99 629 | 22,05 кГц | [Python без импортов](ru/100k/tts_ru.py) | [WAV](ru/100k/question.wav) |
| 500k | 499 652 | 16 кГц | [Python с расширенным словарём](ru/500k/tts_ru.py) | [WAV](ru/500k/question.wav) |
| 2m | 1 957 568 | 22,05 кГц | [Lite, voice.dat с нейронным вокодером](ru/lite) | [WAV](ru/lite/voice.wav) |
| 10m | 9 808 712 | 22,05 кГц | [Денис, ONNX с квантованием](ru/10m) | [WAV](ru/10m/question.wav) |

## Запуск из корня форка

```sh
python say.py 25k "Привет, мир!" -o tiny.wav
python -m pip install numpy onnxruntime
python say.py 2m "Сегодня хорошая погода." -o lite.wav
python -m pip install piper-tts==1.9.3
python say.py 10m "Давай проверим, как звучит мой голос." -o denis.wav
```

Подставьте любое имя из первого столбца. Для каждого нового файла выбирайте свободное имя. Первым четырём версиям достаточно Python 3. Для 2m нужны NumPy и ONNX Runtime. Для 10m установите все зависимости из примера. Проверено на Windows с Python 3.13. Синтез работает на CPU без сети.

В Windows можно открыть окно озвучки командой `python ru/lite/app.pyw` или `python ru/10m/app.pyw`.

## Как получились 10 МБ

В исходной модели Дениса часть весов переведена в 4 и 6 бит. Округление и масштабы для части слоёв подбирались на RTX 4070 Ti SUPER по активациям на 384 фразах. При загрузке ONNX разворачивает веса, поэтому расход памяти выше размера файла.

На 32 других фразах при фиксированных длительностях и отключённом шуме средняя абсолютная ошибка логарифмического спектра относительно 64m снизилась с 1,88 до 1,62 дБ по сравнению с обычным округлением. Среднее абсолютное отклонение общей длительности при собственном прогнозе уменьшилось с 1,28% до 1,02%. Это измерение отличий сигнала. Естественность и ударения лучше оценить на слух.

Для повторения эксперимента из `ru/10m` нужны также ONNX, PyTorch с CUDA и [исходные веса](https://github.com/hackdeviljin/small-tts-ru/blob/8c75bb234a632bad86160812143534abb38f1582/ru/64m/denis03.onnx) по пути `ru/64m/denis03.onnx`. Выполните по порядку `python calibrate.py`, `python fit.py`, `python export.py trained`, `python export.py rounded`, `python eval.py trained.onnx rounded.onnx`. Результаты записываются отдельно от denis10.onnx.

## Авторство

Спасибо [rockyfellr](https://github.com/rockyfellr) за идею и код small-tts на основе Vox Lilt. В русских версиях адаптированы FFT, возбуждение, фильтрация и запись WAV. Русские сети и правила произношения разработаны отдельно. Английский код оставлен в корне. Сохранены [исходные уведомления](HTS-COPYING.txt).

Голос [Piper Denis](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/denis/medium) адаптирован с использованием [записей OHF-Voice](https://github.com/OHF-Voice/voice-datasets). См. [карточку голоса](ru/MODEL_CARD). Фонетика eSpeak NG. Предложения [Tatoeba](https://tatoeba.org/) через [ManyThings](https://www.manythings.org/anki/) с добавленными транскрипциями, [CC BY 2.0 France](https://creativecommons.org/licenses/by/2.0/fr/), [авторы](ru/credits.txt).

---

## Original English README


# small-tts

English text to speech in one Python file. About 26 KiB, including the voice.
It runs offline and imports nothing.

```sh
echo 'The rain has stopped, and the sun is coming out again.' | python3 tts.py
```

Listen to the [sample](sample.wav). The command writes `voice.wav`.
If it already exists, you get
`voice1.wav`, `voice2.wav`, and so on. Run `python3 tts.py` to type a line
or `python3 tts.py < story.txt` to read a file.

From Python, `tts.speak("Hello.")` returns raw 16 kHz mono PCM, signed
16-bit little-endian. The whole recording stays in memory, so split long
texts into paragraphs.

## How it works

A small dictionary and spelling rules turn words into sounds. One network
decides how long each sound lasts and where the pitch goes. A second
predicts the spectrum every 5 ms. A pulse train and some filtered noise
supply the voice.

The two networks have 15,178 weights between them. The long string in
[tts.py](tts.py) holds all of them.

It sounds synthetic. Names are a gamble. Digits are read one at a time.

Run `python3 -m unittest` for the tests. See [train/](train/) to rebuild the voice.

Based on Vox Lilt, adapted from the HTS Working Group’s
[CMU ARCTIC SLT 1.05](https://hts-engine.sourceforge.net/) voice
([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)).
See [HTS-COPYING.txt](HTS-COPYING.txt) for credits and terms.
