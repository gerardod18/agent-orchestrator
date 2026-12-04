# Capture and export

## Hosted environments and browser access

- For a supplied staging or preview URL, open it directly and confirm the starting page and relevant existing records. Continue in the authorized signed-in session when the recording tool supports it. When using a separate recording browser, use the normal sign-in flow or an authorized auth-state file. Arrange any required sign-in handoff before starting the take. Keep credential entry, MFA, and sensitive account details out of the footage.
- Record the environment and other details needed to reproduce the demo. Include build revision, role, or time zone when they matter and are available. The supplied URL is sufficient to start a hosted walkthrough.
- For an explicitly requested local run, start only the services needed. Verify sign-in and one representative read. Browser origins include scheme, hostname, and port. Use the supported test-origin configuration when local authentication fails.

## Playwright capture

Use matched viewport and recording dimensions, for example 1440 × 900 desktop. Set browser language and time zone when the journey depends on them. Keep authentication setup outside the main take when sign-in is outside the checklist. Store or reuse authentication state only in an authorized local workspace where appropriate.

```js
import { chromium } from "playwright";

const viewport = { width: 1440, height: 900 };
const url = process.env.DEMO_URL;
if (!url) throw new Error("Set DEMO_URL to the target environment");
const browser = await chromium.launch({ headless: false });
try {
  const context = await browser.newContext({
    viewport,
    storageState: process.env.DEMO_AUTH_STATE,
    recordVideo: { dir: "raw", size: viewport },
  });
  const page = await context.newPage();
  const capture = page.video();
  let complete = false;
  try {
    await page.goto(url);
    await runWalkthrough(page); // Supply the requested product interactions here.
    complete = true;
  } finally {
    await context.close();
    await capture.saveAs(complete ? "raw/flow.webm" : "raw/flow-partial.webm");
  }
} finally {
  await browser.close();
}
```

- Prefer role, label, and stable control locators. Check form submission, confirmation, and persisted state separately. Insert short reading pauses only after assertions. A chapter caption or an exported chapter list is useful when switching roles or covering many prompts.
- For a rate limit, retain the prompt and retry that submission after the UI's retry interval, with a bounded retry budget. For a write with an uncertain response, check execution status or persisted state before any retry. If a state remains blocked, save the partial take and resume at a verified checkpoint when possible.
- Review the final recording around focus changes, dialog closures, success states, and edit cuts. A trace or a Playwright assertion is useful for debugging and supports the claim, while the video should itself show the relevant outcome.

## Export and audio

- Playwright's video output is a visual recording. Check audio streams with FFprobe. For audio-dependent flows, verify playback through the player's visible progress and provide a separate authorized capture or the exact synthetic QA source aligned to the observed playback segments. Disclose how the soundtrack was captured or added. Use silence when no authorized audio is available.
- Run `scripts/export-mp4.sh raw/flow.webm flow.mp4`. For a pre-aligned soundtrack, run `scripts/export-mp4.sh raw/flow.webm flow.mp4 aligned.wav`. The script checks streams and decodes the result before publishing the file.
- For multiple takes, make a contact sheet or inspect frames to pick cuts around complete UI states. Normalize clips to the same dimensions, frame rate, and streams before joining. Use FFmpeg's concat filter for differing formats, or the concat demuxer after normalization. Recalculate chapter timestamps from the edited timeline. Trim long idle and retry waits only as needed and preserve a representative blocked state if it is part of the result.
- Verify start, end, and every required scene in the exported MP4. Test playback or metadata loading in the target browser. With multiple MP4s, an HTML gallery can use native `<video controls preload="metadata">` with relative file paths, per-flow downloads, and chapters for long journeys. Keep the gallery and MP4s together.

Official references for tool behavior [Playwright video recording](https://playwright.dev/docs/videos) and [FFmpeg formats and concat](https://ffmpeg.org/ffmpeg-formats.html).
