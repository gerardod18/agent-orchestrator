---
name: record-product-demo
description: Record a browser walkthrough of a product on a supplied URL or open tab, including hosted staging and preview environments, and export a shareable video. Use for simple demos, checklist-based flows, role-specific journeys, or live walkthroughs that need a recording.
---

# Record Product Demo

1. **Open the product.** Use the URL, environment, or browser tab the user supplied. Follow their requested walkthrough. If they supplied a checklist, map each step to a visible result. A simple demo can start from the user’s description. Plan one MP4 per flow unless the user requests a different grouping.
2. **Pick the recording method.** Record in the specified tab when the available tool supports it. For a repeatable recording, use Playwright with a recording-enabled context. Use headed mode when the user wants to watch. If a selected tab cannot be recorded directly, explain that Playwright will open a separate window. Honor an explicit requirement to stay in the selected tab.
3. **Use the data already there.** On staging or a preview URL, start with the existing authorized session and records. A recording request does not require a local checkout, app startup, or seed step. If a required record is missing, use an equivalent record when it fits the walkthrough. Seed or create fixtures only when needed and within the user’s authorized environment and scope. Keep sign-in secrets and sensitive records out of the take.
4. **Capture the walkthrough.** Use semantic locators when automating. Keep labels and outcomes visible long enough to read. For a requested write, show the confirmation and verify the saved result through the usual UI. Identify mocked responses or blocked steps when relevant.
5. **Export and verify.** Retain raw recordings. Export H.264 MP4 and AAC when audio is present. Shorten idle service waits where useful while keeping enough time to read outcomes. Decode-check the output and verify each MP4's visible checkpoints. For several flows, group verified videos in a local gallery if useful. Upload or post media only to an authorized destination.

Read [Capture and export](references/capture-and-export.md) for Playwright lifecycle, browser access, audio, checkpoints, and FFmpeg editing. Read [VoxCloud QA fixtures](references/voxcloud.md) only when that demo needs additional QA data.

Use [export-mp4.sh](scripts/export-mp4.sh) for a single recorded clip or a completed edit. It preserves an existing audio stream and can mux a QA audio track that has already been aligned.
