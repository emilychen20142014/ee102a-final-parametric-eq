setup:<br>
<br>

1 install numpy & matplotlib<br>
pip3 install numpy<br>
pip3 install matplotlib<br>

2 install soundfile by creating venv<br>
python3 -m venv path<br>
source path/bin/activate # assuming you are staying in same folder<br>
python3 -m pip install soundfile<br>
<br>
3 install sounddevice<br>
pip install sounddevice numpy<br>
<br>
extra:<br>
tool to convert mp4a/aac to mp3:<br>
ffmpeg<br>
to test longer songs (be warned, it does get really fricking slow): body2body.mp3 works, aac ver is not it<br>

some links we used for inspo<br>
https://webaudio.github.io/Audio-EQ-Cookbook/audio-eq-cookbook.html<br>
https://ccrma.stanford.edu/~jos/filters/Peaking_Equalizers.html<br>
this guy was funny but unironically helpful: https://atparisi.com/html/peakingEQFilter.html<br>
https://github.com/alex-parisi/biquad-filters/blob/main/python/src/biquads/filters/biquad.py<br>
https://docs.python.org/3/library/threading.html<br>
https://python-sounddevice.readthedocs.io/en/latest/api/streams.html#sounddevice.OutputStream<br>

notes for concepts we used t/o project:<br>
will add
