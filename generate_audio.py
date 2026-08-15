import wave
import math
import struct
import random
import os

SAMPLE_RATE = 44100

def generate_wav(filename, samples):
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        # Convert floats (-1.0 to 1.0) to 16-bit integers
        data = []
        for s in samples:
            val = int(max(-1.0, min(1.0, s)) * 32767)
            data.append(struct.pack('<h', val))
        wav_file.writeframes(b''.join(data))

def sine_wave(freq, duration, volume=0.5):
    samples = []
    for i in range(int(SAMPLE_RATE * duration)):
        t = float(i) / SAMPLE_RATE
        v = math.sin(2.0 * math.pi * freq * t) * volume
        # Simple fade out envelope
        env = max(0, 1.0 - (i / (SAMPLE_RATE * duration)))
        samples.append(v * env)
    return samples

def square_wave(freq, duration, volume=0.5):
    samples = []
    for i in range(int(SAMPLE_RATE * duration)):
        t = float(i) / SAMPLE_RATE
        v = 1.0 if math.sin(2.0 * math.pi * freq * t) > 0 else -1.0
        v *= volume
        env = max(0, 1.0 - (i / (SAMPLE_RATE * duration)))
        samples.append(v * env)
    return samples

def noise_wave(duration, volume=0.5):
    samples = []
    for i in range(int(SAMPLE_RATE * duration)):
        v = random.uniform(-1.0, 1.0) * volume
        env = max(0, 1.0 - (i / (SAMPLE_RATE * duration)))
        samples.append(v * env)
    return samples

# Complex generators
def generate_eat():
    # Quick rising square wave
    samples = []
    duration = 0.1
    for i in range(int(SAMPLE_RATE * duration)):
        t = float(i) / SAMPLE_RATE
        freq = 400 + (t / duration) * 600
        v = 1.0 if math.sin(2.0 * math.pi * freq * t) > 0 else -1.0
        env = max(0, 1.0 - (i / (SAMPLE_RATE * duration)))
        samples.append(v * 0.3 * env)
    return samples

def generate_die():
    # Descending noise/square
    samples = []
    duration = 0.6
    for i in range(int(SAMPLE_RATE * duration)):
        t = float(i) / SAMPLE_RATE
        freq = 300 - (t / duration) * 250
        v = 1.0 if math.sin(2.0 * math.pi * freq * t) > 0 else -1.0
        n = random.uniform(-1.0, 1.0)
        env = max(0, 1.0 - (i / (SAMPLE_RATE * duration)))
        samples.append((v * 0.5 + n * 0.5) * 0.4 * env)
    return samples

def generate_coin():
    # Two fast high pitched sine waves
    s1 = sine_wave(1200, 0.1, 0.4)
    s2 = sine_wave(1600, 0.2, 0.4)
    return s1 + s2

def generate_powerup():
    # Rising sine sweep
    samples = []
    duration = 0.5
    for i in range(int(SAMPLE_RATE * duration)):
        t = float(i) / SAMPLE_RATE
        freq = 200 + (t / duration) * 800
        v = math.sin(2.0 * math.pi * freq * t)
        env = max(0, 1.0 - (i / (SAMPLE_RATE * duration)))
        samples.append(v * 0.4 * env)
    return samples

def generate_level_up():
    # Arpeggio
    s1 = square_wave(440, 0.1, 0.3)
    s2 = square_wave(554, 0.1, 0.3)
    s3 = square_wave(659, 0.1, 0.3)
    s4 = square_wave(880, 0.3, 0.3)
    return s1 + s2 + s3 + s4

def generate_click():
    return noise_wave(0.05, 0.2)

def generate_music():
    # A simple looping track (bassline + melody)
    samples = []
    bpm = 120
    beat_dur = 60.0 / bpm
    
    bass_notes = [220, 220, 261.63, 293.66, 220, 220, 196, 196]
    melody_notes = [440, 0, 523.25, 0, 587.33, 659.25, 523.25, 587.33]
    
    # Generate 16 measures for bgm loop
    for _ in range(16):
        for i in range(8):
            bass = square_wave(bass_notes[i], beat_dur/2, 0.15)
            if melody_notes[i] > 0:
                mel = sine_wave(melody_notes[i], beat_dur/2, 0.25)
            else:
                mel = [0] * len(bass)
                
            # Mix
            mixed = [b + m for b, m in zip(bass, mel)]
            samples.extend(mixed)
            
    return samples

if __name__ == "__main__":
    os.makedirs('assets/sounds', exist_ok=True)
    os.makedirs('assets/music', exist_ok=True)
    
    print("Generating eat.wav...")
    generate_wav('assets/sounds/eat.wav', generate_eat())
    
    print("Generating die.wav...")
    generate_wav('assets/sounds/die.wav', generate_die())
    
    print("Generating coin.wav...")
    generate_wav('assets/sounds/coin.wav', generate_coin())
    
    print("Generating powerup.wav...")
    generate_wav('assets/sounds/powerup.wav', generate_powerup())
    
    print("Generating level_up.wav...")
    generate_wav('assets/sounds/level_up.wav', generate_level_up())
    
    print("Generating click.wav...")
    generate_wav('assets/sounds/click.wav', generate_click())
    
    print("Generating bgm.wav...")
    generate_wav('assets/music/bgm.wav', generate_music())
    
    print("All audio generated successfully!")
