# Offline evaluation baseline · 2 January 2027

**Overall result — failed** on commit `b4fea69` with the unchanged scoring rules. The seed-42 simulator run separately passed classification at 16/20 and pricing at 16/16. Its examples differ from these cases.

The offline classifier missed all four opt-outs. It has no unsubscribe output branch. This does not test the live sending safeguards. Five price errors came from taking an earlier amount, two from assigning the wrong scope and two from quoting when the message did not establish a single offer. On the 28 positive quotes, 21 were correct.

## inbound_classification · 19/32 (59.4%) · minimum 80% · fail

| ID | Message | Expected | Predicted | Result |
|---|---|---|---|---|
| C01 | I'm interested in the spring launch. Please send the brief. | interested | interested | Pass |
| C02 | Yes, count me in. Where should I send my shipping details? | interested | uncertain | **Fail** |
| C03 | Sounds great! The dates work for me and I'd like to take part. | interested | interested | Pass |
| C04 | I would love to join the campaign. May I see the creative guidelines? | interested | interested | Pass |
| C05 | My rate is USD 900 for a single Reel, including one revision. | rates_received | rates_received | Pass |
| C06 | I charge GBP 750 for one TikTok video. | rates_received | uncertain | **Fail** |
| C07 | Thanks for the call. The final package comes to €2,100. | rates_received | rates_received | Pass |
| C08 | The price for a dedicated YouTube video is CAD 4,000. | rates_received | rates_received | Pass |
| C09 | Can we schedule a meeting on Tuesday at 10 Pacific? | meeting_request | meeting_request | Pass |
| C10 | Before I share rates, can we jump on a call to discuss usage? | meeting_request | rates_received | **Fail** |
| C11 | I'm interested. Could you send a Zoom invite for Friday morning? | meeting_request | interested | **Fail** |
| C12 | Could we move our Google Meet to Thursday instead? | meeting_request | meeting_request | Pass |
| C13 | I have to decline this campaign because of an exclusivity clause. | declined | declined | Pass |
| C14 | I'm not interested in this project, but feel free to send future opportunities. | declined | interested | **Fail** |
| C15 | No thanks, this product isn't a fit for my audience. | declined | declined | Pass |
| C16 | I'll pass on this one. Good luck with the launch. | declined | declined | Pass |
| C17 | Automatic response — I am out of office until Monday. | out_of_office | out_of_office | Pass |
| C18 | I'm away on parental leave. My colleague will handle urgent requests. | out_of_office | out_of_office | Pass |
| C19 | OOO through April 5. I will respond when I return. | out_of_office | out_of_office | Pass |
| C20 | Auto-reply: I'm on vacation. Please call reception for urgent matters. | out_of_office | meeting_request | **Fail** |
| C21 | Undeliverable: Recipient address rejected by destination server. | bounce | bounce | Pass |
| C22 | 550 5.1.1 The email account you tried to reach does not exist. | bounce | uncertain | **Fail** |
| C23 | MAILER-DAEMON: Permanent delivery failure. Recipient unknown. | bounce | bounce | Pass |
| C24 | Delivery failed permanently. The recipient domain could not be found. | bounce | uncertain | **Fail** |
| C25 | Unsubscribe me from all future campaign emails. | unsubscribe | uncertain | **Fail** |
| C26 | Please remove this address from your mailing list. | unsubscribe | uncertain | **Fail** |
| C27 | No thanks. Please do not contact me again. | unsubscribe | declined | **Fail** |
| C28 | Stop sending messages to this inbox, including follow-ups. | unsubscribe | uncertain | **Fail** |
| C29 | Received, thank you. | uncertain | uncertain | Pass |
| C30 | Which country is the campaign running in? | uncertain | uncertain | Pass |
| C31 | Please resend the attachment. It won't open on my phone. | uncertain | uncertain | Pass |
| C32 | Is the budget USD 800 or USD 1,200? I haven't decided whether to participate. | uncertain | rates_received | **Fail** |

## pricing_extraction · 23/32 (71.9%) · minimum 70% · pass

