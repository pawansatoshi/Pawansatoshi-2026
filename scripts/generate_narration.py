# Generate reproducible original speech tracks; no API keys or paid services.
import pathlib, subprocess, tempfile, json
NARRATION = json.loads("[[\"In twenty twenty-six, I built with what I had. One Android phone, curiosity, and a little help from AI. This is my journey.\",\"साल दो हजार छब्बीस में मैंने उपलब्ध साधनों से शुरुआत की। एक एंड्रॉयड फोन, जिज्ञासा और ए आई की मदद। यह मेरी यात्रा है।\"],[\"With Arctis, I explored how ideas become systems. Building meant testing, reviewing, and getting the details right.\",\"आर्कटिस के साथ मैंने विचारों को सिस्टम में बदलने का प्रयास किया। निर्माण का मतलब था जाँच, समीक्षा और छोटी बातों को सही करना।\"],[\"GullyArc brought familiar Indian street games into a digital prototype. A piece of home, reimagined through code.\",\"गली आर्क ने भारतीय गली के खेलों को एक डिजिटल प्रोटोटाइप में बदला। कोड के माध्यम से अपने घर की एक झलक।\"],[\"The Comfort Table explored a different kind of creativity: food, memory, and the stories we share.\",\"द कम्फर्ट टेबल में रचनात्मकता का एक अलग रूप था। भोजन, यादें और वे कहानियाँ जो हम साझा करते हैं।\"],[\"Not every experiment worked. But each one left something to learn. One phone. One year. No limits. Hello, twenty twenty-seven.\",\"हर प्रयोग सफल नहीं हुआ। लेकिन हर प्रयास ने कुछ सिखाया। एक फोन। एक साल। कोई सीमा नहीं। स्वागत है, दो हजार सत्ताईस।\"]]")
out = pathlib.Path("assets/narration")
out.mkdir(parents=True,exist_ok=True)
for index, scene in enumerate(NARRATION,1):
    for language, text in zip(("en","hi"),scene):
        target=out/f"{language}-{index}.mp3"
        with tempfile.TemporaryDirectory() as temp:
            wav=pathlib.Path(temp)/"voice.wav"
            subprocess.run(["espeak-ng","-v","en-in" if language=="en" else "hi","-s","145","-p","45","-a","145","-w",str(wav),text],check=True)
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(wav),"-af","highpass=f=80,lowpass=f=7800,loudnorm=I=-16:TP=-1.5:LRA=7,apad=pad_dur=0.35","-ar","24000","-ac","1","-codec:a","libmp3lame","-b:a","48k",str(target)],check=True)
        duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(target)]))
        assert 2<duration<45 and target.stat().st_size>1000
        print("AUDIO_GENERATED",target,duration,target.stat().st_size,flush=True)
