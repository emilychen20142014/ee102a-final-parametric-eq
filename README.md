setup:

1 install numpy & matplotlib
pip3 install numpy
pip3 install matplotlib

2 install soundfile by creating venv
python3 -m venv path
source path/bin/activate # assuming you are staying in same folder
python3 -m pip install soundfile

3 install sounddevice
pip install sounddevice numpy

extra:
tool to convert mp4a/aac to mp3:
ffmpeg