"""Exporta a trilha sonora e os efeitos procedurais para arquivos WAV.

O jogo NÃO precisa disso (o áudio é sintetizado em tempo real por
systems/synth.py). Use só se quiser os arquivos para ouvir/editar:

    python generate_audio.py            -> salva em exported_audio/
"""
import os
import wave

from systems import synth


def save_wav(path, stereo_int16):
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(synth.SR)
        w.writeframes(stereo_int16.tobytes())


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exported_audio")
    os.makedirs(out, exist_ok=True)
    for name, fn in synth.MUSIC.items():
        print(f"Compondo música '{name}'...")
        save_wav(os.path.join(out, f"music_{name}.wav"), fn())
    for name, data in synth.make_sfx().items():
        save_wav(os.path.join(out, f"sfx_{name}.wav"), data)
    print(f"Pronto! Arquivos em {out}")
