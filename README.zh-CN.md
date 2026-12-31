[![small-tts-ru：在浏览器中试听六款俄语语音模型，大小从 25 KB 到 10 MB](cover.png)](https://hackdeviljin.github.io/small-tts-ru/)

# small-tts-ru

[English](README.md) · [Русский](README.ru.md) · **简体中文**

**[在线试听](https://hackdeviljin.github.io/small-tts-ru/)** · [下载最小版本](https://github.com/hackdeviljin/small-tts-ru/releases/download/v1.0.0/tts_ru.py) · [观看 45 秒对比视频](https://github.com/hackdeviljin/small-tts-ru/releases/download/v1.0.0/small-tts-ru-X.mp4)

用 Python 合成俄语语音，最少需要多大的文件？我们把两个神经网络、发音规则、词典、波形合成器和 WAV 写入功能装进了一个只有 **24,732 字节**的 Python 文件。这个脚本无需导入任何模块，断网也能运行。

这是 [rockyfellr/small-tts](https://github.com/rockyfellr/small-tts) 的俄语分支。你可以用同一段文字试听六款模型，比较文件大小与音质之间的取舍。仓库中也保留了原项目的[英语语音引擎](tts.py)和[原版说明](README.upstream.md)。

## 在线体验

打开[在线演示](https://hackdeviljin.github.io/small-tts-ru/)，输入或粘贴最多 240 个字符的俄语文本，点击 **朗读** 或按 **Ctrl+Enter**。切换模型即可对比同一段话的发音。点击 **下载 WAV** 保存音频。

网站会根据浏览器的首选语言显示俄语、简体中文或英语界面，其他语言默认显示英语。点击页面顶部的 **RU / EN / 中文** 可以切换界面语言，浏览器会记住你的选择。六款模型都用于朗读俄语。

如果你不懂俄语，可以直接复制下面的例句，听听重音如何改变词义。

> На холме стоит за́мок. На двери замо́к.

第一句意为“山丘上有一座城堡”，第二句意为“门上有一把锁”。**за́мок** 的重音在第一个音节，意为“城堡”。**замо́к** 的重音在第二个音节，意为“锁”。

网站按需下载运行环境和模型，文本处理和语音合成都在浏览器内完成。较大的模型使用 ONNX Runtime Web。10 MB 版还会加载 eSpeak NG 词典，因此首次使用时的下载量可能明显大于模型文件本身。

## 离线运行最小版本

安装 Python 3，在 [tts_ru.py](ru/25k/tts_ru.py) 页面点击 **Download raw file** 下载脚本。进入脚本所在目录，运行以下命令。

```sh
python -I -S tts_ru.py
```

输入一句俄语并按回车。脚本会在当前目录生成 `voice.wav`。如果文件已存在，脚本会自动给新文件加上序号，避免覆盖已有录音。

也可以在自己的 Python 程序中调用它。

```python
import tts_ru

pcm = tts_ru.speak("Почему ты сегодня так рано проснулся?")
print(tts_ru.save(pcm))
```

25 KB 版输出 16 kHz 单声道 PCM 音频，采用 16 位有符号整数和小端字节序。请把 **ё** 和 **е** 区分开，必要时可在重读元音后添加组合重音符号（U+0301）。最小版本会逐位朗读数字，遇到生词时可能读错重音。

## 六款模型对比

每段示例都在问同一个问题：“你今天为什么这么早就醒了？”前四款列出的是**整个 Python 文件的大小**，后两款列出的是**模型权重在磁盘上的大小**，不含运行环境、配置文件和播放器。KB 和 MB 均按十进制计算。

| 模型 | 字节数 | 采样率 | 特点 | 试听 |
|---|---:|---:|---|---|
| [25k](ru/25k) | 24,732 | 16 kHz | 单文件，无需导入模块 | [WAV](ru/25k/question.wav) |
| [79k](ru/79k) | 78,542 | 16 kHz | 初代俄语原型 | [WAV](ru/79k/question.wav) |
| [100k](ru/100k) | 99,629 | 22.05 kHz | 单文件，无需导入模块 | [WAV](ru/100k/question.wav) |
| [500k](ru/500k) | 499,652 | 16 kHz | 扩充了重音词典 | [WAV](ru/500k/question.wav) |
| [2m](ru/lite) | 1,957,568 | 22.05 kHz | 搭载神经声码器的 Lite 版 | [WAV](ru/lite/voice.wav) |
| [10m](ru/10m) | 9,808,712 | 22.05 kHz | 采用 4 位和 6 位混合量化的 Denis 模型 | [WAV](ru/10m/question.wav) |

### 从仓库根目录运行任意模型

前四款只需 Python 3。2m 需要安装 NumPy 和 ONNX Runtime，10m 还需要安装 Piper。以下命令已在 Windows 和 Python 3.13 环境下测试，推理使用 CPU。

```sh
python say.py 25k "Привет, мир!" -o tiny.wav
python -m pip install numpy onnxruntime
python say.py 2m "Сегодня хорошая погода." -o lite.wav
python -m pip install piper-tts==1.9.3
python say.py 10m "Мы отправимся в путешествие на рассвете." -o denis.wav
```

把模型名换成表格第一列中的任意名称即可。每次运行时，请为输出文件指定一个尚未使用的文件名。Windows 用户还可以运行 `python ru/lite/app.pyw` 或 `python ru/10m/app.pyw`，在图形界面中输入文字并试听。

## 模型是怎样压缩的？

[25k 版](ru/25k/README.md) 共有 24,352 个可训练参数。一个网络预测音素时长和音高，另一个预测声学特征。脚本使用 rANS 和 Base85 编码量化后的权重，再通过基于快速傅里叶变换（FFT）的合成器逐帧生成语音，每帧 5 毫秒。

我们对适配后的 Denis 模型进行量化，将文件从 63,279,241 字节缩小到 9,808,712 字节。我们在 RTX 4070 Ti SUPER 上用 384 个句子校准了部分网络层的舍入方式和缩放因子。加载时，ONNX Runtime 会展开权重，因此实际内存占用高于文件大小。

我们另选了 32 个句子进行测试。固定参考时长并关闭噪声后，与普通舍入相比，校准使对数频谱的平均绝对误差从 1.88 dB 降至 1.62 dB。模型自行预测时长时，整句时长的平均绝对百分比误差从 1.28% 降至 1.02%。这些指标衡量的是信号差异。发音是否准确、语音是否自然，建议直接试听比较。

如需复现实验，请将[参考模型](https://github.com/hackdeviljin/small-tts-ru/blob/8c75bb234a632bad86160812143534abb38f1582/ru/64m/denis03.onnx)保存到 `ru/64m/denis03.onnx`。除推理所需的依赖外，还需安装 ONNX 和支持 CUDA 的 PyTorch。进入 `ru/10m` 目录，依次运行以下命令。

```sh
python calibrate.py
python fit.py
python export.py trained
python export.py rounded
python eval.py trained.onnx rounded.onnx
```

## 致谢与数据来源

感谢 [rockyfellr](https://github.com/rockyfellr/small-tts) 开发了基于 Vox Lilt 的 small-tts。俄语版改编了其中的 FFT、激励信号生成、滤波和 WAV 写入代码。俄语神经网络单独训练。请参阅[原始版权和许可声明](HTS-COPYING.txt)。

较大的模型基于 [Piper Denis](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU/denis/medium) 和 [OHF-Voice 录音](https://github.com/OHF-Voice/voice-datasets)，详见[模型说明](ru/MODEL_CARD)。在线演示使用 [Pyodide](https://pyodide.org/)、[ONNX Runtime](https://onnxruntime.ai/) 和 [eSpeak NG](https://github.com/echogarden-project/espeak-ng-emscripten)。

训练用句子来自 [Tatoeba](https://tatoeba.org/)，通过 [ManyThings](https://www.manythings.org/anki/) 获取，遵循 [CC BY 2.0 法国版许可协议](https://creativecommons.org/licenses/by/2.0/fr/)。我们为句子添加了语音转写。详见[原句作者名单](ru/credits.txt)。
