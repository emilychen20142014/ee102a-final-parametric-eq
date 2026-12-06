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
pcm_data, sample_rate = sf.read("bong.mp3", dtype = "float32")
if pcm_data.ndim > 1:
     pcm_data = np.mean(pcm_data,axis=1) # downmix stereo/multichannel audio to mono by averaging channels (rip)

# for graphing amplitudes in time
# x axis in s (note: y axis = amplitude, int16)
bufferSize = len(pcm_data)
timeElapsed = np.arange(bufferSize) / sample_rate

# for graphing freqs
fft_magnitudes = np.abs(np.fft.rfft(pcm_data))
fft_og_freqs = np.fft.rfftfreq(bufferSize, 1/sample_rate)
fft_og_db = 20 * np.log10(fft_magnitudes + 676767e-67) # remember to add teeny val so log(0) doesnt happened!
fft_freqs = fft_og_freqs[1::20] # skip 0 Hz, plot every 20 pts to avoid lage
fft_db = fft_og_db[1::20] # same idea as above

# now, we split spectrum into our designated 6 bands (decided earlier in numpy_fft_test.py)
# 20-60, 60-250, 250-500, 500-2000, 2000-6000, 6000-2000
band_edges = np.array([20, 60, 250, 500, 2000, 6000, 20000]) # 20 Hz to 20 kHz
band_centers = np.sqrt(band_edges[:-1] * band_edges[1:]) # geometric mean (because this operating logarithmically like human hearingg)
gains = [0, 0, 0, 0, 0, 0] # default gain values for each band (no gain initially) - REMEMBER THAT ITS NOT MULTIPLYING ITS ADDING RAHHHHH (don't start w 1 otherwise will cause bugs)
band_avg_db = []
for low, high in zip(band_edges, band_edges[1:]): # so like current element = low, current element + 1 = high pairing
     band_avg_db.append(fft_db[(fft_freqs >= low) & (fft_freqs < high)].mean()) # average dB value for each band after selecting only freqs that fall within current freq pair (band)
band_avg_db = np.array(band_avg_db)

print(band_avg_db)

# create filder for each band w sos
# goal: peaking eq filter (specifically because it can boost/cut specific freq bands)
# unforch peaking eq band is 2nd order filter. a second order filter (biquad) is a filter
# that receives feedback on 2 most recent prev output and 2 most recent prev input
# more notes we took will be uploaded to readme but main idea is the more memory we use to
# finalize our output, more accurate/advantageous filter will be instead of just
# being single-direction slope
def peaking_sos(f0, gain_db, fs,q=1.41): # 1.41 ~= 1 octave
     A= 10**(gain_db/40)
     w0 = 2* np.pi*f0/fs
     alpha = np.sin(w0)/(2 * q)
     b = np.array([1+alpha*A, -2*np.cos(w0), 1-alpha*A])
     a = np.array([1+alpha/A, -2*np.cos(w0), 1-alpha/A])
     sos = np.concatenate([b/a[0], a/a[0]]) #smush tg, normalize by a0. this is the single row of sos matrix
     return sos

def build_sos(gains):
     sos = np.zeros((len(gains),6)) # 6 columns for each biquad filter
     for i,(f,g) in enumerate(zip(band_centers, gains)):
          sos[i] = peaking_sos(f,g,sample_rate) # creating 6x6 matrix sos to avoid having to do multiple iterations of same function call
          # smush all sos together into one big sos matrix (6x6) to be used in sosfilt function
     return sos
     

fig, ax = plt.subplots(figsize=(12,4)) # width, height

ax.semilogx(fft_freqs, fft_db, linewidth=0.5)
edited_line = ax.semilogx(fft_freqs, fft_db, linewidth=2)[0] # when user change vals

# create dragging lines for band to adjust gain
band_lines = []
for i, (lo,hi) in enumerate(zip(band_edges, band_edges[1:])):
     line = ax.plot([lo, hi], [band_avg_db[i], band_avg_db[i]], color='r', linewidth=2)[0]
     band_lines.append(line)

def redraw_lines(): # refreshly draw average gain mouse user adjusted lines
     for i, line in enumerate(band_lines):
          y= band_avg_db[i]+gains[i] # note: y is the y position of the line (average dB value for current band plus user-adjusted gain)
          line.set_ydata([y,y]) # new dB position for line for both left and right endpts
     h = sosfreqz(build_sos(gains), worN=fft_freqs, fs=sample_rate)[1] # build sos matrix

     edited_line.set_ydata(fft_db + 20*np.log10(np.abs(h)+676767e-67)) # add db equalizer curve onto spectrum (multiplying signals = adding db)
     fig.canvas.draw_idle() # refresh

# things with threading... for live audio as user edits freq bands
locked = threading.Lock() # only one thread can access code within locked at time
sos_matrix = build_sos(gains)
memory = np.zeros((len(band_centers),2)) # filter memory, track so no overwriting
position = 0 # where in song

# outdata: preallocated buffer for audio output, filled with zeros, provided by sounddevice lib
# input outdata is a bunch of 0s because we stuff it with filtered audio signal for current chunk
def audio_play(outdata, frames, time, status):
     global position
     global memory
     block = np.take(pcm_data, np.arange(position, position + frames), mode= "wrap") # loop @ end
     position = (position + frames) % bufferSize # position updater

     with locked: # see written notes about threading (this checks that only 1 thread can edit/access @ once)
          y,memory = sosfilt(sos_matrix, block, zi = memory)

     outdata[:,0]= np.clip(y,-1,1)

# ui/ux (mouse drags gain lines)
dragging = None # track index of current band being dragged (if there is one)
def on_press(event):
     global dragging
     if event.inaxes != ax or event.xdata == None or event.ydata == None: # mouse not in bounds (user clicking sum else?)
          return
     for i,(lo,hi) in enumerate(zip(band_edges, band_edges[1:])):
          if lo <= event.xdata <= hi: # mouse click is within current band
               dragging = i # see what index band user is dragging
     on_motion(event)

def on_motion(event):
     global sos_matrix
     if (dragging == None) or (event.ydata == None): # ignore mouse movement unless user holding mouse button on band bar
          return

     # calculate how far dB user dragged bar above/below natural avg baseline (band_avg_db)
     gains[dragging] = np.clip(event.ydata - band_avg_db[dragging],-20,20) # limit gain to |20| dB
     new_sos = build_sos(gains)
     with locked: # need lock here, otherwise half of sos array may be not updated
          sos_matrix = new_sos # updated filter based on gains
     redraw_lines() # new band height

def on_release(event):
     global dragging
     dragging = None

# ensure these fns actually happen when user clicks/drag/release
fig.canvas.mpl_connect('button_press_event', on_press)
fig.canvas.mpl_connect('motion_notify_event', on_motion)
fig.canvas.mpl_connect('button_release_event', on_release)

# @ everyone: blocksize can vary based on what we want (larger blocks more laggy but would allow each callback time to finish,
# smaller blocks: less latency)
with sd.OutputStream(channels=1, samplerate = sample_rate, blocksize = 1024, dtype = "float32",callback = audio_play):
     plt.show()

#mono (1 channeL) audio atp
"""ax.plot(fft_freqs,fft_db,linewidth=0.5)


# note: if reading raw pcm file, need to specify dtype, and samplerate
sd.play(pcm_data,samplerate=sample_rate)

plt.xlim(0,20000) # o to 20kHz
plt.show(block=False)
plt.pause(5)

sd.wait()
plt.show()"""


