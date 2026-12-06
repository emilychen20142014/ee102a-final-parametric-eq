import numpy as np
import matplotlib.pyplot as plt
import soundfile as sf
import sounddevice as sd

import threading # like parallel processing, except cmds not happening at exact same time
# although things can run int he background

# sosfilt: apply digital audio filter using second-order sections (sos)
# SOS: in a singular comment, SOS (second order sections) breaks down complex, high-order filteres into 4 back to back 2nd-order filters (chained)
# tldr: if we don't use SOS, numerical instability caused by small precision errors cause big miscalculations (blow up) in high-order filters
# sosfreqz: compute filter freq response curve w SOS
from scipy.signal import sosfilt, sosfreqz

# read(filename, datatype) supports mp3, wav, etc.
# identifies sample_rate by reading sample rate encoded within file header
# note: if reading raw .pcm file, need to manually encode dtype since pcm doesn't have file header
# pcm_data stored in numpy.ndarray type (1D array of int16 vals, if we don't specify
# int16, then we would normalize float64 b/w -1, 1)
pcm_data, sample_rate = sf.read("body2body.mp3", dtype = "float32")
if pcm_data.ndim > 1:
     pcm_data = np.mean(pcm_data,axis=1) # downmix stereo/multichannel audio to mono by averaging channels (rip)

# for graphing amplitudes in time
# x axis in s (note: y axis = amplitude, int16)
bufferSize = len(pcm_data)
timeElapsed = np.arange(bufferSize) / sample_rate

# for graphing freqs
fft_magnitudes = np.abs(np.fft.rfft(pcm_data))
fft_freqs = np.fft.rfftfreq(bufferSize, 1/sample_rate)
fft_db = 20 * np.log10(fft_magnitudes + 676767e-67) # remember to add teeny val so log(0) doesnt happened!

# now, we split spectrum into our designated 6 bands (decided earlier in numpy_fft_test.py)
# 20-60, 60-250, 250-500, 500-2000, 2000-6000, 6000-2000
band_edges = np.array([20, 60, 250, 500, 2000, 6000, 20000]) # 20 Hz to 20 kHz
band_centers = np.sqrt(band_edges[:-1] * band_edges[1:]) # geometric mean (because this operating logarithmically like human hearingg)
gains = [1, 1, 1, 1, 1, 1] # default gain values for each band (no gain initially)
band_avg_db = []
for low, high in zip(band_edges, band_edges[1:]): # so like current element = low, current element + 1 = high pairing
     band_avg_db.append(np.array([fft_db[(fft_freqs >= low) & (fft_freqs < high)].mean()])) # average dB value for each band after selecting only freqs that fall within current freq pair (band)

print(band_avg_db)

plt.figure(figsize=(12,4)) # width, height

#mono (1 channeL) audio
plt.plot(fft_freqs,fft_db,linewidth=0.5)

# note: if reading raw pcm file, need to specify dtype, and samplerate
sd.play(pcm_data,samplerate=sample_rate)

plt.xlim(0,20000) # o to 20kHz
plt.show(block=False)
plt.pause(5)

sd.wait()
plt.show()


