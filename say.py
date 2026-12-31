"""Write a new mono WAV with any of the Russian voices."""
import argparse
from pathlib import Path
import sys
import wave

voices = ('25k','32k','79k','100k','500k','lite500','2m','10m','54m','64m')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('voice', choices=voices)
    parser.add_argument('text')
    parser.add_argument('-o', '--output', type=Path, default=Path('voice.wav'))
    args = parser.parse_args()
    key = args.voice
    folder = 'lite' if key in ('lite500', '2m') else key
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'ru' / folder))
    if key in voices[:5]:
        import tts_ru
        pcm = tts_ru.speak(args.text)
    else:
        if key == 'lite500':
            sys.argv.append('--small')
        import engine
        pcm = b''.join(engine.stream(args.text))
    if not pcm:
        parser.error('No speech produced')
    rate = 16000 if key in ('25k','32k','79k','500k') else 22050
    with args.output.open('xb') as stream, wave.open(stream, 'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE',''))
        wav.writeframes(pcm)

if __name__ == '__main__':
    main()
