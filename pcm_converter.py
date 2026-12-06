import numpy as np
import matplotlib.pyplot as plt
import soundfile as sf
import sounddevice as sd

# read(filename, datatype) supports mp3, wav, etc.
# identifies sample_rate by reading sample rate encoded within file header
# note: if reading raw .pcm file, need to manually encode dtype since pcm doesn't have file header
# pcm_data stored in numpy.ndarray type (1D array of int16 vals, if we don't specify
# int16, then we would normalize float64 b/w -1, 1)
pcm_data, sample_rate = sf.read("body2body.mp3", dtype = "int16")

# x axis in s (note: y axis = amplitude, int16)
bufferSize = len(pcm_data)
timeElapsed = np.arange(bufferSize) / sample_rate

plt.figure(figsize=(12,4)) # width, height

#mono (1 channeL) audio
if pcm_data.ndim == 1:
     plt.plot(timeElapsed,pcm_data,linewidth=0.5)
else:
     # stereo (2+ channel) audio AKA bong audio
     names = ["left", "right"]
     for ch in range(pcm_data.shape[1]): # note: pcm_data.shape = (num_frames, num_channels)
         name = names[ch] if ch < len(names) else f"channel {ch+1}" # use left/right if 2 channels, or just name channels by number
         plt.plot(timeElapsed,pcm_data[:,ch],linewidth=0.5,label = name)
     plt.legend()

# note: if reading raw pcm file, need to specify dtype, and samplerate
sd.play(pcm_data,samplerate=sample_rate)

plt.show()

sd.stop()
