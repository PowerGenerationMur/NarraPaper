# The finished file of the second look: joins, tags, sound.  bash final2.sh WEB.mp4 MASTER.mp4
cd "$(dirname "$0")"; M='-movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv'
F="[0:v]trim=start_frame=20:end_frame=312,setpts=PTS-STARTPTS[x];[0:v]trim=start_frame=340,setpts=PTS-STARTPTS[y];[1:v][x][2:v][y]concat=n=4,scale=in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]"
ffmpeg -v error -y -i work/v2.mp4 -i work/p2/a.mp4 -i work/p2/b.mp4 -i work/s2.wav -filter_complex "$F" -map '[v]' -map 3:a -af "alimiter=limit=0.72:level=0" -c:v libx264 -preset medium -crf 17 -tune film $M -c:a aac -b:a 320k -shortest "$2"
ffmpeg -v error -y -i "$2" -c:v libx264 -preset fast -crf 20 -maxrate 11M -bufsize 22M $M -c:a copy "$1"
