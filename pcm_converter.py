import sys
import numpy as np
import matplotlib
matplotlib.use("QtAgg")

import matplotlib.pyplot as plt
import soundfile as sf
import sounddevice as sd

from PyQt6.QtWidgets import QApplication, QFileDialog
from matplotlib.widgets import Button, Slider

import os

import threading # like parallel processing, except cmds not happening at exact same time
# although things can run int he background

# sosfilt: apply digital audio filter using second-order sections (sos)
# SOS: in a singular comment, SOS (second order sections) breaks down complex, high-order filteres into 4 back to back 2nd-order filters (chained)
# tldr: if we don't use SOS, numerical instability caused by small precision errors cause big miscalculations (blow up) in high-order filters
# sosfreqz: compute filter freq response curve w SOS
from scipy.signal import sosfilt, sosfreqz

# now, we split spectrum into our designated 6 bands (decided earlier in numpy_fft_test.py)
# 20-60, 60-250, 250-500, 500-2000, 2000-6000, 6000-2000
band_edges = np.array([20, 60, 250, 500, 2000, 6000, 20000]) # 20 Hz to 20 kHz
band_centers = np.sqrt(band_edges[:-1] * band_edges[1:]) # geometric mean (because this operating logarithmically like human hearingg)
gains = [0, 0, 0, 0, 0, 0] # default gain values for each band (no gain initially) - REMEMBER THAT ITS NOT MULTIPLYING ITS ADDING RAHHHHH (don't start w 1 otherwise will cause bugs)

app = QApplication.instance()

if app is None:
     app = QApplication(sys.argv)

def load_audio(audio_file):
     global pcm_data, sample_rate, bufferSize
     global fft_freqs, fft_db, band_avg_db

     # read(filename, datatype) supports mp3, wav, etc.
     # identifies sample_rate by reading sample rate encoded within file header
     # note: if reading raw .pcm file, need to manually encode dtype since pcm doesn't have file header
     # pcm_data stored in numpy.ndarray type (1D array of int16 vals, if we don't specify
     # int16, then we would normalize float64 b/w -1, 1)
     pcm_data, sample_rate = sf.read(audio_file, dtype = "float32")

     if pcm_data.ndim > 1:
          pcm_data = np.mean(pcm_data,axis=1) # downmix stereo/multichannel audio to mono by averaging channels (rip)

     # for graphing amplitudes in time
     # x axis in s (note: y axis = amplitude, int16)
     bufferSize = len(pcm_data)

     # calculate FFT
     fft_magnitudes = np.abs(np.fft.rfft(pcm_data)) / bufferSize # div by bufferSize (total number of samples) to normalize FFT
     # double the magnitudes to account for the negative-frequency components, skip DC (index 0)
     if bufferSize % 2 == 0:
          fft_magnitudes[1:-1] *= 2 # even sample count --> FFT bin exists exactly at the Nyquist frequency, so skip last bin too
     else:
          fft_magnitudes[1:] *= 2 # odd sample count --> no FFT bin exists exactly at the Nyquist frequency
     fft_og_freqs = np.fft.rfftfreq(bufferSize, 1/sample_rate)
     fft_og_db = 20 * np.log10(np.maximum(fft_magnitudes, 1e-10)) # convert linear amplitude magnitudes into dB
     # generate 2048 logarithmically spaced frequency points, more frequency resolution at lower frequencies
     fft_freqs = np.geomspace(20, min(20000, sample_rate / 2), 2048)
     fft_db = np.interp(fft_freqs, fft_og_freqs, fft_og_db) # interpolate FFT magnitudes at those frequencies

     band_avg_db = [] # calculate average dB for each band
     for low, high in zip(band_edges, band_edges[1:]): # so like current element = low, current element + 1 = high pairing
          band_avg_db.append(fft_db[(fft_freqs >= low) & (fft_freqs < high)].mean()) # average dB value for each band after selecting only freqs that fall within current freq pair (band)
     band_avg_db = np.array(band_avg_db)

# Load initial audio file
audio_file = sys.argv[1] if len(sys.argv) > 1 else "bong.mp3"
load_audio(audio_file)

