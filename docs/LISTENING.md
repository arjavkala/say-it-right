# Personal listening review

Allow about 10–15 minutes for 20 synthetic recordings. Use headphones in a quiet place. No microphone, account, API key or new recordings are needed. The app compares your choices with saved responses after you finish.

1. Open **Start listening review** on the Demo page, or open [review mode locally](http://127.0.0.1:8501/?review=1). A fresh session shuffles the order. Avoid the walkthrough, manifests and result files until you are done.
2. Play the recording to the end. Replay if needed. Choose the word that sounded most prominent to you. Pick **other** for a different word or **unclear** if no single word stands out. Do not guess what the synthesizer was instructed to do.
3. Check the current basket. Choose the most helpful next question. For **Confirm**, select the line you would change.
4. Mark the familiarity box if you recognize this clip, recorded it or know the intended answer or model output. If all recordings are familiar, mark them all. Your judgments are still useful and will appear separately. Write an optional short note when uncertain.
5. Choose **Lock & continue**. The first judgment is final for this review. **Save progress** downloads a private JSON file containing answers, exposure flags and notes, without audio or scores. Save it before closing or refreshing. Resume in a fresh session using **Resume from file**.
6. After the final clip, save a checkpoint, choose **Compare with Hume**, then **Download label table** and **Export CSV** on Agreement. **My disagreements only** isolates cases where your focus or action and line differ. The **Audio missed target** and **Text missed target** filters compare each policy with the scripted targets. They work even without a human review. Filters change the table on screen. Downloads include the full report and omit notes. Keep the JSON private.

| Choice | What the next question should do |
| --- | --- |
| Repeat | Ask the caller to say the detail again because it is hard to hear. |
| Clarify | Ask which detail should change, without endorsing a single edit. |
| Verify | Read back the existing order for the caller to check. |
| Confirm | Suggest one change to line A or B and ask permission. |

![Guided review showing the player, current order, choice of focus and follow-up action](listening.png)

## Reading the result

Focus agreement compares the leading model word with your original choice. Action and line agreement compares the policy with your proposed follow-up, requiring the same line for a confirmation. The scripted target is a separate comparison. An unblinded judgment is never counted as blind. The app can flag exposures within a session or checkpoint. Only you know what you have seen elsewhere.

For an additional independent review, use a fresh browser session and a separate set of exports. Keep each listener's results separate. Personal judgments do not measure whether a real caller would accept an incorrect proposal.

## Sharing a completed comparison

After locking all 20 judgments, choose **Compare with Hume → Download label table**. Check that the report covers 20 test turns under P2. Compare the blind and previously exposed counts separately. Look for a case where you and the model heard the same word but preferred different follow-ups. Keep any missing or unfamiliar cases in the accounting.

The Markdown table compares text and audio against your first action and line for each exposure group. It flags disagreements about focus, action or line separately from scripted outcomes. It contains the original choices, predicted focus, proposed action and line, baseline, intended target and exclusions. For each exposure group it breaks down how often the listener chose the same line, the other line or no specific change. It also counts proposals the listener would have made when the policy held back. The table omits private uploads, audio and notes. Check it before sharing. The JSON checkpoint and raw CSV stay private by default.

Sessions are independent. To publish a reviewed table for other visitors, the repository owner can deliberately add the approved Markdown as `docs/REVIEW.md` on the deployed branch. After the test set is revealed, Agreement offers that file for download if present. Downloading the table never publishes it or changes another listener's results.
