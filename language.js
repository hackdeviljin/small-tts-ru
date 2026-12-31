const strings = {
  zh: {
    title: '俄语语音合成', subtitle: '在浏览器中将俄语文字转为语音',
    description: '试听六款从 25 KB 到 10 MB 的俄语语音模型，直接在浏览器中朗读俄语文本。',
    star: '打开 GitHub 仓库，点击 Star 收藏项目', language: '界面语言',
    label: '俄语文本', placeholder: '输入或粘贴俄语文本…',
    model: '语音模型', speed: '播放速度',
    speak: '▶ 朗读', stop: '■ 停止', cancel: '■ 取消', save: '下载 WAV ↓',
    intro: '文本仅在本机处理。首次使用时会下载语音组件。',
    private: '文本仅在本机处理。', ready: '语音已生成',
    invalid: '请输入俄语文本或数字。', stopped: '已取消语音合成。',
    preparing: '正在准备语音模型…', loading: '正在加载语音模型…',
    lite: '正在加载 Lite 模型和神经声码器…', denis: '正在加载 Denis 模型和俄语词典…',
    generating: '正在合成语音…', failed: '语音合成失败，请检查网络连接后重试。',
    compare: '对比 6 种声音', example: '每个模型都用俄语问同一个问题：“你今天为什么这么早就醒了？”',
    playSample: '播放示例', stopSample: '停止播放示例',
    sampleError: '无法播放示例，请刷新页面后重试。', error: '错误',
    footer: '所有模型都在浏览器中朗读俄语文本。标注的大小不含 Python 运行环境和外部依赖库。',
    original: 'small-tts 原始项目', KB: 'KB', MB: 'MB', kHz: 'kHz', seconds: '秒', Denis: 'Denis'
  },
  ru: {
    title: 'Нейроголос', subtitle: 'Русская речь из текста прямо в браузере',
    description: 'Сравните шесть русских голосов от 25 КБ до 10 МБ. Озвучьте свой текст прямо в браузере.',
    star: 'Откройте репозиторий и нажмите Star на GitHub', language: 'Язык интерфейса',
    label: 'Текст для озвучки', placeholder: 'Напишите что-нибудь по-русски…',
    model: 'Модель для озвучки', speed: 'Скорость воспроизведения',
    speak: '▶ Озвучить', stop: '■ Остановить', cancel: '■ Отменить', save: 'Скачать WAV ↓',
    intro: 'Текст остаётся на устройстве. При первом запуске загрузятся компоненты голоса.',
    private: 'Текст остаётся на устройстве.', ready: 'Запись готова',
    invalid: 'Введите русский текст или цифры.', stopped: 'Синтез остановлен.',
    preparing: 'Подготавливаю голос…', loading: 'Загружаю голос…',
    lite: 'Загружаю Lite и нейронный вокодер…', denis: 'Загружаю Дениса и русский словарь…',
    generating: 'Синтезирую речь…', failed: 'Не удалось запустить синтез. Проверьте подключение и повторите попытку.',
    compare: 'Сравните 6 голосов', example: 'Одна фраза во всех версиях — «Почему ты сегодня так рано проснулся?»',
    playSample: 'Воспроизвести пример', stopSample: 'Остановить пример',
    sampleError: 'Не удалось воспроизвести пример. Обновите страницу.', error: 'Ошибка',
    footer: 'Все шесть моделей озвучивают русский текст в браузере. Размеры указаны без среды Python и внешних библиотек.',
    original: 'Оригинал small-tts', KB: 'КБ', MB: 'МБ', kHz: 'кГц', seconds: 'с', Denis: 'Денис'
  },
  en: {
    title: 'Neurovoice', subtitle: 'Russian text to speech in your browser',
    description: 'Compare six Russian voices from 25 KB to 10 MB. Turn Russian text into speech in your browser.',
    star: 'Open the repository and click Star on GitHub', language: 'Interface language',
    label: 'Russian text', placeholder: 'Type or paste Russian text…',
    model: 'Voice model', speed: 'Playback speed',
    speak: '▶ Speak', stop: '■ Stop', cancel: '■ Cancel', save: 'Download WAV ↓',
    intro: 'Your text stays on this device. Voice files load on first use.',
    private: 'Your text stays on this device.', ready: 'Audio ready',
    invalid: 'Enter Russian text or digits.', stopped: 'Speech generation canceled.',
    preparing: 'Preparing voice…', loading: 'Loading voice…',
    lite: 'Loading Lite and its neural vocoder…', denis: 'Loading Denis and the Russian dictionary…',
    generating: 'Generating speech…', failed: 'Couldn’t generate speech. Check your connection and try again.',
    compare: 'Compare 6 voices', example: 'Each voice asks the same question in Russian, “Why did you wake up so early today?”',
    playSample: 'Play sample', stopSample: 'Stop sample',
    sampleError: 'Couldn’t play the sample. Reload the page and try again.', error: 'Error',
    footer: 'All six models read Russian text in your browser. Sizes exclude the Python runtime and external libraries.',
    original: 'Original small-tts', KB: 'KB', MB: 'MB', kHz: 'kHz', seconds: 's', Denis: 'Denis'
  }
}

