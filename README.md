# 采影 · Film Fetch

Netlify publishes public/. Cloud mode stays disabled until a verified Render service URL is set in public/index.html (api). Render Blueprint render.yaml uses a Free web instance. Check workspace billing before activation. Use the generated FILM_KEY from the private Render Environment panel only in your own site. Never commit it. The API accepts single public YouTube, Bilibili and Vimeo videos up to 100 MiB. Only use authorized sources. Platform restrictions may prevent downloads. Files are temporary. Usage counts toward outbound bandwidth.

Windows 本机模式可双击 start.cmd，优先使用桌面 yt-dlp-master。其他电脑可安装 Python 3.12 并运行 python -m pip install -U -r requirements.txt。可选安装 FFmpeg 用于合并。下载目录为 Downloads/NuoFetch。不要输入内网或敏感链接。
Upstream https://github.com/yt-dlp/yt-dlp
