#!/bin/zsh
# per video: download <=720p, 4fps frames, HUD OCR -> ocr/<id>.tsv, then delete media
cd ${0:A:h}; mkdir -p ocr media
while read id; do
  [ -s "ocr/$id.tsv.done" ] && [ -z "$FORCE" ] && continue
  rm -rf "media/$id"; mkdir -p "media/$id"
  yt-dlp --no-update -q -f "bv*[height<=720][ext=mp4]/bv*[height<=720]" -o "media/$id/v.%(ext)s" -- "$id" < /dev/null 2>>run.err || { echo "DLFAIL $id" >> run.log; sleep 30; continue; }
  v=$(find "media/$id" -name 'v.*' | head -1)
  c=$(grep "^$id " crops.txt | cut -d" " -f2); ffmpeg -nostdin -loglevel error -i "$v" -vf "${c:+crop=$c,}fps=4,scale=1280:720" -q:v 4 "media/$id/%06d.jpg"
  find "media/$id" -name '*.jpg' | sort | ./hudocr > "ocr/$id.tsv"
  echo ok > "ocr/$id.tsv.done"; echo "OK $id $(date +%T)" >> run.log
  rm -rf "media/$id"
done < ${1:-ids29.txt}
echo ALLDONE >> run.log
