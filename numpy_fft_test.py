import numpy as np
import matplotlib.pyplot as plt

# simple fft test -> create 2 cos waves of variable frequencies, filter in frequency domain, translate back

fs = 48000 # typical audio sample rate; change for audio engine implementation
bufferSize = 2048
t = np.arange(0, (1/fs) * bufferSize, 1/fs)  

freq1 = 250
freq2 = 10000
freqCutoff = 5000; # cutoff parameter 

wave1 = np.cos(2 * np.pi * freq1 * t)
wave2 = np.cos(2 * np.pi * freq2 * t)

combinedWave = wave1 + wave2
n = len(combinedWave) # replace with incoming audio wave 

plt.plot(combinedWave)
plt.show()

fft_vals = np.fft.rfft(combinedWave) # rfft optimizes for real-valued inputs (so all audio inputs) and cuts computation time, by only returning positive bins. better for this application
fft_freqs = np.fft.rfftfreq(n, 1/fs)

freqNum = len(fft_freqs)

rect = np.concatenate([np.ones(freqCutoff // freqNum), np.zeros(freqNum - freqCutoff // freqNum)]) # creation of rectangular filter
filteredFreq = np.abs(fft_vals) * rect

plt.semilogx(fft_freqs, filteredFreq) # typical visual eqs use a logarithmic scale because we perceive audio frquencies logarithmically (each jump in octave doubles frequency)
plt.show()

# default frequency bin ranges in hz: 20-60, 60-250, 250-500, 500-2000, 2000-6000, 6000-2000
# also fl studio eq's y axis ranges from -18 dB (about 1/8 of input voltage) to 18 dB (about 8x input voltage). as reference for y axis implementation

filteredSignal = np.fft.irfft(filteredFreq)
plt.plot(t, filteredSignal)
plt.show()

# TODO:
# figure out overlap-add stuff to prevent spectral leakage
# figure out y axis scaling (in dB)?
# implement division into different frequency bands and processing on each band individually 
# buffer stuff 
# meow 
