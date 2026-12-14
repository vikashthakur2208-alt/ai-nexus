# Meta AI browser test record -- 14 Dec 2026

Goal (user direction): "just use meta ai" for the AI Nexus test run.

## What was attempted

- Opened https://www.meta.ai/ in a fresh browser session.
- The "Ask Meta AI" prompt box was visible and editable with no login.
- Submitted this prompt (no personal data in it):

  > For an AI evaluation test, answer these 3 questions briefly. For
  > each question give exactly three labelled parts: MASTER (max 2
  > sentences), CRITIC_JSON (one single-line JSON object with verdict,
  > issues, recommendations), REVISED (only changed if verdict is
  > revise). Questions: (1) capital of Australia and largest city;
  > (2) year of first human Moon landing; (3) three benefits of
  > regular exercise, one sentence each, ending with a question.

- On Send, Meta AI showed a "Welcome to Meta AI" dialog asking for a
  birthday (Year select; Continue disabled until a year is chosen).
  Closing the dialog returned to the home page with the prompt still
  in the box, unsent.
- Clicking "Log in" went to auth.meta.com, offering "Continue with
  Facebook", "Continue with Instagram", and "Use mobile number or
  email". This session had no bound Meta credential, so no password
  was entered and no sign-in was attempted.

## Outcome

No Meta AI response was obtained in this run. Nothing in this repo's
evaluation results comes from Meta AI (browser or API). The committed
evaluation summary is a MOCK run with clearly-labelled fake offline
providers (see results_summary.md).

To run Meta AI for real, the owner can either (a) complete the Meta
AI login/birthday step in their own browser session, then run the
sample prompt above manually, or (b) configure the live providers in
.env.example (Meta/Llama API key + model + base URL supplied securely
by the owner, never in chat or code) and run
`python evaluation/run_experiments.py --mode live`.
