from machine import I2S
from machine import Pin
import time
import math

# thanks to https://github.com/echo-lalia/Cardputer-Micropython-Examples/blob/main/speakertest.py
# for the example this is based on

MID_C = 261.6

SCK_PIN = 41
WS_PIN = 43
SD_PIN = 42
I2S_ID = 1
BUFFER_LENGTH_IN_BYTES = 8192
SAMPLE_SIZE_IN_BITS = 16
FORMAT = I2S.STEREO
SAMPLE_RATE_IN_HZ = 64000

audio_out = I2S(
    I2S_ID,
    sck=Pin(SCK_PIN),
    ws=Pin(WS_PIN),
    sd=Pin(SD_PIN),
    mode=I2S.TX,
    bits=SAMPLE_SIZE_IN_BITS,
    format=FORMAT,
    rate=SAMPLE_RATE_IN_HZ,
    ibuf=BUFFER_LENGTH_IN_BYTES,
    )
def gen_sin_wave(freq, volume):
    #8 bits per sample (times 2 for 16 in stereo), 8000 samples per second
    radians_increment = (math.pi / SAMPLE_RATE_IN_HZ) * freq / 2
    
    samples = bytearray()
    rads_current = 0
    while rads_current < math.pi:
        sample = math.floor(((math.sin(rads_current)) * 127.5 * volume))
        samples += bytearray((sample, sample))
        rads_current += radians_increment
    return samples


def playTone(freq, vol, length):
    s = gen_sin_wave(freq, vol)
    for i in range(length*freq):
        audio_out.write(s)


class Audio:
    def __init__(self):
        self.midc = MID_C + 0
        self.samplerate = SAMPLE_RATE_IN_HZ
    def playTone(self, freq, vol, length):
        playTone(freq, vol, length)
    def playSample(self, sample):
        audio_out.write(sample)


def testSpeaker():
    for i in range(4):
        playTone(MID_C, 0.1, 0.2)
        playTone(MID_C*2, 0.1, 0.2)
        playTone(MID_C*4, 0.1, 0.2)
        playTone(MID_C*2, 0.1, 0.2)


if __name__ == "__main__":
    testSpeaker()
    print("test done")
