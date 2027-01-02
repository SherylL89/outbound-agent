# Fixed benchmark v1 · local rerun, January 2, 2027

All 22 previous mismatches corrected. All 42 previously correct cases retained. [Original baseline](baseline.md) · [Scoring policy](README.md)

The opt-out subset improved from 0/4 to 4/4. The seeded simulation scored 20/20 on classification and 16/16 on pricing. These examples informed the fixes and measure regression behavior only.

| Case | Before | Expected | Rerun |
|---|---|---|---|
| C01 | Pass | interested | interested |
| C02 | Fail | interested | interested |
| C03 | Pass | interested | interested |
| C04 | Pass | interested | interested |
| C05 | Pass | rates_received | rates_received |
| C06 | Fail | rates_received | rates_received |
| C07 | Pass | rates_received | rates_received |
| C08 | Pass | rates_received | rates_received |
| C09 | Pass | meeting_request | meeting_request |
| C10 | Fail | meeting_request | meeting_request |
| C11 | Fail | meeting_request | meeting_request |
| C12 | Pass | meeting_request | meeting_request |
| C13 | Pass | declined | declined |
| C14 | Fail | declined | declined |
| C15 | Pass | declined | declined |
| C16 | Pass | declined | declined |
| C17 | Pass | out_of_office | out_of_office |
| C18 | Pass | out_of_office | out_of_office |
| C19 | Pass | out_of_office | out_of_office |
| C20 | Fail | out_of_office | out_of_office |
| C21 | Pass | bounce | bounce |
| C22 | Fail | bounce | bounce |
| C23 | Pass | bounce | bounce |
| C24 | Fail | bounce | bounce |
| C25 | Fail | unsubscribe | unsubscribe |
| C26 | Fail | unsubscribe | unsubscribe |
| C27 | Fail | unsubscribe | unsubscribe |
| C28 | Fail | unsubscribe | unsubscribe |
| C29 | Pass | uncertain | uncertain |
| C30 | Pass | uncertain | uncertain |
| C31 | Pass | uncertain | uncertain |
| C32 | Fail | uncertain | uncertain |
| P01 | Pass | USD 1,250.00 · reel_only | USD 1,250.00 · reel_only |
| P02 | Pass | GBP 875.50 · reel_only | GBP 875.50 · reel_only |
| P03 | Fail | CAD 750.00 · reel_only | CAD 750.00 · reel_only |
| P04 | Pass | BRL 3,200.00 · reel_only | BRL 3,200.00 · reel_only |
| P05 | Pass | AUD 1,100.00 · tiktok_only | AUD 1,100.00 · tiktok_only |
| P06 | Pass | EUR 850.00 · tiktok_only | EUR 850.00 · tiktok_only |
| P07 | Pass | KRW 950,000.00 · tiktok_only | KRW 950,000.00 · tiktok_only |
| P08 | Fail | USD 950.00 · tiktok_only | USD 950.00 · tiktok_only |
| P09 | Pass | EUR 1,400.00 · youtube_short | EUR 1,400.00 · youtube_short |
| P10 | Pass | JPY 120,000.00 · youtube_short | JPY 120,000.00 · youtube_short |
| P11 | Pass | GBP 600.00 · youtube_short | GBP 600.00 · youtube_short |
| P12 | Fail | USD 1,000.00 · youtube_short | USD 1,000.00 · youtube_short |
| P13 | Pass | CAD 2,200.00 · reel_tiktok_bundle | CAD 2,200.00 · reel_tiktok_bundle |
| P14 | Pass | BRL 5,400.00 · reel_tiktok_bundle | BRL 5,400.00 · reel_tiktok_bundle |
| P15 | Fail | USD 1,200.00 · reel_tiktok_bundle | USD 1,200.00 · reel_tiktok_bundle |
| P16 | Pass | AUD 1,950.00 · reel_tiktok_bundle | AUD 1,950.00 · reel_tiktok_bundle |
| P17 | Pass | USD 4,500.00 · reel_tiktok_yt_bundle | USD 4,500.00 · reel_tiktok_yt_bundle |
| P18 | Pass | GBP 2,750.00 · reel_tiktok_yt_bundle | GBP 2,750.00 · reel_tiktok_yt_bundle |
| P19 | Pass | JPY 390,000.00 · reel_tiktok_yt_bundle | JPY 390,000.00 · reel_tiktok_yt_bundle |
| P20 | Fail | EUR 4,000.00 · reel_tiktok_yt_bundle | EUR 4,000.00 · reel_tiktok_yt_bundle |
| P21 | Pass | USD 2,800.00 · youtube_integration | USD 2,800.00 · youtube_integration |
| P22 | Pass | KRW 2,000,000.00 · youtube_integration | KRW 2,000,000.00 · youtube_integration |
| P23 | Fail | CAD 3,100.00 · youtube_integration | CAD 3,100.00 · youtube_integration |
| P24 | Pass | AUD 3,500.00 · youtube_integration | AUD 3,500.00 · youtube_integration |
| P25 | Pass | EUR 6,200.00 · youtube_dedicated | EUR 6,200.00 · youtube_dedicated |
| P26 | Pass | JPY 480,000.00 · youtube_dedicated | JPY 480,000.00 · youtube_dedicated |
| P27 | Fail | USD 8,000.00 · youtube_dedicated | USD 8,000.00 · youtube_dedicated |
| P28 | Pass | GBP 4,800.00 · youtube_dedicated | GBP 4,800.00 · youtube_dedicated |
| P29 | Pass | No quote | No quote |
| P30 | Fail | No quote | No quote |
| P31 | Pass | No quote | No quote |
| P32 | Fail | No quote | No quote |
