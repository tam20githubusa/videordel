import streamlit as st
import subprocess
import tempfile
import os

st.set_page_config(page_title="实时视频录像与消音", page_icon="📹", layout="centered")

st.title("📹 动态视频录制与自动消音")
st.write("点击下方按钮拍摄/录制视频（手机端会自动调起相机），系统将自动剥离音频并导出静音 MP4。")

# 利用 HTML5 的 capture 属性唤起系统摄像头录像
video_file = st.file_uploader(
    "打开相机录像 / 选择视频", 
    type=["mp4", "mov", "webm", "avi"]
)

if video_file is not None:
    st.divider()
    st.subheader("⚙️ 正在自动剥离音频...")

    # 保存上传的原始视频到临时文件
    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_in:
        tmp_in.write(video_file.read())
        input_path = tmp_in.name

    output_path = tempfile.mktemp(suffix='.mp4')

    try:
        with st.spinner("FFmpeg 极速处理中..."):
            # -c:v copy 复制视频流不重新编码，-an 移除音频 track
            cmd = [
                "ffmpeg", "-y",
                "-i", input_path,
                "-c:v", "copy",
                "-an",
                output_path
            ]
            
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            if result.returncode == 0 and os.path.exists(output_path):
                with open(output_path, "rb") as f:
                    silent_bytes = f.read()

                st.success("🎉 声音剥离成功！")
                st.subheader("预览无声视频：")
                st.video(silent_bytes)

                st.download_button(
                    label="⬇️ 下载无声 MP4 视频",
                    data=silent_bytes,
                    file_name="silent_video.mp4",
                    mime="video/mp4"
                )
            else:
                st.error("❌ FFmpeg 处理失败，请检查视频格式或日志。")
                st.code(result.stderr)

    except Exception as e:
        st.error(f"运行异常: {e}")

    finally:
        if 'input_path' in locals() and os.path.exists(input_path): 
            os.remove(input_path)
        if 'output_path' in locals() and os.path.exists(output_path): 
            os.remove(output_path)
