# Generate reproducible original speech tracks; no API keys or paid services.
import pathlib, subprocess, tempfile, json
NARRATION = json.loads("[[\"In twenty twenty-six, I built with what I had. One Android phone, curiosity, and a little help from AI. This is my journey.\",\"साल दो हजार छब्बीस में मैंने उपलब्ध साधनों से शुरुआत की। एक एंड्रॉयड फोन, जिज्ञासा और ए आई की मदद। यह मेरी यात्रा है।\"],[\"With Arctis, I explored how ideas become systems. Building meant testing, reviewing, and getting the details right.\",\"आर्कटिस के साथ मैंने विचारों को सिस्टम में बदलने का प्रयास किया। निर्माण का मतलब था जाँच, समीक्षा और छोटी बातों को सही करना।\"],[\"GullyArc brought familiar Indian street games into a digital prototype. A piece of home, reimagined through code.\",\"गली आर्क ने भारतीय गली के खेलों को एक डिजिटल प्रोटोटाइप में बदला। कोड के माध्यम से अपने घर की एक झलक।\"],[\"The Comfort Table explored a different kind of creativity: food, memory, and the stories we share.\",\"द कम्फर्ट टेबल में रचनात्मकता का एक अलग रूप था। भोजन, यादें और वे कहानियाँ जो हम साझा करते हैं।\"],[\"Not every experiment worked. But each one left something to learn. One phone. One year. No limits. Hello, twenty twenty-seven.\",\"हर प्रयोग सफल नहीं हुआ। लेकिन हर प्रयास ने कुछ सिखाया। एक फोन। एक साल। कोई सीमा नहीं। स्वागत है, दो हजार सत्ताईस।\"]]")
# Kokoro-82M (Apache-2.0): https://huggingface.co/hexgrad/Kokoro-82M
# CPU-only synthesis during CI. eSpeak is used for phonemes, not the audible voice.
import sys, os
# Use a clean Python 3.12 environment and explicitly install every direct dependency.
if os.environ.get("NARRATION_VENV") != "1":
    with tempfile.TemporaryDirectory(prefix="neural-tts-") as venv:
        subprocess.run(["python3.12","-m","venv",venv],check=True)
        python=str(pathlib.Path(venv)/"bin/python")
        subprocess.run([python,"-m","pip","install","--disable-pip-version-check","numpy==1.26.4","soundfile==0.13.1"],check=True)
        subprocess.run([python,"-m","pip","install","--disable-pip-version-check","--index-url","https://download.pytorch.org/whl/cpu","torch==2.6.0"],check=True)
        subprocess.run([python,"-m","pip","install","--disable-pip-version-check","kokoro==0.9.4","numpy==1.26.4","soundfile==0.13.1"],check=True)
        subprocess.run([python,"-m","pip","check"],check=True)
        subprocess.run([python,"-c","import numpy, soundfile, torch, kokoro; print('NEURAL_DEPENDENCIES_OK',numpy.__version__,torch.__version__)"],check=True)
        subprocess.run([python,str(pathlib.Path(__file__).resolve())],env={**os.environ,"NARRATION_VENV":"1"},check=True)
    sys.exit(0)
import numpy as np
import soundfile as sf
import torch
from kokoro import KPipeline
torch.set_num_threads(2)
pipes={"en":KPipeline(lang_code="a",repo_id="hexgrad/Kokoro-82M",device="cpu"),"hi":KPipeline(lang_code="h",repo_id="hexgrad/Kokoro-82M",device="cpu")}
voices={"en":"am_michael","hi":"hm_omega"}
out=pathlib.Path("assets/narration")
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as temp:
    for index, scene in enumerate(NARRATION,1):
        for language,text in zip(("en","hi"),scene):
            target=pathlib.Path(temp)/f"{language}-{index}.mp3"
            wav=pathlib.Path(temp)/f"{language}-{index}.wav"
            chunks=[]
            for _,_,audio in pipes[language](text,voice=voices[language],speed=0.94):
                if audio is not None:
                    chunks.extend([audio.detach().cpu().numpy(),np.zeros(2400,dtype=np.float32)])
            assert chunks
            samples=np.concatenate(chunks)
            assert np.isfinite(samples).all() and np.max(np.abs(samples))>0.01
            sf.write(wav,samples,24000,subtype="PCM_16")
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(wav),"-af","highpass=f=65,loudnorm=I=-18:TP=-2:LRA=7,apad=pad_dur=0.25","-ar","24000","-ac","1","-codec:a","libmp3lame","-b:a","96k",str(target)],check=True)
            duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(target)]))
            assert 2<duration<45 and target.stat().st_size>1000
            print("NEURAL_AUDIO_GENERATED",target.name,voices[language],duration,target.stat().st_size,flush=True)
    for f in pathlib.Path(temp).glob("*.mp3"):
        (out/f.name).write_bytes(f.read_bytes())
