import math
import struct
import wave
from pathlib import Path


def generate_melody(filename: Path, notes: list[tuple[float, float]], volume: float = 0.68):
    """
    notes: список кортежів (частота_в_Гц, тривалість_у_секундах)
    volume: 0.68 дає відчутний приріст гучності (~120%+ сприйняття) без кліпінгу
    """
    sample_rate = 44100
    frames = bytearray()

    for freq, duration in notes:
        num_samples = int(sample_rate * duration)
        for i in range(num_samples):
            t = i / sample_rate

            envelope = min(1.0, i / (sample_rate * 0.015)) * math.exp(-3.0 * (t / duration))
            
            wave_val = 0.8 * math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(2 * math.pi * (freq * 2) * t)
            
            sample = volume * envelope * wave_val

            sample = max(-1.0, min(1.0, sample))
            
            packed = struct.pack("<h", int(sample * 32767))
            frames.extend(packed)

    filename.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(filename), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(frames)


if __name__ == "__main__":
    output_dir = Path("pomodoro_timer")

    generate_melody(
        output_dir / "to_break.wav",
        notes=[
            (659.25, 0.35),
            (523.25, 0.55),
        ],
    )

    generate_melody(
        output_dir / "to_work.wav",
        notes=[
            (523.25, 0.22),
            (659.25, 0.22),
            (783.99, 0.45),
        ],
    )

    print("Гучніші звуки успішно перезаписано!")