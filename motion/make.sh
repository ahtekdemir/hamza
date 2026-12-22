#!/usr/bin/env bash
# Joins the lossless film and the soundtrack into the upload file.
#   ./make.sh film.mkv mix.wav out.mp4 [video bitrate, default 18M]
set -euo pipefail
film=$1; mix=$2; out=$3; rate=${4:-18M}
ffmpeg -v error -y -i "$film" -i "$mix" \
  -map 0:v:0 -map 1:a:0 \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -af "atrim=start_sample=1024,asetpts=PTS-STARTPTS" \
  -c:v libx264 -preset slow -profile:v high -level:v 4.2 -r 60 -fps_mode cfr \
  -b:v "$rate" -maxrate 22M -bufsize 36M -g 120 -keyint_min 120 -sc_threshold 0 -flags +cgop \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
  -c:a aac -profile:a aac_low -b:a 192k -ar 48000 -ac 2 \
  -map_metadata -1 -movflags +faststart+negative_cts_offsets -use_editlist 0 "$out"
ffprobe -v error -show_entries stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,color_space,nb_frames,duration,sample_rate,channels -show_entries format=duration,size,bit_rate -of default=nw=1 "$out"
