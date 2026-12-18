# 🎙️ Awaaz Studio

**Free Text to Speech (TTS) app for Windows.** Paste or write any script, story or text, and Awaaz Studio **converts it into natural, human-sounding audio (MP3)**. No microphone, no recording studio needed.

Made for YouTubers, teachers, story tellers and anyone who needs voice-overs in **Urdu, Hindi, English** and 10+ more languages.

---

## ✨ Features

| Feature | What it does |
|---|---|
| 🗣️ **Text to Speech** | Converts any script into audio in 10+ languages: Urdu, Hindi, English, Arabic, Punjabi, Bengali, Turkish, Persian and more. Long scripts (5,000+ characters) are split and processed automatically. |
| 👦👧 **Character voices** | Boy, Girl, Child, Old Man, Old Woman, Powerful Narrator, or your own mix with pitch, speed and volume sliders. |
| 🎤 **My Voice (voice cloning)** | Record your own voice inside the app, preview it, re-record or delete it, then have a whole script spoken in your voice. Runs on your own PC. |
| 📖 **Story mode** | Write `Ali: ...`, `Fatima: ...` and every character always speaks in the same voice you assigned. |
| 🎵 **Song Studio** | Write lyrics, pick a style (ghazal, qawwali, pop, kids song, bhangra...) and generate a full AI song. |
| 🔤 **Urdu pronunciation engine** | Urdu lyrics are converted for correct singing: 1,000+ word dictionary, izafat, silent waw (خواب = khaab), plurals and verb forms, plus your own pronunciation dictionary. |
| 📴 **Offline voices** | Windows voices that work without internet. |
| ⏱️ **Live timer & history** | Elapsed time, time left, history of all audio, built-in player and MP3 export. |

---

## 💻 Requirements

- Windows 10 or 11
- [Python 3.10 or newer](https://www.python.org/downloads/) (tick **"Add Python to PATH"** during install)
- Internet for the online neural voices
- For voice cloning and songs: 16 GB RAM recommended and a few GB of free disk space

## 🚀 Install & run

1. Download this repository (**Code → Download ZIP**) and unzip it.
2. Double-click **`1_Install_and_Run.bat`**. It installs everything it needs and opens the app.
3. Optional: double-click **`2_Build_EXE.bat`** to make a stand-alone `.exe`.

Voice cloning and Song Studio download their free open-source engines the first time you use them.

## 📁 Files

| File | Purpose |
|---|---|
| `awaaz_studio.py` | The whole app (single file) |
| `1_Install_and_Run.bat` | Installs requirements and starts the app |
| `2_Build_EXE.bat` | Builds a Windows `.exe` with PyInstaller |
| `requirements.txt` | Python packages |
| `README.txt` | Quick guide |

Output audio is saved in `Documents\Awaaz Studio Output`.

---

## ⚠️ Good to know

- Online voices use Microsoft's free neural voice service (via `edge-tts`), so they need internet.
- **Only clone your own voice, or a voice you have clear permission to use.**
- AI songs are generated locally; quality and pronunciation depend on the model and your PC.

## 🙏 Built with

- [edge-tts](https://github.com/rany2/edge-tts) – neural text to speech
- [Chatterbox](https://github.com/resemble-ai/chatterbox) (MIT) – voice conversion
- [ACE-Step 1.5](https://github.com/ACE-Step/ACE-Step-1.5) (MIT) – music generation

## 👤 Developer

**Iqbal Hassan** · [GitHub @IqbalHasHmii](https://github.com/IqbalHasHmii)

Also available on [OpenBuild Hub](https://openbuildhub.vercel.app/explore).

## 📄 License

[MIT](LICENSE)
