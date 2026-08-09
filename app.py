import streamlit as st
import subprocess
import tempfile
import os

st.set_page_config(page_title="视频在线静音工具", page_icon="🎬", layout="centered")

st.title("🎬 在线视频一键去除声音")
st.write("上传视频，瞬间导出无声版本（采用 FFmpeg 极速封装，无需重新编码）。")

# 文件上传组件
uploaded_file = st.file_uploader("选择视频文件", type=["mp4", "mov", "avi", "mkv", "webm"])

if uploaded_file is not None:
    # 1. 展示原视频 preview
    st.subheader("📹 原视频预览")
    st.video(uploaded_file)

    # 2. 处理按钮
    if st.button("✂️ 开始去除声音", type="primary"):
        with st.spinner("正在处理中，请稍候..."):
            # 创建临时文件保存输入和输出
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_in:
                tmp_in.write(uploaded_file.read())
                input_path = tmp_in.name

            output_path = tempfile.mktemp(suffix='.mp4')

            try:
                # 执行 FFmpeg 命令：-c:v copy (复制视频流，不重编码，极速) -an (去除音频)
                cmd = [
                    "ffmpeg", "-y",
                    "-i", input_path,
                    "-c:v", "copy",
                    "-an",
                    output_path
                ]

                # 运行子进程
                result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

                if result.returncode == 0 and os.path.exists(output_path):
                    st.success("🎉 去除声音成功！")
                    
                    # 读取处理好的视频并提供下载
                    with open(output_path, "rb") as file:
                        video_bytes = file.read()

                    st.subheader("🎉 处理结果预览")
                    st.video(video_bytes)

                    st.download_button(
                        label="⬇️ 下载无声视频",
                        data=video_bytes,
                        file_name=f"muted_{uploaded_file.name}",
                        mime="video/mp4"
                    )
                else:
                    st.error("❌ 处理失败，请检查系统是否安装了 FFmpeg。")
                    st.code(result.stderr)

            except Exception as e:
                st.error(f"运行出错: {str(e)}")

            finally:
                # 3. 清理临时文件，防止占满磁盘
                if os.path.exists(input_path):
                    os.remove(input_path)
                if os.path.exists(output_path):
                    os.remove(output_path)
