# 采影 · Nuo Fetch

Windows + Python 3.12。双击 start.cmd 打开本机版。优先调用桌面 yt-dlp-master，其他电脑先运行 python -m pip install -U -r requirements.txt。可选安装 FFmpeg 合并音视频。上游 https://github.com/yt-dlp/yt-dlp

Netlify 从仓库根目录部署 public。将 start.cmd 中 python 命令前一行设为 set "NUO_SITE=https://你的站点.netlify.app"（无末尾斜杠），重启后在该站点输入本机窗口连接码。只授权本人控制的站点。浏览器如限制本地访问可使用自动打开的本机页。服务仅监听本机，关闭窗口即停止。只处理可信、授权的公开视频，不要输入内网或敏感链接。下载进度见终端。