const storageKey = 'small-tts-ru.language'
function browserLanguage() {
  const preferred = navigator.languages?.[0] || navigator.language || 'en'
  const code = preferred.toLowerCase().split('-')[0]
  return Object.hasOwn(strings,code) ? code : 'en'
}
let override
try { override = localStorage.getItem(storageKey) } catch {}
if (!Object.hasOwn(strings,override)) override = null
let language = override || browserLanguage()
const t = key => strings[language][key]
const number = n => Number(n).toLocaleString(language, {maximumFractionDigits: 2})
const duration = n => Number(n).toLocaleString(language, {minimumFractionDigits:1, maximumFractionDigits:1})+' '+t('seconds')
let statusKey = 'intro', seconds
function msg(key, length) {
  statusKey = key
  seconds = length
  $('status').textContent = t(key) + (key==='ready' ? ' · '+duration(length) : '')
}
function translateRow(row, i) {
  const [key, name] = voices[i]
  const size = parseInt(key,10)+' '+t(key.endsWith('k')?'KB':'MB')
  const rate = number(rateFor(key)/1000)+' '+t('kHz')
  const voice = name==='Denis' ? t(name) : name
  $('model').options[i].text = size+' · '+rate
  row.querySelector('b').textContent = size
  row.querySelector('small').textContent = voice+' · '+rate
  row.querySelector('button').ariaLabel = [t(row===active?'stopSample':'playSample'),voice,size].join(' ')
  const time = row.querySelector('time')
  time.textContent = row.dataset.error ? t('error') : row.dataset.duration ? duration(row.dataset.duration) : '…'
}
function translate(lang) {
  language = lang
  document.documentElement.lang = lang==='zh' ? 'zh-Hans' : lang
  document.title = t('title')+' · small-tts-ru'
  document.querySelector('meta[name=description]').content = t('description')
  document.querySelector('.star').title = t('star')
  document.querySelectorAll('[data-copy]').forEach(el=>el.textContent=t(el.dataset.copy))
  document.querySelectorAll('[data-lang]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.lang===lang))
  for (const id of ['language','model','speed']) $(id).ariaLabel = t(id)
  input.placeholder = t('placeholder')
  for (const option of $('speed').options) option.text = number(option.value)+'×'
  btn.textContent = t(busy?'cancel':source&&!active?'stop':'speak')
  msg(statusKey,seconds)
  document.querySelectorAll('.row').forEach(translateRow)
}
function initLanguage() {
  for (const button of document.querySelectorAll('[data-lang]')) {
    button.onclick = () => {
      override = button.dataset.lang
      try { localStorage.setItem(storageKey,override) } catch {}
      translate(override)
    }
  }
  window.addEventListener('languagechange',()=>{ if(!override)translate(browserLanguage()) })
  translate(language)
}
