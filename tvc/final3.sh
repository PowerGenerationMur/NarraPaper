# The finished file of the third film: joins, tags, sound.  bash final3.sh WEB.mp4 MASTER.mp4
cd "$(dirname "$0")"; M='-movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv'
printf "file 'p3/%s.mp4'\n" a1 a2 a3 a4 b1a f1 f2 b1z b2 b3 b4 > work/p3.txt  # b1 with a later shot of the driver put in
ffmpeg -v error -y -f concat -safe 0 -i work/p3.txt -i work/s3.wav -vf 'scale=in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709' -map 0:v -map 1:a -af "alimiter=limit=0.72:level=0" -c:v libx264 -preset medium -crf 17 -tune film $M -c:a aac -b:a 320k -shortest "$2"
ffmpeg -v error -y -i "$2" -c:v libx264 -preset fast -crf 20 -maxrate 11M -bufsize 22M $M -c:a copy "$1"
