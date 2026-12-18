# Portable Broadcast

Local broadcast preflight and candidate repair. The four optional destination profiles are manually reviewed interpretations bound by SHA-256 to the four supplied PDFs. There is no generic PDF-to-encoder trust path. Images in an import are inventory only. Confirm the current recipient specification. A dated reference never grants delivery approval.

Linux with Python 3.11+, FFmpeg/ffprobe (dvvideo, mpeg2video, libx264, ebur128), Poppler pdftotext and Zenity. No pip dependencies. Keep private/, runs/ and the loopback token private. Work from ~/Projects/PortableBroadcast.

## Run the self-contained example

    git clone https://github.com/balderasmx2/PortableBroadcast.git ~/Projects/PortableBroadcast
    cd ~/Projects/PortableBroadcast
    ./launch.sh

The browser opens on a fresh synthetic spot and a fictional one-page Studio Test PDF generated locally. Allow at least 1 GB of working space per case. Keep the terminal open. Close the server with Ctrl+C. Reopen a saved case with `./launch.sh bc-XXXXXXXX` using its actual ID.

## Investigate with Perplexity

On the Dell GB10, start Perplexity Portable Computer in Local mode with the local PPLX 27B model and cloud access disabled. Drag **Drag to Perplexity Local** from the browser to the chat and send. Allow access to the project if prompted. The agent chooses checks, looks up PDF pages, evaluates whether to render, and records a recommendation. To have the agent audit an operator render, patch first and then drag the task. Watch the browser refresh. Private evidence is stored under `runs/<case>/` including events.jsonl, report.json and checks.csv. Keep the entire run folder local.

## Try the repair without Perplexity

    id=$(./go scan demo "$(bash fixture.sh 29.996633)")
    ./go "$id" inspect before
    ./go "$id" page 1
    ./go "$id" patch
    ./go "$id" inspect after
    ./launch.sh "$id"

On the ARM64 test host 11 failures dropped to zero, loudness went from -12.3 to -24.0 LUFS, and four items remained for the operator. Verify active duration, field motion, original sound quality and visual compliance. Measurements can vary by encoder. A short negative control from `bash fixture.sh` must retain a duration failure. Encoding uses software FFmpeg.

## Optional private profiles

Bring your own matching PDF or ZIP. The four source PDFs are excluded. Only exact revisions listed in profiles.py unlock their corresponding rules. Unknown documents remain unmapped.

    ./go import "/path/to/tv specs.zip"
    ./launch.sh

Choose a profile then Open master for a local file or New demo for a reproducible test. Changing the list alone does not reinterpret an open session. Click PDF page links for evidence. Compare fixed, remaining and manual checks. Use Patch a copy for an operator test or drag the task into Perplexity Portable Computer Local on a fresh case for agent-led decisions. A permission prompt may occur. Keep cloud access off.

    ./go scan ine path/to/master.mov
    ./go scan televisa path/to/master.mov 30
    ./go CASE
    ./go CASE inspect before
    ./go CASE page 12
    ./go CASE patch
    ./go CASE inspect after
    ./go CASE review "Reason, pages, outstanding checks and follow-ups"

Use only one destination per case: ine (TV), televisa (HD stereo program with secondary), rtc (2016 stereo mapping) or azteca (2013 HD). The optional number for Televisa is the contracted seconds. PDF page numbers count from the cover. No rule is inferred from an unrelated PDF, image or another recipient.

Patch scope: single upright SDR video with one stereo track, zero start and no ancillary tracks. Supported picture paths include verified constant 59.94p (even frame count) to upper-first 29.97i, or eligible native upper-first material. Requires 16:9. Unsupported picture conversions are withheld; if permitted by the muxer the picture is copied with outstanding failures. No time stretching, editorial trim or padding. DVCPRO HD uses 1280x1080 with 3:2 pixel aspect. Azteca MOV uses a trial MPEG-2 4:2:2 50 Mbps CBR encoder target. Confirm rate, cadence and packaging with the station.

Audio: PCM 24-bit 48 kHz. Static gain only for reviewed targets with headroom, followed by remeasurement. FFmpeg EBU R128 measurements are screening evidence. Short-term and momentary windows overlap. Neither program loudness nor true peak measures lip sync. RTC repeats L/R and fills designated tracks with silence. The Televisa HD profile deliberately leaves secondary audio missing without supplied stems. Neither repair removes previous compression damage. Decoded field flags do not establish field motion. Check field order, active duration, legal levels, captions, safety, sync, secondary audio and artistic intent with an operator. No automated certification.

The original is hashed before and after, the separate MOV is decoded and rescanned, and plan.json records exact arguments. Do not use any intermediate file after failure. The CLI locks one review per session. Regenerate tests via python3 -B -m unittest -q from the project root. Browser test via bash check.sh with Node, playwright-core and CHROME_BIN.