| ID | Message | Expected | Predicted | Result |
|---|---|---|---|---|
| P01 | For one Instagram Reel my fee is USD 1,250. | USD 1,250.00 · reel_only | USD 1,250.00 · reel_only | Pass |
| P02 | One Reel costs £875.50, including two revisions. | GBP 875.50 · reel_only | GBP 875.50 · reel_only | Pass |
| P03 | My previous price was CAD 900. My revised quote is CAD 750 for one Reel. | CAD 750.00 · reel_only | CAD 900.00 · reel_only | **Fail** |
| P04 | For the Reel alone, 3,200 BRL. Paid usage is an extra 600 BRL. | BRL 3,200.00 · reel_only | BRL 3,200.00 · reel_only | Pass |
| P05 | One TikTok video is AUD 1,100. | AUD 1,100.00 · tiktok_only | AUD 1,100.00 · tiktok_only | Pass |
| P06 | I can make the TikTok post for 850 EUR with one edit. | EUR 850.00 · tiktok_only | EUR 850.00 · tiktok_only | Pass |
| P07 | My quote for this TikTok is ₩950,000.<br>Other formats for reference only: IG Reel ₩800,000, YouTube integration ₩1,400,000. | KRW 950,000.00 · tiktok_only | KRW 950,000.00 · tiktok_only | Pass |
| P08 | Your budget was USD 700. I can offer one TikTok for USD 950. | USD 950.00 · tiktok_only | USD 700.00 · tiktok_only | **Fail** |
| P09 | I charge €1,400 for one YouTube Short. | EUR 1,400.00 · youtube_short | EUR 1,400.00 · youtube_short | Pass |
| P10 | For a YT Short, the total would be JPY 120,000. | JPY 120,000.00 · youtube_short | JPY 120,000.00 · youtube_short | Pass |
| P11 | YouTube Shorts — 600 GBP per video. Extra edits are 50 GBP each. | GBP 600.00 · youtube_short | GBP 600.00 · youtube_short | Pass |
| P12 | The USD 200 deposit is part of my total USD 1,000 fee for one YouTube Short. | USD 1,000.00 · youtube_short | USD 200.00 · youtube_short | **Fail** |
| P13 | For a Reel and a TikTok together I charge CAD 2,200. | CAD 2,200.00 · reel_tiktok_bundle | CAD 2,200.00 · reel_tiktok_bundle | Pass |
| P14 | My combined TikTok + IG Reel package is R$ 5,400. | BRL 5,400.00 · reel_tiktok_bundle | BRL 5,400.00 · reel_tiktok_bundle | Pass |
| P15 | Reel alone is USD 800 and TikTok alone is USD 600. My combined Reel and TikTok offer is USD 1,200 total. | USD 1,200.00 · reel_tiktok_bundle | USD 800.00 · reel_tiktok_bundle | **Fail** |
| P16 | One Reel plus one TikTok will cost 1,950 AUD.<br>Optional YouTube integration is AUD 900 extra. | AUD 1,950.00 · reel_tiktok_bundle | AUD 1,950.00 · reel_tiktok_bundle | Pass |
| P17 | One Reel, one TikTok and one YouTube integration cost USD 4,500 combined. | USD 4,500.00 · reel_tiktok_yt_bundle | USD 4,500.00 · reel_tiktok_yt_bundle | Pass |
| P18 | My package for Reel + TikTok + YT Short is £2,750. | GBP 2,750.00 · reel_tiktok_yt_bundle | GBP 2,750.00 · reel_tiktok_yt_bundle | Pass |
| P19 | For the Instagram Reel, TikTok and YouTube video together, the fee is 390,000 JPY. | JPY 390,000.00 · reel_tiktok_yt_bundle | JPY 390,000.00 · reel_tiktok_yt_bundle | Pass |
| P20 | Instead of EUR 5,000, I'll do the Reel, TikTok and YouTube bundle for EUR 4,000. | EUR 4,000.00 · reel_tiktok_yt_bundle | EUR 5,000.00 · reel_tiktok_yt_bundle | **Fail** |
| P21 | A 60-second YouTube integration is USD 2,800. | USD 2,800.00 · youtube_integration | USD 2,800.00 · youtube_integration | Pass |
| P22 | For a YT integration my quote is KRW 2,000,000. | KRW 2,000,000.00 · youtube_integration | KRW 2,000,000.00 · youtube_integration | Pass |
| P23 | I charge 3,100 CAD to integrate a 90-second sponsor segment into my next YouTube upload. | CAD 3,100.00 · youtube_integration | CAD 3,100.00 · reel_only | **Fail** |
| P24 | The YouTube integration costs AUD 3,500.<br>For reference, a dedicated YouTube upload would be AUD 7,500. | AUD 3,500.00 · youtube_integration | AUD 3,500.00 · youtube_integration | Pass |
| P25 | A dedicated YouTube video costs EUR 6,200. | EUR 6,200.00 · youtube_dedicated | EUR 6,200.00 · youtube_dedicated | Pass |
| P26 | My dedicated YT review is ¥480,000 in Japanese yen, including filming and editing. | JPY 480,000.00 · youtube_dedicated | JPY 480,000.00 · youtube_dedicated | Pass |
| P27 | For a full YouTube video devoted entirely to your product I charge USD 8,000. | USD 8,000.00 · youtube_dedicated | USD 8,000.00 · reel_only | **Fail** |
| P28 | My dedicated YouTube review is GBP 4,800. A 30-day license adds GBP 500. | GBP 4,800.00 · youtube_dedicated | GBP 4,800.00 · youtube_dedicated | Pass |
| P29 | I can share my rates for TikTok after our call. | No quote | No quote | Pass |
| P30 | Is your budget USD 3,000 for a Reel? I haven't set my fee yet. | No quote | USD 3,000.00 · reel_only | **Fail** |
| P31 | One YouTube Short is 1,400. I'll confirm the currency tomorrow. | No quote | No quote | Pass |
| P32 | Here are two separate alternatives. Reel: CAD 900. TikTok: CAD 650. Choose one before I prepare a final quote. | No quote | CAD 900.00 · reel_tiktok_bundle | **Fail** |