# create filder for each band w sos
# goal: peaking eq filter (specifically because it can boost/cut specific freq bands)
# unforch peaking eq band is 2nd order filter. a second order filter (biquad) is a filter
# that receives feedback on 2 most recent prev output and 2 most recent prev input
# more notes we took will be uploaded to readme but main idea is the more memory we use to
# finalize our output, more accurate/advantageous filter will be instead of just
# being single-direction slope
def peaking_sos(f0, gain_db, fs,q=1.4): # 1.4 = one octave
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

fig, ax = plt.subplots(figsize=(12,7)) # width, height

def update_y_axis():
     # leave at least 60 dB of space above and below the EQ bars
     upper = max(np.max(fft_db), np.max(band_avg_db) + 60)
     lower = min(np.min(fft_db), np.min(band_avg_db) - 60)
     upper = np.ceil(upper / 10) * 10 + 10 # round limits
     lower = np.floor(lower / 10) * 10 - 10

     ax.set_ylim(lower, upper)

original_line = ax.semilogx(fft_freqs, fft_db, linewidth=0.5)[0]
edited_line = ax.semilogx(fft_freqs, fft_db, linewidth=2)[0] # when user change vals

ax.set_title(os.path.basename(audio_file))

ax.set_xlabel("Frequency (Hz)")
ax.set_ylabel("Magnitude (dB)")

ax.set_xlim(20, 20000)

ax.set_xticks([20, 60, 250, 500, 2000, 6000, 20000])
ax.set_xticklabels(["20", "60", "250", "500", "2k", "6k", "20k"])

ax.grid(True, which="major", alpha=0.25)

# create dragging lines for band to adjust gain
band_lines = []
band_labels = []

for i, (lo,hi) in enumerate(zip(band_edges, band_edges[1:])):
     y = band_avg_db[i]
     
     line = ax.plot([lo, hi], [band_avg_db[i], band_avg_db[i]], color='r', linewidth=2)[0]
     band_lines.append(line)

     label = ax.text(
          band_centers[i], y + 3,
          "0.0 dB",
          ha="center",
          va="bottom",
          color="red",
          fontsize=10
     )
     band_labels.append(label)

update_y_axis() 

def redraw_lines(): 
     global sos_matrix

     for i, line in enumerate(band_lines):
          y = band_avg_db[i]+gains[i] # note: y is the y position of the line (average dB value for current band plus user-adjusted gain)
          line.set_ydata([y,y]) # new dB position for line for both left and right endpts

          # Update gain label position and value
          band_labels[i].set_y(y + 3)
          band_labels[i].set_text(f"{gains[i]:+.1f} dB")

     h = sosfreqz(sos_matrix, worN=fft_freqs, fs=sample_rate)[1] # build sos matrix

     edited_line.set_ydata(fft_db + 20 * np.log10(np.maximum(np.abs(h), 1e-10))) # add db equalizer curve onto spectrum (multiplying signals = adding db)
     fig.canvas.draw_idle() # refresh

# things with threading... for live audio as user edits freq bands
locked = threading.Lock() # only one thread can access code within locked at time
sos_matrix = build_sos(gains)
memory = np.zeros((len(band_centers),2)) # filter memory, track so no overwriting

# cursor for time
position = 0 # where in song
paused = False # whether audio playback is paused
seeking = False  # whether user is dragging the timeline
updating_slider = False # prevent automatic slider updates from triggering seeking
pending_seek = None   # requested playback position for audio callback

# outdata: preallocated buffer for audio output, filled with zeros, provided by sounddevice lib
# input outdata is a bunch of 0s because we stuff it with filtered audio signal for current chunk
def audio_play(outdata, frames, time, status):
     global position, memory, pending_seek

     if status.output_underflow:
          print("Audio buffer underflow")

     # apply requested seek at the beginning of an audio block
     if pending_seek is not None:
          position = pending_seek
          pending_seek = None

          # reset filter memory because previous samples are no longer relevant
          memory = np.zeros((len(band_centers), 2))

     # output silence when paused without advancing playback position
     if paused or seeking:
          outdata.fill(0)
          return

     # extract next block of PCM samples
     block = np.take(pcm_data, np.arange(position, position + frames), mode= "wrap") # loop @ end
     position = (position + frames) % bufferSize # position updater

     current_sos = sos_matrix

     # apply filters and preserve filter memory between blocks
     y, memory = sosfilt(current_sos, block, zi = memory)

     y = y * 0.25
     outdata[:,0]= np.clip(y,-1,1)

