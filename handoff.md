# Membrane Transport handoff · December 14, 2026

[Open the lesson](https://dr-garcia-membrane-transport.netlify.app/) · [Chapter 3 Cells](https://dr-garcia-composite-cell.netlify.app/) · [Cell Organelles](https://dr-garcia-cell-organelles.netlify.app/) · [Cell Cycle](https://dr-garcia-cell-cycle.netlify.app/)

[GitHub](https://github.com/victogarcia4/dr-garcia-membrane-transport) · [Teaching plan and sources](plan.md)

The Desktop folder is `Membrane Transport`. Keep the two lesson links and the home link within Chapter 3. All three lessons link to each other and the same chapter home. The site serves the static app folder with no build step.

## Media

The 3:46 film has 5,420 frames at 24 fps. The 1080p local master includes eight chapters plus credits and embedded English subtitles. The website uses 720p H.264 video, AAC audio, WebVTT captions and the chapter timeline in app/data.js. Kokoro af_heart supplies the US English synthetic narration.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Video/Membrane Transport.mp4 | 236720484 | 4ef24d2aef1399ed1d122dc1c4bcf267fe8dbe2f06952890bc9ceef65f3fc74b |
| app/media/membrane-transport.mp4 | 58717900 | edd733ecc3000ea9414d742c374f53c60da571f9bf8efa855f6755e118b12ee1 |

Keep a separate backup of Video, including the matching transcript and .en.vtt file. The high-resolution master, ZIP, render cache, voice weights and original course materials stay outside Git.

## Rebuild

Use Windows with Segoe UI fonts, Python 3.12, OpenGL 3.3 and KOKORO_DIR pointing to kokoro-v1.0.onnx and voices-v1.0.bin. Run these from the project root. The first movie command renders preview frames.

```powershell
python -m pip install -r production/requirements.txt
python -X utf8 production/voice.py
python -X utf8 production/movie.py
python -X utf8 production/movie.py render
python -X utf8 production/package.py
python -X utf8 production/archive.py
```

After editing the script, review timing, chapter stills, scene links in study.js, durations, transcripts and checksums. Run `python production/preview.py` for http://127.0.0.1:4513/. Publish the app directory with `netlify deploy --site f14a6bae-edab-4a26-8ebb-4eefe8976168 --dir app --no-build --prod` and push the source to main. The verified local archive is membrane-transport-netlify.zip.

## Checks

Both resolutions decoded fully. All 57 caption cues were ordered and the text matched the narration script. The archive matched the app. Chrome checks covered playback, captions, chapter and transcript jumps, still listening mode, guided practice, structure markers, scenario audio, quiz feedback, keyboard controls, 320–1440 pixel layouts, 200% text, extra spacing, high contrast, preference reset and reduced motion. Human science, narration, caption, screen reader and physical device review remain open.
