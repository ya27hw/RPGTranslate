# Dialogue context

Open a game and choose **Tools → Character profiles → Add detected speakers**. Check the names and enter known aliases (comma-separated), gender, pronouns and relationships. Use Add for names missing from the game metadata. Blank values are allowed for unknown details. Save stores records locally by game path. Removing a row and saving deletes the record. Moving the game changes its profile lookup.

Both batch translation and single-line retranslation can send the selected provider up to eight earlier and four later dialogue lines, speaker labels, available draft translations and relevant character records. The model infers who is being addressed. Names embedded in dialogue are heuristic. Verify ambiguous lines manually. Existing translations stay in place until retranslated. The command-line pipeline uses the same local records for the same input path.

Event lists, pages and standard branch changes divide dialogue. Legacy 2000/2003 and WOLF contexts use consecutive message commands only. Scripts, plugins and runtime jumps may obscure actual conversation order. Each neighboring source and translation is capped at 512 characters. Requests shrink the window, split batches and finally omit optional records when necessary to preserve reply space. Parallel requests cannot use translations that have yet to finish.

Verification uses generated fixtures and mock providers. It checks request contents and draft persistence without measuring model accuracy.

## Optional manual character analysis

Full projects, selections and single lines translate directly. Older automatic scan preferences are ignored. Existing profiles and nearby dialogue still provide context.

Only **Tools → Character profiles → Save & analyze now** offers a separate scan. After confirmation it sends all dialogue to the selected provider and uses its own run budget. It never starts translation. The scan fills blanks only and discards partial results on failure. Check suggested facts in the reopened table. Use **Add detected speakers** to collect names locally without a provider request.

## Desktop batching and timing

Short dialogue scenes can share a request up to the configured batch limit. Each scene has its own request-local ID and separate neighboring lines. Mixed requests omit shared speaker examples and retain relevant saved profiles. The model can see multiple scenes, so review ambiguous dialogue. Context limits and retries can still split requests.

Details shows the last and average batch sizes over up to 24 translation attempts and the longest of the last 24 completed gaps when no translation request was active. Gaps include pauses, validation, writes and backoff. Provider queueing and prompt processing happen inside the request. Decode can drop to zero during either. These measurements describe the app and cannot establish GPU utilization or translation quality.

While translation workers are busy, the desktop prepares up to one additional batch locally. Dispatch still waits for capacity, pause and budget checks. If nearby draft translations changed during preparation, the worker rebuilds the prompt and checks its size again. This can reduce gaps caused by prompt construction. Validation, saving, retries and provider processing still take time.