# function that allows you to start a new stream whenever you want
def start_stream():
     new_stream = sd.OutputStream(channels=1, samplerate=sample_rate, blocksize=1024, latency=0.05, dtype="float32", callback=audio_play)

     new_stream.start()
     return new_stream

# ui/ux (mouse drags gain lines)
dragging = None # track index of current band being dragged (if there is one)
def on_press(event):
     global dragging, seeking

     # check is user clicked the playback timeline
     if event.inaxes == slider_ax:
          seeking = True
          return

     if event.inaxes != ax or event.xdata == None or event.ydata == None: # mouse not in bounds (user clicking sum else?)
          return
     
     for i,(lo,hi) in enumerate(zip(band_edges, band_edges[1:])):
          if lo <= event.xdata <= hi: # mouse click is within current band
               dragging = i # see what index band user is dragging
     on_motion(event)

def on_motion(event):
     global sos_matrix

     # ignore movement outside the frequency graph or when not dragging
     if dragging is None or event.ydata is None or event.inaxes != ax:
          return

     # calculate how far dB user dragged bar above/below natural avg baseline (band_avg_db)
     gains[dragging] = np.clip(event.ydata - band_avg_db[dragging],-40,40) # limit gain to |40| dB
     sos_matrix = build_sos(gains)
     redraw_lines() # new band height

def on_release(event):
     global dragging, seeking
     dragging = None
     seeking = False

def on_pause(event):
     global paused
     paused = True

def on_resume(event):
     global paused
     paused = False

def on_seek(value):
     global pending_seek

     if updating_slider:
          return

     # Convert selected time (seconds) into PCM sample index
     pending_seek = int(np.clip(value * sample_rate, 0, bufferSize - 1))


