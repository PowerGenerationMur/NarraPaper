# The finished file of the second look: joins, tags, sound.  bash final2.sh WEB.mp4 MASTER.mp4
cd "$(dirname "$0")"; M='-movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv'
t() { echo "[0:v]trim=start_frame=$1:end_frame=$2,setpts=PTS-STARTPTS[$3];"; }
F="$(t 20 312 x)$(t 340 850 y)$(t 1068 9999 w)[4:v]trim=end_frame=22,setpts=PTS-STARTPTS[c];[5:v]trim=start_frame=11:end_frame=39,setpts=PTS-STARTPTS[d];[1:v][x][2:v][y][3:v][c][7:v][8:v][d][9:v][w]concat=n=11,scale=in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]"
ffmpeg -v error -y -i work/v2.mp4 -i work/p2/a.mp4 -i work/p2/b.mp4 -i work/p2/c1.mp4 -i work/p2/c2.mp4 -i work/p2/d.mp4 -i work/s2.wav -i work/p2/e1.mp4 -i work/p2/e2.mp4 -i work/p2/e3.mp4 -filter_complex "$F" -map '[v]' -map 6:a -af "alimiter=limit=0.72:level=0" -c:v libx264 -preset medium -crf 17 -tune film $M -c:a aac -b:a 320k -shortest "$2"
ffmpeg -v error -y -i "$2" -c:v libx264 -preset fast -crf 20 -maxrate 11M -bufsize 22M $M -c:a copy "$1"
