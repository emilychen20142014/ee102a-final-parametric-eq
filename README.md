# EE102a Final Project Report

**Group:** Emily Chen, Angelina Kim, Grace Sun

## Overview

For our final project, we implemented a graphic equalizer for audio in Python. An equalizer lets you manipulate the gain of specific frequency bands of audio independently from each other; we thought this would be a good fit for a final project because it deals with sampling and processing data within the frequency domain. Our final project takes audio input and displays its waveform, and plots it in the frequency domain on a logarithmic scale. The user can drag a bar up and down among one of six determined frequency bands (designed to divide into general sections of human hearing).

## Image

<img width="696" height="409" alt="Screenshot 2026-12-07 at 8 41 11 AM" src="https://github.com/user-attachments/assets/1db8a87c-7670-40d8-b469-90185fb96df5" />


## Video Demo

- [BTS "Body to Body" song](https://github.com/emilychen20142014/ee102a-final-parametric-eq/blob/main/body2body.mov)
- [Lion King "Circle of Life" song](https://github.com/emilychen20142014/ee102a-final-parametric-eq/blob/main/circleoflife.mov)

If you would like to run this locally, instructions (in addition to `requirements.txt`) are located in our [GitHub](https://github.com/emilychen20142014/ee102a-final-parametric-eq), which has all of our work (programs, mp3 files, etc.) for this project.

## Implementation

This project includes many details, but for brevity, we summarize key components of the project, which consist of the following:

### PCM Conversion / Audio Loading

As audio is processed, we set datatype equal to float32 (which we found worked for most audio files, and changed if
there were discrepancies). We normalized these values to be within [-1,1]. This data setup allowe dus to avoid overflow when boosting bands (also the `sounddevice` library lieks this). To avoid multichannel conflicts, we average all channels present within the PCM data to one mono channel, which is what we perform analysis on for the rest of the project. We selected PCM because PCM data is raw and unedited, unlike MP3 files which can throw away certain frequencies/details in the process. We calculate bufferSize by analyzing the length of pcm_data.

Most relevant to the class was calculating the FFT, which we delve deeper on within the "Course Connections" section of this report.

### Peaking EQ Biquad Filter

Originally, we werne't planning on using this filter, but realized that it had the following benefits:
- It boosts frequency around center frequency while leaving rest of spectrum unchanged
- Gain, center frequency, and width (Q) can be decided indepedently
- Easy to compute & stable while still incoporating two most recent inputs/outputs
- Each band uses 1 peaking filter at geometric mean of band (human hearing is logarithmic, so this was good)

For further explanations on Peaking EQ Biquad, please see `SOS Building` section below, corresponding images at the bottom of the report, and our list of sources (there was a programmer named Alex P who had a hallucinogenic website on designing Peaking EQ filters! Very cool).

### SOS Building

We combine 6 biquad filters into 1 second-order section (SOS) matrix with one row per band, 6 coeffs / row ([b0,b1,b2,a0,a1,a2]). Then, we apply the handy `scipy.signal.sosfilt` to run audio through each section in series.

If we used 6 single high-order filters, `things would explode and that would be bad` (in other words, rounding errors would rapidly increase in magnitude and significantly affect our final result after each filter is applied). Hence, we opted to combine all filters into second-order to keep overall filter stable.

Through this we realized that as audio gain processed, changes may be applied actively only when SOS filter partially updated. Hence, we determined that we would need to build the full matrix, then swap it into the audio processing thread all after full matrix was completed.

### Threading

This was really interesting! We ended up not using in final version, but learned how to maintain 2 tasks at once (playing audio while plot stayed responsive to user input). The program still does several things at once:
- Sounddevice output stream calls `audio_play` about every ~1024 samples
- UI event loop for user mouse interface

Instead of using threads/locks, we switched to communicating through shared variables. This is seen more within our code, one big example is we keep the sos_matrix complete by having audio callback read sos_matrix at the start of each block.

### UI/UX

We implemented various types of UI/UX for the user to interact with the audio including:
- EQ bars: user can drag each set band bar up/down on spectrum domain to increase/decrease gain of frequency band
- User sees live spectrum being affected with EQ applied
- x-axis is logarithmic (20Hz-20kHz), y-axis scales automatically so room is left above and below each gain bar
- Slider below plot allows user to identify current song waveform "envelope" (min/max amplitude of chunks in time domain), allows user to traverse t/o song, current / total time updates t/o display
- Pause/Resume buttons
- Load audio button to select new mp3 file

## Course Connections

Finally, we wanted to include a section covering course-related components to highlight the relevance of our project to the awesome ideas we've covered in 102A 🤩

Specifically, we calculated magnitudes of frequency by taking the Real Fast Fourier Transform (RFFT) function (rfftfreq, which indicates both amplitude and corresponding frequency). Based on even and odd sizes of current bin indices, we see if we should add one more additional bin right at Nyquist frequency. In addition, we double magnitude to account for negative frequency. We decided to have this project in terms of dB because that's more similar to how humans hear pitch, and we'd be able to simply add gain instead of multiplying, as within the logarithmic syntax. After calculating the frequency domain, we interpolate frequency domain data because currently, FFT bins are linearly spaced and points calculated with fft_freqs are logarithmically spaced; hence, we need to align frequencies with FFT bins (through piecewise linear interpolation, which draws straight line between two nearest bins in needed dB space and estimating value). Then, after identifying local frequencies, we calculate average dB for each each band, which is where we put the "line" for each frequency band in our final UI.

---
Thank you for an amazing quarter! For any questions, please email emxchen@stanford.edu, grace.sun2@stanford.edu, and akim29@stanford.edu. Go Fourier Transforms & EE102A!

Links we used for inspo<br>
https://webaudio.github.io/Audio-EQ-Cookbook/audio-eq-cookbook.html<br>
https://ccrma.stanford.edu/~jos/filters/Peaking_Equalizers.html<br>
this guy was funny but unironically really really helpful for calculating peaking eq: https://atparisi.com/html/peakingEQFilter.html<br>
https://github.com/alex-parisi/biquad-filters/blob/main/python/src/biquads/filters/biquad.py<br>
https://docs.python.org/3/library/threading.html<br>
https://python-sounddevice.readthedocs.io/en/latest/api/streams.html#sounddevice.OutputStream<br>

notes for concepts we used t/o project:<br>

### Peaking EQ
<img width="780" height="980" alt="image" src="https://github.com/user-attachments/assets/81cf2d0c-0a8d-431d-a3cc-0fd50c355ac9" />

### SOS
<img width="761" height="1055" alt="image" src="https://github.com/user-attachments/assets/c0760fd7-049c-49db-a63d-7789de700da4" />

### Threading
<img width="808" height="909" alt="image" src="https://github.com/user-attachments/assets/177f93bb-be70-461f-b0cb-565dae4e2e76" />
<img width="824" height="549" alt="image" src="https://github.com/user-attachments/assets/39d68df6-0fc7-46e8-938b-36926bc4ddcc" />





