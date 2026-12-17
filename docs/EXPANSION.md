# Guardian Agents — Expansion Blueprint

## The lane

Prometheus AI is selling a strong Android security app: app scanning,
link/message checks, family protection, lockdown, vault, and alerts.

Guardian Agents should not try to win by copying a longer feature list.
Our edge is different:

> **Prometheus guards one phone. Guardian Agents remembers the attacker
> across phones, people, channels, and time.**

That is the moat. Every expansion below makes the shared memory smarter,
earlier, and more useful to a whole circle — not just louder on one device.

## What we already have

- Six agents sharing one Meko datapack.
- Script matching across rotated/spoofed numbers.
- CrawlerScout gathering public intel before a victim reports.
- RAT-phone recognition and safe-order cleanup.
- Decision traces for every verdict.
- Measured cold-vs-remembered lift: 25% -> 75% on synthetic rotated
  scam reskins and RAT second victims, with legit controls unaffected.
- Mission Control, FPS Arena, and a playable training layer.

## The “more” Prometheus does not claim

### 1. Community Immune Memory

One person reports a script once. Everyone in their opt-in circle is
protected from the reskin.

- Store only redacted script fingerprints: brand, urgency pattern, amount
  shape, link/domain shape, permission combo, channel, timestamp bucket.
- Never store raw phone numbers, message bodies, names, or account data.
- Circles can be family, a Facebook group, a church, a workplace, or a
  neighborhood.
- A fresh member gets the warning even if the scammer has never touched
  their phone before.

**Why it wins:** a single-device scanner starts cold for every victim.
Guardian Agents turns one report into group immunity.

### 2. Campaign Cartographer — Agent #7

A new agent that connects cases into an attacker campaign graph.

Nodes:
- Script fingerprints
- Impersonated brands
- Domains and URL path shapes
- Hashed sender clusters
- Channels: text, call, email, social DM, QR code, fake app
- RAT disguises and permission combos
- Crawler intel sources

Edges:
- Same script, new number
- Same domain shape, new brand
- Same urgency script, new channel
- Same RAT combo, new app name
- Public intel seen before first victim report

Output:
- “This is not one text. This is Campaign #14.”
- First seen, last seen, channels used, brands impersonated.
- Next likely move: “Expect a follow-up call pretending to be the bank.”

**Demo value:** Act 5 can show three unrelated reports becoming one
campaign map in seconds.

### 3. Cross-Channel Stitching

Scammers rarely stay in one lane. They text, then call, then send a QR
code, then move to social DMs.

Guardian Agents should recognize the same campaign across:

- SMS/iMessage screenshots
- Call summaries and voicemail transcripts
- Email headers/body excerpts
- Facebook/Instagram/WhatsApp messages
- QR codes and shortened links
- Fake delivery/bank pages
- RAT app reports

The verdict should say which earlier channel it matches and why.

### 4. Scam Weather

CrawlerScout becomes an early-warning system, not just a collector.

- Watch approved public sources: FTC, CISA, USA.gov, bank fraud pages,
  carrier alerts, and community reports.
- Cluster new scripts by brand and tactic.
- Produce a local “scam weather” report:
  - Rising: fake Cash App holds
  - Rising: delivery-address QR codes
  - Falling: crypto giveaway posts
  - Watch: voice-clone family emergency calls
- Warn circles before the wave reaches them.

**Why it wins:** protection before first contact.

### 5. Family Safe-Word + Voice-Clone Drill

AI voice scams target trust, not software.

- Each family picks a safe word and a callback rule.
- Suspicious “it’s me, send money” calls trigger a simple challenge flow.
- Guardian Agents generates a 60-second practice drill using synthetic
  scenarios, never a real relative’s cloned voice.
- Elder Mode: huge buttons, plain words, one action at a time.

### 6. Transaction Firewall

The most dangerous moment is right before money moves.

Before a payment, gift-card purchase, crypto send, or bank login after a
suspicious message, Guardian Agents can:

- Pause and show the matched script.
- Ask three plain questions: Who contacted you first? Did they rush you?
  Did they tell you not to tell anyone?
- Offer one-tap call to a trusted contact.
- Require a cooling-off timer for high-risk patterns.
- Never move money itself and never ask for banking credentials.

### 7. Recovery Captain — Agent #8

Most security apps stop at “blocked.” Victims need the next hour handled.

Recovery Captain builds a step-by-step plan based on what happened:

- Tapped a link
- Entered a password
- Sent money
- Installed an app
- Shared a one-time code
- Gave remote access

