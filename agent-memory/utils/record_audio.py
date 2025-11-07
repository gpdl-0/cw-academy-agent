import pyaudio
import wave
import time
from datetime import datetime
from typing import Optional
# Modules 'sys' & 'select' are no more used in this logic
# import sys 
# import select

def record_audio() -> Optional[str]:
    """Records audio from microphone when user presses Enter and stops when Enter is pressed again.
    
    Returns:
        str: Path to the saved WAV file, or None if recording failed
    """
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 44100
    
    audio = pyaudio.PyAudio()
    frames = []
    recording = False
    
    def callback(in_data, frame_count, time_info, status):
        if recording:
            frames.append(in_data)
        return (in_data, pyaudio.paContinue)
    
    try:
        stream = audio.open(
            format=FORMAT,
            channels=CHANNELS, 
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK,
            stream_callback=callback
        )
        
        stream.start_stream()
        print("Press Enter to start recording, press Enter again to stop...")
        # This block is modified because I was having problems using W11 : 
        #   if select.select([sys.stdin], [], [], 0.1)[0]:
        #   OSError: [WinError 10038] An operation was attempted on something that is not a socket"

        # My solution using Gemini:
        # 1 Wait (blocking) for 1st 'enter'
        input()
        # 'recording' flag
        recording = True
        print("Recording...")
        
        # 2 Wait (blocking) for 2nd 'enter'
        input()
        
        # 3 Stp recording
        # The flag 'recording' changes
        recording = False # optional but best practice
        # Stop strem here        
        stream.stop_stream()
        stream.close()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"recording_{timestamp}.wav"
        
        with wave.open(filename, 'wb') as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(audio.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(b''.join(frames))
            
        return filename
        
    finally:
        audio.terminate()
        
    return None