def format_time(seconds):
     minutes = int(seconds // 60)
     seconds = int(seconds % 60)
     return f"{minutes}:{seconds:02d}"

def update_playback():
     global updating_slider

     # avoid unnecessary redraws while paused, seeking, or dragging EQ
     if paused or seeking or pending_seek is not None or dragging is not None: return

     playback_slider.drawon = False # prevent slider from independently requesting a redraw

     # convert current sample index into playback time in seconds and update slider
     current_time = position / sample_rate
     duration = bufferSize / sample_rate
     updating_slider = True
     playback_slider.set_val(current_time)
     updating_slider = False
     playback_slider.drawon = True
     time_text.set_text(f"{format_time(current_time)} / {format_time(duration)}")
     fig.canvas.draw_idle()

def on_load(event):
     global stream, audio_file
     global position, memory, sos_matrix, dragging
     global paused, seeking, pending_seek, updating_slider
     global waveform

     # open file selection window
     filename, _ = QFileDialog.getOpenFileName(None, "Select an MP3 file", "", "MP3 files (*.mp3)")

     if not filename:
          return

     stream.stop()
     stream.close()

     # load new audio and calculate FFT
     audio_file = filename
     load_audio(audio_file)

     update_y_axis()

     # reset playback position
     position = 0
     dragging = None

     # reset playback state for new audio
     paused = False
     seeking = False
     pending_seek = None

     # update timeline to match duration of new audio file
     duration = bufferSize / sample_rate
     updating_slider = True
     playback_slider.valmax = duration
     playback_slider.ax.set_xlim(0, duration)
     playback_slider.set_val(0)

     updating_slider = False
     time_text.set_text(f"0:00 / {format_time(duration)}")

     # remove the previous audio waveform
     waveform.remove()

     # calculate waveform envelope for the new audio
     chunk_size = max(1, bufferSize // 2000)
     indices = np.arange(0, bufferSize, chunk_size)
     wave_min = np.minimum.reduceat(pcm_data, indices)
     wave_max = np.maximum.reduceat(pcm_data, indices)
     wave_time = indices / sample_rate

     # plot the new waveform
     waveform = slider_ax.fill_between( wave_time, 0.5 + 0.45 * wave_min, 0.5 + 0.45 * wave_max, color="steelblue", alpha=0.7, linewidth=0, zorder=2)

     # Reset all EQ gains
     gains[:] = [0] * len(band_centers)
     sos_matrix = build_sos(gains) # filter coefficients
     memory = np.zeros((len(sos_matrix), 2))
     original_line.set_data(fft_freqs, fft_db) # update frequency spectra
     ax.set_title(os.path.basename(audio_file))

     redraw_lines() # Update band lines
     stream = start_stream()  # start playing new audio

# slider
fig.subplots_adjust(bottom=0.35)
slider_ax = fig.add_axes([0.12, 0.15, 0.76, 0.10])
playback_slider = Slider(slider_ax, "Playback", valmin=0, valmax=bufferSize / sample_rate, valinit=0, track_color="none", facecolor="steelblue", handle_style={"facecolor": "red", "size": 6})
playback_slider.poly.set_alpha(0.15) # the played portion of the slider is translucent
playback_slider.on_changed(on_seek)
playback_slider.valtext.set_visible(False) # hide slider value

# show audio in time domain for visualization
num_points = 2000
chunk_size = max(1, bufferSize // num_points)

# calculate min and max amplitude in each segment
wave_min = np.minimum.reduceat(pcm_data, np.arange(0, bufferSize, chunk_size))
wave_max = np.maximum.reduceat(pcm_data, np.arange(0, bufferSize, chunk_size))
wave_time = np.arange(0, bufferSize, chunk_size) / sample_rate

# map PCM amplitude to slider coordinates
waveform = slider_ax.fill_between(wave_time, 0.5 + 0.45 * wave_min, 0.5 + 0.45 * wave_max, color="steelblue", alpha=0.7, linewidth=0, zorder=2)
slider_ax.set_ylim(0, 1)
playback_slider.vline.set_color("red")
playback_slider.vline.set_linewidth(1.5)
playback_slider.vline.set_zorder(5)
time_text = fig.text(0.50, 0.11, f"0:00 / {format_time(bufferSize / sample_rate)}", ha="center")

# ensure these fns actually happen when user clicks/drag/release
fig.canvas.mpl_connect('button_press_event', on_press)
fig.canvas.mpl_connect('motion_notify_event', on_motion)
fig.canvas.mpl_connect('button_release_event', on_release)

# ui/ux: pause button
pause_ax = fig.add_axes([0.12, 0.025, 0.13, 0.06])
pause_button = Button(pause_ax, "Pause")
pause_button.on_clicked(on_pause)

# ui/ux: resume button
resume_ax = fig.add_axes([0.27, 0.025, 0.13, 0.06])
resume_button = Button(resume_ax, "Resume")
resume_button.on_clicked(on_resume)

# ui/ux: load audio button
button_ax = fig.add_axes([0.78, 0.05, 0.17, 0.08])
load_button = Button(button_ax, "Load Audio")
load_button.on_clicked(on_load) # connect to callback fn

# ui/ux: update playback cursor approximately 10 times per second
playback_timer = fig.canvas.new_timer(interval=200)
playback_timer.add_callback(update_playback)
playback_timer.start()

# @ everyone: blocksize can vary based on what we want (larger blocks more laggy but would allow each callback time to finish,
# smaller blocks: less latency)
stream = start_stream()

try:
     plt.show()
finally:
     stream.stop()
     stream.close() # ensures that the audio stream is closed when the user exits
#mono (1 channeL) audio atp
"""ax.plot(fft_freqs,fft_db,linewidth=0.5)


# note: if reading raw pcm file, need to specify dtype, and samplerate
sd.play(pcm_data,samplerate=sample_rate)

plt.xlim(0,20000) # o to 20kHz
plt.show(block=False)
plt.pause(5)

sd.wait()
plt.show()"""
