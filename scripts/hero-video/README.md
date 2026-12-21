# Hero video

Records the typed triage flow for the landing-page phone (`public/landing/hero-{en,bn}.*`).

Needs the app on localhost:3000, the backend on :8000 seeded with `seed_bangladesh` (the script
signs in as the first seed patient), ffmpeg, and Playwright installed outside the app (it is not a
project dependency):

```sh
PW=$(mktemp -d) && (cd $PW && npm i playwright && npx playwright install chromium)
OUT=$(mktemp -d)
cd scripts/hero-video
for l in en bn; do NODE_PATH=$PW/node_modules node record.js $l $OUT/$l && HOLD=2.5 ./encode.sh $OUT/$l hero-$l; done
cp $OUT/*/hero-*.webm $OUT/*/hero-*.mp4 $OUT/*/hero-*.jpg ../../public/landing/
```

Set `CHROME_PATH` to use an already-installed Chrome for Testing build. Only seed data appears on screen.
