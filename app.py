import streamlit as st
from streamlit_webrtc import webrtc_streamer, WebRtcMode, VideoHTMLAttributes
import av
import subprocess
import tempfile
import os

st.set_page_config(page_title="实时相机静音录制", page_icon="📹", layout="centered")

st.title("📹 实时相机静音录制器")
st.write("允许浏览器获取摄像头权限后，可在下方预览窗口直接录制视频：")

# 使用 HTML5 video 选项配置实时取景
webrtc_ctx = webrtc_streamer(
    key="silent-camera",
    mode=WebRtcMode.SENDRECV,
    media_stream_constraints={"video": True, "audio": True},
    video_html_attrs=VideoHTMLAttributes(
        autoPlay=True, controls=True, style={"width": "100%"}, playsinline=True
    ),
)

st.info("💡 提示：点击上方的 Start 开启相机预览；录制完成后，可在下方的系统组件中上传或使用原生录制。")

st.divider()

# 如果想要简单稳定的拍摄录制并自动消音：
st.subheader("🎬 上传或捕捉拍摄的视频进行消音")
recorded_file = st.file_uploader("点击选择/现场录制视频文件", type=["mp4", "webm", "mov", "avi"])

if recorded_file is not None:
    st.subheader("⚙️ 正在剥离音频...")

    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_in:
        tmp_in.write(recorded_file.read())
        input_path = tmp_in.name

    output_path = tempfile.mktemp(suffix='.mp4')

    try:
        with st.spinner("FFmpeg 静音处理中..."):
            cmd = ["ffmpeg", "-y", "-i", input_path, "-c:v", "copy", "-an", output_path]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            if result.returncode == 0 and os.path.exists(output_path):
                with open(output_path, "rb") as f:
                    silent_bytes = f.read()

                st.success("🎉 静音视频处理完成！")
                st.video(silent_bytes)

                st.download_button(
                    label="⬇️ 下载无声 MP4",
                    data=silent_bytes,
                    file_name="silent_video.mp4",
                    mime="video/mp4"
                )
            else:
                st.error("处理失败，请重试。")
    finally:
        if 'input_path' in locals() and os.path.exists(input_path): os.remove(input_path)
        if 'output_path' in locals() and os.path.exists(output_path): os.remove(output_path)
