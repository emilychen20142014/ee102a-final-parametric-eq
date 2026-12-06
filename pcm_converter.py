import numpy as np
import matplotlib.pyplot as plt
import soundfile as sf
import sounddevice as sd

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


