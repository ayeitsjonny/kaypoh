# Kaypoh 🕵️

**The busybody that protects your family from scams.**

> 🚧 **Work in progress.** Kaypoh started as our team's idea for **HackRift 2026**, a 5-day AI-for-good hackathon at SIT. This repo is where we're building it.

Kaypoh is a Telegram bot that helps seniors in Singapore check suspicious messages. Forward it an SMS, WhatsApp message, screenshot or voice note, and it tells you whether it looks like a scam, explains *why* in plain language, and replies in English, Mandarin, Malay or Tamil.

---

## The problem

Elderly scam victims in Singapore lost an average of **S$37,053 each in 2025**, the highest of any age group ([SPF Annual Scam and Cybercrime Brief 2025](https://www.police.gov.sg/Media-Hub/Police-Life/2026/02/Scams-and-Cybercrime-Fell-by-Almost-a-Quarter-in-2025)).

Official tools such as [ScamShield](https://www.scamshield.gov.sg) can tell you *whether* something is a scam. Many seniors also need to understand *why*, in their own language, and their families may only find out after the money is gone.

## Planned features

- [ ] **Check messages:** forward text, screenshots or voice notes
- [ ] **Explain the red flags** in plain language: urgency, impersonation, requests for money or OTPs
- [ ] **Reply in four languages:** English, Mandarin, Malay, Tamil
- [ ] **Speak the answer** as a voice note for seniors who find reading hard
- [ ] **Check links** against threat intelligence feeds
- [ ] **Alert a family member** when a message is high risk
- [ ] **Point to ScamShield** so users can report scams officially

## How it will work

```
Senior on Telegram
      │  text / screenshot / voice note
      ▼
Input handler ──── OCR / speech-to-text
      │
      ├──► Link checker  (e.g. Google Safe Browsing)
      └──► LLM analyser  (verdict, red flags, language)
                │
                ▼
          Risk engine ──► Reply to senior (text + voice)
                     └──► Family alert (high risk only)
```

The AI does the core work: it reads the message, judges how risky it is, names the specific red flags, and writes the explanation in the user's language.

## Privacy by design

- Don't store message content; keep only a hash and the verdict.
- Load API keys from environment variables; never commit them.
- Send family alerts only to someone the senior has explicitly linked.

## Testing

`evaluate.py` measures how well Kaypoh separates scams from real messages, and compares it with a simple keyword filter.

1. Build `test_set.csv` in the format of [`tests/test_set_template.csv`](tests/test_set_template.csv): real scam messages (from public scam advisories) and real legitimate ones (bank OTPs, delivery updates), labelled `scam` or `legit`.
2. Edit `classify()` in `evaluate.py` to call the bot's analysis function.
3. Run:

```bash
python evaluate.py test_set.csv --compare
```

It prints accuracy, scams caught, false alarms and precision, and saves every verdict to a CSV.

## Roadmap

1. Core bot: text messages in, verdict and explanation out
2. Screenshots, voice notes and multilingual replies
3. Link checking and family alerts
4. Testing with real seniors
5. Dialects (Hokkien, Cantonese, Teochew)

---

*Kaypoh gives guidance, not guarantees. If in doubt, call the ScamShield Helpline at 1799.*