It orders the steps by urgency: freeze, call bank, change password from a
clean device, revoke sessions, carrier SIM lock, credit freeze, evidence
preservation, report links.

### 8. Evidence Packet

One tap creates a clean packet the victim can hand to a bank, carrier,
platform, or police non-emergency line:

- Timeline
- Redacted screenshots
- Hashed sender identifiers
- Domains and URL shapes
- Amounts and transaction references the user chooses to add
- Guardian verdict and decision trace
- Campaign matches showing this was not an isolated incident

No doxxing. No raw-number accusations. Evidence, not vigilante claims.

### 9. Adaptive Training Arena

Our FPS Arena is not just a game. It becomes personalized training.

- New waves are generated from the latest script fingerprints.
- Legit messages stay in the mix so users learn not to panic-tag family.
- Family members compete on spotting reskins.
- Missed patterns become short lessons after the round.
- Group leaderboard: who protected the circle this week?

**Why it wins:** people remember what they play. Prometheus alerts;
Guardian Agents trains the humans too.

### 10. Explainable Verdict + Appeal

Every verdict shows:

- Confidence
- Matched signals
- What memory it came from: report, crawler intel, or campaign graph
- What would change the verdict
- A false-positive appeal button that feeds back into memory

Trust is a feature. A black-box “danger” label is not enough.

### 11. Turncoat Protocol — The Handler, Agent #9

Aaron's idea: do not just block the bad agent. Capture it, study it, and
recruit what it knows to our side.

The safe version is not hijacking a real scammer's account, phone, bot,
or infrastructure. That would be unauthorized access and could harm
innocent people whose numbers or accounts were spoofed or stolen.

Instead, The Handler runs a sealed honeypot/sandbox:

1. **Capture.** A suspicious scam script, fake-support flow, RAT behavior
   report, or synthetic attacker agent is placed in an isolated simulator
   with fake data, fake money, fake credentials, and no route to real
   people or systems.
2. **Interrogate.** Guardian Agents feeds it controlled replies and maps
   its playbook: opening hook, trust-building moves, urgency triggers,
   fallback scripts, payment rails it asks for, and when it switches
   channels.
3. **Extract.** Spotter and Campaign Cartographer turn the behavior into
   redacted fingerprints and campaign edges for shared memory.
4. **Recruit.** The captured playbook is rebuilt as a defensive twin:
   - A trainer in the Arena that teaches people to spot the moves.
   - A detector that predicts the scammer's next message.
   - A warning writer that explains the trick in plain language.
   - A decoy persona for authorized research that wastes scammer time
     without sending money, codes, or real personal data.
5. **Contain.** The turncoat twin never contacts real victims, never
   impersonates a real person, never moves money, and never leaves the
   sandbox without human approval and a lawful research purpose.

**Demo Act 6 — The Turncoat.** A synthetic scam agent enters the Arena.
The Handler captures it in a glass box, runs three controlled exchanges,
extracts its script, and flips it into a Guardian trainer. The same
moves that were meant to rob the next victim now teach the whole circle
how to spot them.

**Pitch line:** “We don't just remember the attacker. We capture the
playbook and recruit it.”

## Build order before ContextCon submission

### Wave 1 — built 2026-12-16

1. **Campaign Cartographer** over existing cases.
2. **Act 5 demo:** three reports, three channels, one campaign.
3. **Scam Weather summary** from crawler intel + stored cases.
4. **Recovery Captain checklist** for tapped-link / sent-money / installed-app.
5. **Turncoat Protocol demo** — synthetic scam agent captured in a sandbox,
   interrogated, and rebuilt as a defensive trainer.

### Wave 2 — if time

5. Cross-channel intake for QR/link/screenshot descriptions.
6. Family Safe-Word drill.
7. Evidence Packet export.
8. Adaptive Arena waves from campaign fingerprints.

### Wave 3 — after submission

9. Opt-in community circles with fingerprint-only sharing.
10. Transaction Firewall integrations.
11. Elder Mode and accessibility pass.
12. Public scam-weather feed for groups.

## Guardrails that stay non-negotiable

- Remember scripts, not people.
- Hash identifiers; warn that numbers can be spoofed.
- Public crawler sources only; robots.txt obeyed; no logins or bypasses.
- No malware, RATs, phishing kits, or unauthorized-access tooling.
- No banking credentials, passwords, one-time codes, or seed phrases.
- Human confirms before anything is shared with a circle or exported.
- Synthetic data in demos; real cases only redacted and with permission.

## One-line pitch

**Prometheus watches your phone. Guardian Agents remembers the attacker
for your whole circle — across numbers, channels, and time.**
