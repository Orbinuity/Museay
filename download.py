from ytmusicapi import YTMusic
import requests
import yt_dlp

ytmusic = YTMusic()

path = "download"

def song(video_id: str):
    ydl_opts = {
        "format": "bestaudio/best",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192"
            }
        ],
        "outtmpl": path + '/' + video_id,
        "quiet": True,
        "no_warnings": True
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download(["https://www.youtube.com/watch?v=" + video_id])

    return ydl_opts["outtmpl"]

def cover(video_id: str):
    song_info = ytmusic.get_song(video_id)

    cover_url = song_info["videoDetails"]["thumbnail"]["thumbnails"][-1]["url"]

    img_data = requests.get(cover_url).content
    with open(f"{path}/{video_id}.jpg", "wb") as f:
        f.write(img_data)

    return f"{path}/{video_id}.jpg"