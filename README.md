# Portable Broadcast

Local broadcast preflight and candidate repair. The four optional destination profiles are manually reviewed interpretations bound by SHA-256 to the four supplied PDFs. There is no generic PDF-to-encoder trust path. Images in an import are inventory only. Confirm the current recipient specification. A dated reference never grants delivery approval.

Linux with Python 3.11+, FFmpeg/ffprobe (dvvideo, mpeg2video, libx264, prores_ks, ebur128), Poppler pdftotext and Zenity. No pip dependencies. Keep private/, runs/ and the loopback token private. Work from ~/Projects/PortableBroadcast.

## Run the self-contained example

    git clone https://github.com/balderasmx2/PortableBroadcast.git ~/Projects/PortableBroadcast
    cd ~/Projects/PortableBroadcast
    ./launch.sh

Select a delivery sheet and a master, or click **Try a sample pair**. Check the proposed targets and click **Prepare Perplexity task** to confirm them. This registers the input without scanning or rendering. The training clip lasts three seconds so the 30-second duration requirement should stay flagged.

## Investigate with Perplexity

1. Open Perplexity Portable Computer in Local mode on the GB10 with cloud access off. Drag **Drag to Perplexity Local** into the chat once and send. Allow project access if prompted.
2. The agent requests measurements, checks PDF pages and chooses whether to render a separate copy. The console shows CLI events. A patch requires inspection and a cited page. A recommendation after rendering requires inspection of the candidate.
3. The report opens automatically after review. Check the result, unresolved flags and the recommendation. No automatic clearance. The browser does not send messages to Perplexity or call a model directly.

The local CLI log records actions and cannot authenticate who ran them. Keep runs/, private/ and loopback URLs private. Keep the terminal open. Reopen a task with `./launch.sh bc-XXXXXXXX` or start a fresh task for a previously checked source with `./launch.sh --recheck bc-XXXXXXXX`. Use the actual ID. Reserve working space for a separate master.

**Manual tools** offers Analyze only or Analyze & fix a copy without an agent. Run bash check_agent.sh for the browser and CLI integration test, or bash check_quick.sh for manual mode. Both use Node, playwright-core and CHROME_BIN. Neither invokes Perplexity.

## Try the repair without Perplexity

    id=$(./go scan demo "$(bash fixture.sh 29.996633)")
    ./go "$id" inspect before
    ./go "$id" page 1
    ./go "$id" patch
    ./go "$id" inspect after
    ./launch.sh "$id"

On the ARM64 test host 11 failures dropped to zero, loudness went from -12.3 to -24.0 LUFS, and four items remained for the operator. Verify active duration, field motion, original sound quality and visual compliance. Measurements can vary by encoder. A short negative control from `bash fixture.sh` must retain a duration failure. Encoding uses software FFmpeg.

## Partial repairs and evidence

For an approved custom MOV profile, a progressive ProRes 422 HQ copy may keep the source cadence even when delivery calls for another rate. The rate stays flagged. The tool compares the count and sorted presentation timestamps of video packets within 0.1 ms. It never chooses an edit or creates missing program time.

A camera RTMD data stream stays with the original and is excluded from the review copy. Retain the camera file. Other ancillary streams block automatic repair. An unlabelled two-channel PCM pair keeps its order and requires a listening check, even if the encoder writes a stereo tag. A stream length difference is not a lip-sync measurement. The momentary and short-term counters use a fixed screening range of −26 to −22 LUFS. They do not define a recipient requirement for a learned profile.

The CLI returns measurements.summary from the actual QC rows. Only a FAIL to PASS transition counts as fixed. Common numeric contradictions trigger a request to retry the recommendation. Free text still requires human review. Previously recorded sessions are kept unchanged.

## Learn New Specification

1. Open a case, expand **Advanced** if present and click **Learn New Specification**. Select a searchable English or Spanish PDF up to 20 MB and 100 pages. For a practice sheet, use the generated private/demo.pdf. The local parser proposes a subset of fields with excerpts and page links. Look for negations, exceptions, alternative formats and unreadable tables. Scanned pages require a searchable copy.
2. Optionally drag the task inside the dialog to Perplexity Portable Computer Local and send. The agent can read pages and return advice. Its reply appears in the dialog. It cannot approve rules through the provided agent CLI.
3. Check every proposed target against the original. Select the applicable values and confirm. **Save profile & scan current master** creates another case. Select the saved destination and use **Open master** for subsequent jobs. Profiles include the PDF fingerprint and are stored under private/. Keep the original draft directory for reuse.
4. Review the plan. Conflicting targets, skipped fields and blank pages restrict a profile to QC. A supported copy requires explicit MOV, stereo PCM, 16 or 24 bits and 44.1, 48 or 96 kHz. The encoder can adjust integrated loudness with static gain if headroom allows. Without a tolerance, the comparison uses the meter reading at 0.1 LU resolution. Picture paths include DVCPRO HD 1280x1080 upper-first at 30000/1001 or progressive ProRes 422 HQ at unchanged cadence and supported 16:9 sizes. Other picture formats may be copied with unresolved flags. Check the plan before rendering.
5. Use **Fix a copy & verify** or drag the case to Local. A candidate may still fail checks. Zero failures covers only selected measurements. Inspect all other PDF clauses manually, including color, cadence, sound layout, levels and captions. Never treat the candidate as certified.

The draft tools are available locally for advisory work. Run ./go learn path/to/sheet.pdf to create a standalone review draft, ./go spec-XXXXXXXX to get the brief, ./go spec-XXXXXXXX page 1 to inspect a page and ./go spec-XXXXXXXX advise "Summary" to log advice. For a live dialog use the ID in its draggable task. Approval happens in the browser. Tests include a fictional Spanish-language sheet in test_learn.py and an optional browser test via bash check_learn.sh.

## Optional private profiles

Bring your own matching PDF or ZIP. The four source PDFs are excluded. Only exact revisions listed in profiles.py unlock the four built-in rule sets. Use Learn New Specification for another document.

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

Built-in profile patch scope covers a single upright SDR video with one stereo track, zero start and no ancillary tracks. Supported picture paths include verified constant 59.94p (even frame count) to upper-first 29.97i, or eligible native upper-first material. Requires 16:9. Unsupported picture conversions are withheld; if permitted by the muxer the picture is copied with outstanding failures. No time stretching, editorial trim or padding. DVCPRO HD uses 1280x1080 with 3:2 pixel aspect. Azteca MOV uses a trial MPEG-2 4:2:2 50 Mbps CBR encoder target. Confirm rate, cadence and packaging with the station.

Built-in profiles use PCM 24-bit 48 kHz. Static gain only for reviewed targets with headroom, followed by remeasurement. FFmpeg EBU R128 measurements are screening evidence. Short-term and momentary windows overlap. Neither program loudness nor true peak measures lip sync. RTC repeats L/R and fills designated tracks with silence. The Televisa HD profile deliberately leaves secondary audio missing without supplied stems. Neither repair removes previous compression damage. Decoded field flags do not establish field motion. Check field order, active duration, legal levels, captions, safety, sync, secondary audio and artistic intent with an operator. No automated certification.

The original is hashed before and after, the separate MOV is decoded and rescanned, and plan.json records exact arguments. Do not use any intermediate file after failure. The CLI locks one review per session. Regenerate tests via python3 -B -m unittest -q from the project root. Browser test via bash check.sh with Node, playwright-core and CHROME_BIN.
