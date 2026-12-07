# Sum up 7 December's world news in one image

make.fun entry for "Sum up 7 December's world news in one image"
($100, top 50 split, deadline 2026-12-09 08:00 Beijing time).

## How to run

```bash
pip install Pillow
python main.py   # writes entry.png (1024 x 1024) to the current directory
```

Requirements: Python 3 standard library + Pillow. No network access, no external
images or font files. The output is deterministic: running it twice produces
byte-identical output (verified, SHA-256 identical across runs).

## The six stories (all reported on 7 December 2026)

1. **Thailand** — Parliament opens a no-confidence debate against PM Anutin Charnvirakul and 17 ministers (debate Mon–Thu, votes Friday). Sources: Reuters, AP, Xinhua.
2. **China** — Airshow China opens in Zhuhai; COMAC announces orders for 200+ jets (C919 / C909). Source: Reuters.
3. **France** — Vincent Bolloré goes on trial in Paris on corruption charges tied to port contracts in Togo and Guinea. Sources: Reuters, RFI.
4. **Malaysia** — Begins a second round of repatriating 1,400+ Myanmar nationals from Lumut despite rights groups' concerns. Sources: Reuters, Al Jazeera.
5. **UN** — Launches a US$37 billion humanitarian appeal for 2027 (148 million people, 41 countries) as Ebola spreads in eastern Congo. Sources: Reuters, UN OCHA.
6. **South Korea** — LG Energy Solution halts production at all its plants worldwide after a cyberattack; no restart date set. Sources: Reuters, AP, Korea Herald.
