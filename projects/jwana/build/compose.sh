set -e
cd "$(dirname "$0")"
printf "file '%s'\n" $PWD/ov_0.mov $PWD/ov_1.mov $PWD/ov_2.mov $PWD/ov_3.mov > ovlist.txt
ffmpeg -y -loglevel error -f lavfi -i color=c=black:s=1080x1920:r=30 -i phone.mp4 -f concat -safe 0 -i ovlist.txt -i mix.wav \
 -filter_complex "[0][1]overlay=230:330:shortest=1[b];[b][2]overlay=0:0:shortest=1,format=yuv420p[v]" \
 -map "[v]" -map 3:a -c:v libx264 -preset slow -crf 17 -profile:v high -r 30 -c:a aac -b:a 192k -movflags +faststart -shortest ../output/jwana-menu-guide.mp4
ffprobe -v error -show_entries format=duration,size -of compact ../output/jwana-menu-guide.mp4
